import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "rw_hooks.py"


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "proj"
    (p / ".work" / "briefs").mkdir(parents=True)
    (p / ".work" / "state.md").write_text("# State\n\n- stage: 2 (S4 Model)\n")
    (p / ".work" / "briefs" / "S4-model.md").write_text("# Brief S4-model\n\n- stage type: model\n")
    (p / "paper").mkdir()
    (p / "paper" / "main.tex").write_text("x\n")
    subprocess.run(["git", "init", "-q", str(p)], check=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "repos.py"), "--root", str(p), "init"], check=True,
                   capture_output=True)
    for repo in (p, p / ".work"):
        commit(repo, "init")
    return p


def commit(repo, msg):
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", msg], check=True)


@pytest.fixture
def env(tmp_path, proj):
    notes = tmp_path / "notes.txt"
    notifier = tmp_path / "notify.sh"
    notifier.write_text(f'#!/bin/sh\nprintf "%s | %s\\n" "$1" "$2" >> "{notes}"\n')
    notifier.chmod(0o755)
    e = {k: v for k, v in os.environ.items() if not k.startswith("RW_")}
    e.update(CLAUDE_PROJECT_DIR=str(proj), RW_HOOKS_STATE_DIR=str(tmp_path / "state"), RW_NOTIFY_CMD=str(notifier),
             RW_USAGE_GLOBAL=str(tmp_path / "global.tsv"), RW_HOOKS_DEBUG="1")
    e["_notes"] = str(notes)
    return e


def hook(env, event, inp, **extra):
    e = dict(env, **extra)
    r = subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(inp), capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout


def transcript(tmp_path, *entries):
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
    return str(p)


def user(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def tool_result():
    return {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}


def notes(env):
    p = Path(env["_notes"])
    return p.read_text() if p.exists() else ""


def start(env, sid="s1"):
    hook(env, "session-start", {"session_id": sid, "source": "startup"})


def test_stop_blocks_orch_turn_in_rw_loop(tmp_path, env):
    start(env)
    t = transcript(tmp_path, user("<command-name>/orch</command-name>"), tool_result())
    out = hook(env, "stop", {"session_id": "s1", "transcript_path": t}, RW_LOOP="1", RW_RUN="r1")
    assert out["decision"] == "block" and "AskUserQuestion" in out["reason"]


def test_stop_allows_human_turn_and_non_rw_sessions(tmp_path, env):
    start(env)
    t = transcript(tmp_path, user("/orch"), user("why is C3 provisional?"))
    assert hook(env, "stop", {"session_id": "s1", "transcript_path": t}, RW_LOOP="1", RW_RUN="r1") == ""
    t = transcript(tmp_path, user("/orch"))
    assert hook(env, "stop", {"session_id": "s1", "transcript_path": t}) == ""
    t = transcript(tmp_path, user("/orch"))
    assert hook(env, "stop", {"session_id": "s1", "transcript_path": t, "stop_hook_active": True},
                RW_LOOP="1", RW_RUN="r1") == ""


def test_stop_after_handoff_marks_end(tmp_path, env, proj):
    start(env)
    (proj / ".work/.rw").mkdir()
    (proj / ".work/.rw/end.json").write_text(json.dumps({"run": "r1", "outcome": "stage-done", "reason": "S4 done"}))
    t = transcript(tmp_path, user("/orch"))
    assert hook(env, "stop", {"session_id": "s1", "transcript_path": t}, RW_LOOP="1", RW_RUN="r1") == ""
    assert json.loads((proj / ".work/.rw/end.json").read_text())["stopped"] is True


def test_stop_ignores_marker_of_other_run(tmp_path, env, proj):
    start(env)
    (proj / ".work/.rw").mkdir()
    (proj / ".work/.rw/end.json").write_text(json.dumps({"run": "old", "outcome": "stage-done"}))
    t = transcript(tmp_path, user("/orch"))
    out = hook(env, "stop", {"session_id": "s1", "transcript_path": t}, RW_LOOP="1", RW_RUN="r1")
    assert out["decision"] == "block"


def test_bookkeeping_is_not_unrecorded_work(tmp_path, env, proj):
    start(env)
    (proj / ".work/usage.tsv").write_text("x\n")
    (proj / ".work/.rw").mkdir()
    (proj / ".work/.rw/end.json").write_text("{}")
    (proj / ".work/requests.md").write_text("x\n")
    (proj / ".work/decisions.md").write_text("x\n")
    (proj / ".work" / "briefs" / "S4-model.md").write_text("changed\n")
    commit(proj / ".work", "plan model")
    assert hook(env, "stop", {"session_id": "s1"}) == ""
    (proj / ".work/claims.md").write_text("x\n")
    assert hook(env, "stop", {"session_id": "s1"})["decision"] == "block"


def test_uncommitted_edits_count_only_if_this_session_wrote_them(tmp_path, env, proj):
    start(env)
    (proj / "paper" / "main.tex").write_text("edited by the human\n")
    (proj / "paper" / "notes.tex").write_text("new\n")
    t = transcript(tmp_path, user("fix the intro"),
                   {"type": "assistant", "message": {"role": "assistant", "content": [
                       {"type": "tool_use", "name": "Write", "input": {"file_path": str(proj / "paper" / "notes.tex")}}]}})
    out = hook(env, "stop", {"session_id": "s1", "transcript_path": t})
    assert out["decision"] == "block" and "paper/notes.tex" in out["reason"] and "main.tex" not in out["reason"]
    t2 = transcript(tmp_path, user("hello"))
    assert hook(env, "stop", {"session_id": "s1", "transcript_path": t2}) == ""


def test_work_after_recording_blocks_again(tmp_path, env, proj):
    start(env)
    (proj / "paper" / "main.tex").write_text("y\n")
    commit(proj, "add proof of lemma 1")
    time.sleep(1.1)
    (proj / ".work" / "state.md").write_text("# State\n\n- stage: 3\n")
    assert hook(env, "stop", {"session_id": "s1"}) == ""
    time.sleep(1.1)
    (proj / ".work/claims.md").write_text("C1 verified\n")
    out = hook(env, "stop", {"session_id": "s1"})
    assert out["decision"] == "block" and ".work/claims.md" in out["reason"]


def status(env, sid, **cw):
    hook(env, "statusline", {"session_id": sid, "cwd": env["CLAUDE_PROJECT_DIR"], "context_window": cw,
                             "rate_limits": cw.pop("rate_limits", {})})


def agent_call(tokens=12345, prompt="Brief: .work/briefs/S4-model.md"):
    return {"session_id": "s1", "tool_name": "Agent", "tool_input": {"subagent_type": "modeler", "prompt": prompt},
            "tool_response": {"content": [], "totalTokens": tokens, "usage": {"input_tokens": 1}}}


def test_post_agent_logs_usage(env, proj, tmp_path):
    assert hook(env, "post-agent", agent_call()) == ""
    rows = (proj / ".work/usage.tsv").read_text().splitlines()
    assert rows[1].split("\t")[2:] == ["model", "S4-model", "modeler", "12345"]
    assert (tmp_path / "global.tsv").exists()


def test_post_agent_context_threshold(env):
    status(env, "s1", context_window_size=1000000, current_usage={"input_tokens": 10, "cache_read_input_tokens": 100000})
    assert hook(env, "post-agent", agent_call()) == ""
    status(env, "s1", context_window_size=1000000, current_usage={"input_tokens": 10, "cache_read_input_tokens": 320000})
    out = hook(env, "post-agent", agent_call())
    assert "/handoff with outcome `context`" in out["hookSpecificOutput"]["additionalContext"]
    status(env, "s1", context_window_size=200000, used_percentage=65)  # 130k > 60% of 200k
    assert "additionalContext" in hook(env, "post-agent", agent_call())["hookSpecificOutput"]


def test_ask_notifies(env):
    hook(env, "ask", {"session_id": "s1", "tool_name": "AskUserQuestion",
                      "tool_input": {"questions": [{"question": "D1: Approve the model?"}, {"question": "D2: x?"}]}})
    n = notes(env)
    assert "input needed" in n and "D1: Approve the model? (+1 more)" in n


def test_stop_failure_rate_limit(env, proj):
    start(env)
    reset = int(time.time()) + 3600
    status(env, "s1", used_percentage=10, rate_limits={"five_hour": {"used_percentage": 100, "resets_at": reset},
                                                        "seven_day": {"used_percentage": 40, "resets_at": reset + 99999}})
    (proj / ".work/claims.md").write_text("changed\n")
    hook(env, "stop-failure", {"session_id": "s1", "error": "rate_limit"}, RW_RUN="r9")
    d = json.loads((proj / ".work/.rw/end.json").read_text())
    assert (d["run"], d["outcome"], d["resets_at"], d["stopped"]) == ("r9", "limit", reset, True)
    assert d["snapshot"] and (proj / ".work/handoffs" / d["snapshot"]).exists()
    assert "usage limit" in notes(env)
    hook(env, "stop-failure", {"session_id": "s1", "error": "server_error"}, RW_RUN="r10")
    assert json.loads((proj / ".work/.rw/end.json").read_text())["run"] == "r9"


def test_statusline_without_work_dir(env, tmp_path):
    out = hook(dict(env, CLAUDE_PROJECT_DIR=str(tmp_path)), "statusline",
               {"session_id": "s2", "cwd": str(tmp_path), "model": {"display_name": "Opus 5.5"},
                "context_window": {"used_percentage": 42.7}})
    assert out.strip() == "Opus 5.5 | ctx 42%"


def test_statusline_shows_stage(env):
    out = hook(env, "statusline", {"session_id": "s3", "context_window": {}})
    assert out.strip() == "ctx - | 2 (S4 Model)"


def guard(env, proj, role, path, tool="Write"):
    return hook(env, "pre-tool-use", {"agent_type": role, "tool_name": tool, "cwd": str(proj),
                                      "tool_input": {"file_path": str(proj / path)}})


def test_summarizer_write_scope(env, proj):
    assert guard(env, proj, "summarizer", ".work/packets/S4.md") == ""
    assert guard(env, proj, "summarizer", ".work/packets/S4.md", "Edit") == ""
    out = guard(env, proj, "summarizer", "paper/lemmas.tex")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    out = guard(env, proj, "proof-checker", ".work/packets/S4.md")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert guard(env, proj, "proof-checker-mythos", ".work/issues/new.json") == ""


def test_stop_sees_project_commits_and_claims(tmp_path, env, proj):
    start(env)
    (proj / "paper" / "main.tex").write_text("y\n")
    commit(proj, "add proof of lemma 1")
    out = hook(env, "stop", {"session_id": "s1"})
    assert out["decision"] == "block" and "1 commit(s)" in out["reason"]
    hook(env, "session-start", {"session_id": "s2", "source": "startup"})
    (proj / ".work" / "claims.md").write_text("C1 draft\n")
    commit(proj / ".work", "register lemma statements")
    out = hook(env, "stop", {"session_id": "s2"})
    assert out["decision"] == "block" and ".work/claims.md" in out["reason"]
    time.sleep(1.1)
    (proj / ".work" / "state.md").write_text("# State\n\n- stage: 3\n")
    commit(proj / ".work", "update project state after model")
    assert hook(env, "stop", {"session_id": "s2"}) == ""


def test_precompact_snapshot_lists_both_repos(tmp_path, env, proj):
    start(env)
    (proj / ".work" / "claims.md").write_text("changed\n")
    (proj / "paper" / "main.tex").write_text("z\n")
    out = hook(env, "pre-compact", {"session_id": "s1", "trigger": "auto"})
    assert "snapshot handoff" in out
    snap = next((proj / ".work" / "handoffs").glob("*-auto-precompact.md")).read_text()
    assert " M paper/main.tex" in snap and "?? .work/claims.md" in snap


def push(env, proj, cmd):
    return hook(env, "pre-tool-use", {"tool_name": "Bash", "cwd": str(proj), "tool_input": {"command": cmd}})


def test_push_guard(env, proj):
    for cmd in ("git push origin work/S4-model", "git push --all", "git -C .work push", "cd .work && git push",
                "git push -u origin workflow-migration", "git push origin HEAD:refs/heads/work/x"):
        out = push(env, proj, cmd)
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny", cmd
    assert push(env, proj, "git push origin main") == ""
    assert push(env, proj, "git status") == ""
    subprocess.run(["git", "-C", str(proj), "checkout", "-qb", "work/S8-proofs"], check=True)
    assert push(env, proj, "git push")["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_import_error_fails_open(tmp_path, env, proj):
    broken = tmp_path / "broken"
    (broken / "hooks").mkdir(parents=True)
    (broken / "scripts").mkdir()
    (broken / "hooks" / "rw_hooks.py").write_text(HOOK.read_text())
    (broken / "scripts" / "repos.py").write_text("this is not python\n")
    (broken / "scripts" / "request.py").write_text("")
    e = {k: v for k, v in env.items() if k != "RW_HOOKS_DEBUG"}
    r = subprocess.run([sys.executable, str(broken / "hooks" / "rw_hooks.py"), "stop"], input=json.dumps({"session_id": "s1"}),
                       capture_output=True, text=True, env=e)
    assert r.returncode == 0 and r.stdout == "" and "internal error ignored" in r.stderr
    r = subprocess.run([sys.executable, str(broken / "hooks" / "rw_hooks.py"), "stop"], input="{}",
                       capture_output=True, text=True, env=dict(e, CLAUDE_PROJECT_DIR=str(tmp_path / "nowork")))
    assert r.returncode == 0 and r.stdout == "" and r.stderr == ""


def ctx(out):
    return out["hookSpecificOutput"]["additionalContext"]


def memory(proj):
    (proj / ".work" / "threads.md").write_text(
        "# Threads\n\n## T1 | Model | committed\n- goal: g\n- stage: S4\n- covers: none\n- next: none\n- added: d (intake)\n")
    (proj / ".work" / "ideas.md").write_text(
        "# Ideas\n\n## I1 | idea | open\n- text: quorum intersection survives partial overlap of validator lists\n"
        "- source: d\n\n## I2 | question | open\n- text: does liveness need global stabilization time\n- source: d\n")
    (proj / ".work" / "deadends.md").write_text("# Dead ends\n\n- 2026-11-01 | reduce to Dolev-Strong broadcast | needs signatures | I1\n")


def test_digest_on_first_prompt_then_relevant_items(env, proj):
    memory(proj)
    start(env)
    first = ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "let us think about the model"}))
    assert "# Project memory" in first and "T1 Model" in first and "I2 (question)" in first and "Dolev-Strong" in first
    second = ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "what about partial overlap of the validator lists"}))
    assert "# Project memory" not in second and "Related in project memory" in second and "I1" in second
    unrelated = ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "hello there"}))
    assert "Related" not in unrelated and "Conversation:" in unrelated
    (proj / ".work" / "ideas.md").write_text((proj / ".work" / "ideas.md").read_text() +
                                             "\n## I3 | idea | open\n- text: new idea\n- source: d\n")
    assert "# Project memory" in ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "next"}))
    hook(env, "session-start", {"session_id": "s1", "source": "compact"})
    assert "# Project memory" in ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "after compaction"}))


def test_session_end_stub_and_capture_offer(env, proj, tmp_path):
    start(env)
    hook(env, "session-end", {"session_id": "s1", "transcript_path": "/t/s1.jsonl"})
    assert not list((proj / ".work").glob(".rw/stubs/*-stub.md"))  # no conversation prompt yet
    hook(env, "prompt", {"session_id": "s1", "prompt": "let us discuss liveness"})
    hook(env, "session-end", {"session_id": "s1", "transcript_path": "/t/s1.jsonl"})
    stubs = list((proj / ".work").glob(".rw/stubs/*-stub.md"))
    assert len(stubs) == 1 and "/t/s1.jsonl" in stubs[0].read_text()
    out = ctx(hook(env, "session-start", {"session_id": "s2", "source": "startup"}))
    assert "Capture pending" in out and "/t/s1.jsonl" in out
    hook(env, "prompt", {"session_id": "s3", "prompt": "x"}, RW_LOOP="1")
    hook(env, "session-end", {"session_id": "s3"}, RW_LOOP="1")
    assert len(list((proj / ".work").glob(".rw/stubs/*-stub.md"))) == 1


def rw_running(proj):
    sys.path.insert(0, str(ROOT / "scripts"))
    import rwctl
    rwctl.mark_running(proj, os.getpid(), "r1", "T7 (M4 safety fix)")
    return rwctl


def test_side_session_notes_queue_and_stop(env, proj, tmp_path):
    rwctl = rw_running(proj)
    out = ctx(hook(env, "session-start", {"session_id": "s1", "source": "startup"}))
    assert "Side session" in out and "T7 (M4 safety fix)" in out and "Conversation mode" not in out
    p = ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "what if the network is weaker?"}))
    assert "Side session" in p and "inbox add" in p and "request.py record" not in p
    q = ctx(hook(env, "prompt", {"session_id": "s1", "prompt": "quick: fix the typo in the intro"}))
    assert "queued, not run" in q and "--kind request" in q and "Step 1, before anything else" not in q
    # rw commits and claims changes do not block the side session
    (proj / "paper" / "main.tex").write_text("rw edit\n")
    commit(proj, "revise proof of lemma 1")
    (proj / ".work" / "claims.md").write_text("C1 checked\n")
    assert hook(env, "stop", {"session_id": "s1"}) == ""
    rwctl.clear_running(proj, os.getpid())
    assert hook(env, "stop", {"session_id": "s1"})["decision"] == "block"


def test_soft_stop_reaches_orchestrator(env, proj):
    rwctl = rw_running(proj)
    rwctl.request_stop(proj, "round")
    out = hook(env, "post-agent", agent_call(), RW_LOOP="1", RW_RUN="r1")
    assert "stopped on request" in ctx(out)
    assert hook(env, "post-agent", agent_call()) == ""  # outside rw: nothing


def notice(tid, tokens):
    body = (f"<task-notification>\n<task-id>a1</task-id>\n<tool-use-id>{tid}</tool-use-id>\n<status>completed</status>\n"
            f"<usage><subagent_tokens>{tokens}</subagent_tokens><tool_uses>3</tool_uses></usage>\n</task-notification>")
    return {"type": "user", "message": {"role": "user", "content": body}}


def dispatch(tid, prompt="Brief: .work/briefs/S4-model.md", role="conformance-reviewer"):
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": tid, "name": "Agent", "input": {"subagent_type": role, "prompt": prompt}}]}}


def test_usage_from_task_notifications(env, proj, tmp_path):
    start(env)
    t = transcript(tmp_path, dispatch("toolu_A"), dispatch("toolu_B", role="style-reviewer"),
                   notice("toolu_A", 40000), notice("toolu_B", 25000))
    hook(env, "stop", {"session_id": "s1", "transcript_path": t})
    hook(env, "stop", {"session_id": "s1", "transcript_path": t})  # logged once
    rows = [r.split("\t") for r in (proj / ".work/usage.tsv").read_text().splitlines()[1:]]
    assert sorted((r[3], r[4], r[5]) for r in rows) == [("S4-model", "conformance-reviewer", "40000"),
                                                       ("S4-model", "style-reviewer", "25000")]
    t = transcript(tmp_path, dispatch("toolu_A"), notice("toolu_A", 40000), notice("toolu_A", 52000))  # resumed agent
    hook(env, "stop", {"session_id": "s1", "transcript_path": t})
    rows = (proj / ".work/usage.tsv").read_text().splitlines()[1:]
    assert len(rows) == 3 and rows[-1].endswith("\t12000")
    sys.path.insert(0, str(ROOT / "scripts"))
    import budgets
    assert "3 agent dispatches, 77k tokens" in budgets.usage_line(proj, "S4")
