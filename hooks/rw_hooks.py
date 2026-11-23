#!/usr/bin/env python3
"""Hooks for the research workflow. Usage: rw_hooks.py <event>, hook input JSON on stdin.

Events: session-start, prompt, pre-compact, stop, pre-tool-use, ask, post-agent, stop-failure, session-end, statusline.
Every hook does nothing unless $CLAUDE_PROJECT_DIR/.work/ exists (fallback: the input's cwd), except statusline,
which prints a status line in every project and caches context and usage-limit data for the other hooks.
Two repos per project (scripts/repos.py): the project repo, and .work/ as its own repo. Hooks track both.
The project may live in a subdirectory of the project repo; then hooks see only that subdirectory of it (repos.py).
Notifications: $RW_NOTIFY_CMD <title> <message> if set, else osascript on macOS.
bin/rw sets RW_LOOP=1 and RW_RUN=<id>; the Stop hook uses them to end a session after /handoff.
Conversation mode (no RW_LOOP, the default): a typed prompt is discussion. prompt saves it (so a later commitment can record
it), adds the conversation note, and a digest of the agenda, ideas and dead ends on the first prompt, after compaction and
when those files changed; otherwise the ideas and dead ends that share words with the prompt. A `quick:` or `full:` prefix
is a commitment at once (request skill). `raw:` bypasses the harness; `/` commands pass through.
session-end writes a capture stub (scripts/capture.py) when a conversation session ended without a capture.
Side session: a plain session while an rw loop runs in the project (scripts/rwctl.py running marker). It discusses and
probes freely; anything kept goes to the inbox (.work/.rw/inbox/), applied by rw's next session; it writes no .work file,
no paper file and commits nothing, so rw's write guard never sees it. Its Stop check counts only its own file edits.
A graceful stop (`rw stop --soon`) reaches the orchestrator through post-agent, like the context threshold.
Stop and PreCompact block only for unrecorded work: commits to the project, uncommitted project edits made by this session's
file tools, and changes to .work/claims.md, each newer than the last change of .work/state.md. Workflow bookkeeping elsewhere
in .work/ never counts.
Internal errors fail open: exit 0 with no output, so a bug never blocks a session. That includes an import error in the
scripts this module uses.
Stdlib only. Never reads or sets API keys.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

DOTCLAUDE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOTCLAUDE / "scripts"))
try:
    import repos  # noqa: E402
    import request  # noqa: E402
    import resources  # noqa: E402
    import agenda  # noqa: E402
    import capture  # noqa: E402
    import rwctl  # noqa: E402
    repos.TIMEOUT = 5
    IMPORT_ERROR = None
except Exception as _e:  # fail open: reported and ignored in main()
    repos = request = resources = agenda = capture = rwctl = None
    IMPORT_ERROR = _e
RULES_CARD = DOTCLAUDE / "rules-card.md"
STATE_DIR = Path(os.environ.get("RW_HOOKS_STATE_DIR", Path(tempfile.gettempdir()) / "rw-hooks"))
STATE_LINES, HANDOFF_LINES = 80, 60

# Verifier roles (tier suffix stripped). Their only allowed file writes: new files in .work/issues/.
REVIEWERS = {
    "conformance-reviewer", "assumption-auditor", "proof-checker", "counterexample-hunter",
    "citation-verifier", "style-reviewer", "regression-checker", "arbiter",
}
# Roles that may write (create or overwrite) only inside one .work/ subdirectory.
SCOPED_WRITERS = {"summarizer": "packets"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
# Context threshold for ending an orchestrator session: min(RW_CONTEXT_LIMIT, 60% of the window). See orch skill.
CONTEXT_LIMIT = int(os.environ.get("RW_CONTEXT_LIMIT", "300000"))
CONTEXT_FRACTION = 0.6
# The only .work/ file whose changes count as unrecorded work. Other .work/ files are workflow bookkeeping.
CLAIMS = "claims.md"


def project_dir(inp):
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or inp.get("cwd") or os.getcwd())


def git(proj, *args):
    try:
        r = subprocess.run(["git", "-C", str(proj), *args], capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def file_hash(p):
    try:
        return hashlib.sha1(p.read_bytes()).hexdigest()
    except OSError:
        return None


def heads(proj):
    """HEAD of the project repo (for a project in a subdirectory: the last commit that touched it) and of the .work repo
    (None for a repo without commits)."""
    top, sub = repos.layout(proj)
    return {"project": repos.repo_head(top, sub) if top else None,
            "work": git(proj / ".work", "rev-parse", "--verify", "-q", "HEAD") if (proj / ".work" / ".git").exists() else None}


def dirty_files(proj):
    """{project-relative path: hash} of every uncommitted path in the project repo (limited to the project)."""
    top, sub = repos.layout(proj)
    if top is None:
        return {}
    out = {}
    for _, path, _ in repos.raw_status(top, sub):
        rel = repos.display(path, sub, "")
        out[rel] = file_hash(proj / rel)
    return out


def snapshot(proj):
    """Fingerprint of the session-relevant state: HEADs of both repos, state.md, claims.md, uncommitted project files."""
    work = proj / ".work"
    return {"heads": heads(proj), "state": file_hash(work / "state.md"), "claims": file_hash(work / CLAIMS),
            "dirty": dirty_files(proj)}


def baseline_path(inp):
    sid = "".join(c for c in str(inp.get("session_id", "nosession")) if c.isalnum() or c in "-_")
    return STATE_DIR / f"{sid}.json"


def load_baseline(inp):
    try:
        return json.loads(baseline_path(inp).read_text())
    except (OSError, ValueError):
        return None


def save_baseline(inp, proj):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    baseline_path(inp).write_text(json.dumps(snapshot(proj)))


def mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:
        return datetime.now().timestamp()


def session_edits(inp):
    """Real paths of files this session wrote with file tools, from the transcript. None if there is no transcript."""
    try:
        lines = Path(inp.get("transcript_path")).read_text().splitlines()
    except (OSError, TypeError):
        return None
    out = set()
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        c = (e.get("message") or {}).get("content")
        for x in c if isinstance(c, list) else []:
            if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name") in WRITE_TOOLS:
                ti = x.get("input") or {}
                raw = ti.get("file_path") or ti.get("notebook_path")
                if raw:
                    out.add(os.path.realpath(raw if os.path.isabs(raw) else Path(inp.get("cwd") or ".") / raw))
    return out


def side_session(proj):
    """True in a plain session while an rw loop runs in this project."""
    if os.environ.get("RW_LOOP"):
        return False
    try:
        return rwctl.running(proj) is not None
    except Exception:
        return False


def unrecorded_work(inp, proj):
    """Work since session start that state.md does not reflect: project commits, uncommitted project files this session
    wrote (all changed files if there is no transcript), and claims.md. A change counts as recorded when state.md
    changed since session start and its last change is no older than the change. Returns (commits, changed paths)
    with project-relative paths, or None."""
    base = load_baseline(inp)
    if base is None:
        return None
    now = snapshot(proj)
    side = side_session(proj)
    st = proj / ".work" / "state.md"
    recorded_at = mtime(st) if now["state"] != base.get("state") else float("-inf")
    pending = lambda t: t > recorded_at
    commits = []
    old = base.get("heads") or {"project": base.get("head"), "work": None}
    top, sub = repos.layout(proj)
    a, b = old.get("project"), now["heads"].get("project")
    if top and b and a != b and not side:  # in a side session, commits are rw's, not this session's
        log = git(top, "log", "--format=%ct %h %s", f"{a}..{b}" if a else b, *repos.spec(sub)) or ""
        for line in log.splitlines():
            t, rest = line.split(" ", 1)
            if pending(int(t)):
                commits.append(f"project {rest}")
    changed = []
    if now["claims"] != base.get("claims") and pending(mtime(proj / ".work" / CLAIMS)) and not side:
        changed.append(f".work/{CLAIMS}")
    mine = session_edits(inp)
    was = base.get("dirty") or {}
    for rel, h in sorted(now["dirty"].items()):
        if was.get(rel) == h or not pending(mtime(proj / rel)):
            continue
        if (mine is None and not side) or (mine is not None and os.path.realpath(proj / rel) in mine):
            changed.append(rel)
    if not changed and not commits:
        return None
    return commits, changed


def describe(commits, changed):
    parts = []
    if commits:
        parts.append(f"{len(commits)} commit(s) to the project")
    if changed:
        shown = ", ".join(changed[:5])
        parts.append(f"changes to {shown}" + (f" and {len(changed) - 5} more" if len(changed) > 5 else ""))
    return " and ".join(parts)


def fmt_heads(h):
    return f"project {(h.get('project') or 'none')[:7]}, .work {(h.get('work') or 'none')[:7]}"


def combined_status(proj):
    """`git status --porcelain` of both repos (the project repo limited to the project), project-relative paths;
    .work repo paths prefixed with .work/."""
    try:
        return "\n".join(f"{code} {path}" for code, path in repos.status_lines(proj))
    except (OSError, subprocess.SubprocessError):
        return ""


def head_lines(p, n):
    try:
        lines = p.read_text().splitlines()
    except OSError:
        return None
    return "\n".join(lines[:n]) + (f"\n[... {len(lines) - n} more lines in {p}]" if len(lines) > n else "")


def latest_handoff(proj):
    d = proj / ".work" / "handoffs"
    files = sorted(p for p in d.glob("*.md") if p.name != "_template.md") if d.is_dir() else []
    return files[-1] if files else None


def emit(obj):
    print(json.dumps(obj))


# Events

MEMORY_FILES = ("threads.md", "ideas.md", "deadends.md", "state.md")
STOPWORDS = set("""this that with from have what which when where would could should there their about into than then they them
these those been being does doing also only just like more most some such very will your yours mine ours here were make made
need needs used using want wants think know whether because before after while each every other same into onto over under""".split())


def agenda_lines(proj, limit=8):
    try:
        _, threads = agenda.load(proj)
    except Exception:
        return []
    open_ = [t for t in threads if t["status"] in ("committed", "exploring", "parked")]
    return [f"{n}. {t['id']} {t['title']} ({t['status']})" + (f": next {t['next']}" if t.get("next") not in (None, "none") else "")
            for n, t in enumerate(open_[:limit], 1)] + ([f"... {len(open_) - limit} more"] if len(open_) > limit else [])


def idea_entries(proj):
    """[(label, text)] for open ideas and questions, then dead ends."""
    out = []
    try:
        for m in re.finditer(r"(?ms)^## (I\d+) \| (\S+) \| open\s*\n- text: (.*?)$", (proj / ".work" / "ideas.md").read_text()):
            out.append((f"{m.group(1)} ({m.group(2)})", m.group(3)))
    except OSError:
        pass
    try:
        for line in (proj / ".work" / "deadends.md").read_text().splitlines():
            if line.startswith("- ") and "<" not in line and line.count("|") >= 2:
                out.append(("dead end", line[2:]))
    except OSError:
        pass
    return out


def words(text):
    return {w for w in re.findall(r"[a-z][a-z0-9-]{3,}", text.lower()) if w not in STOPWORDS}


def digest(proj):
    parts = []
    ag = agenda_lines(proj)
    if ag:
        parts.append("## Agenda (.work/threads.md, in priority order)\n" + "\n".join(ag))
    ent = idea_entries(proj)
    qs = [f"- {l}: {t}" for l, t in ent if "question" in l]
    ideas = [f"- {l}: {t}" for l, t in ent if l.startswith("I") and "question" not in l]
    dead = [f"- {t}" for l, t in ent if l == "dead end"]
    if qs:
        parts.append("## Open questions\n" + "\n".join(qs[-6:]))
    if ideas:
        parts.append("## Open ideas (latest)\n" + "\n".join(ideas[-6:]))
    if dead:
        parts.append("## Dead ends (latest)\n" + "\n".join(dead[-6:]))
    return "\n\n".join(parts)


def relevant(proj, text, n=3):
    q = words(text)
    scored = sorted(((len(q & words(t)), l, t) for l, t in idea_entries(proj)), key=lambda x: -x[0])
    return [f"- {l}: {t}" for k, l, t in scored[:n] if k >= 2]


def memory_hash(proj):
    return hashlib.sha1("".join(file_hash(proj / ".work" / f) or "-" for f in MEMORY_FILES).encode()).hexdigest()


def digest_cache(inp):
    sid = "".join(c for c in str(inp.get("session_id", "nosession")) if c.isalnum() or c in "-_")
    return STATE_DIR / f"{sid}.digest"


def side_notes(proj, run):
    """Session-start lines for a side session (a plain session while rw runs)."""
    return [f"Side session: rw is running in this project (on {run.get('thread') or 'its first session'}, since "
            f"{run.get('started')}). Load the `converse` skill and follow its side-session rules: discuss and run quick "
            "probes freely, but write no .work or paper file and commit nothing, because rw's write guard would revert "
            "it. Anything the human keeps (capture, agenda changes, commitments) goes to the inbox: "
            "`python3 ~/dotclaude/scripts/rwctl.py inbox add --kind <kind> --text \"...\"`; rw applies it at its next "
            "session. To stop rw cleanly: `rw stop` (after the current thread) or `rw stop --soon` (after the current "
            "review round). `rw status` shows what it is doing."]


def conversation_notes(proj):
    """Session-start lines for conversation mode (a plain `claude` session, not under rw)."""
    out = ["Conversation mode: this session is a research discussion with the project's context. Load the `converse` "
           "skill now and follow it. Change no paper, claim, contract, model or agenda file during discussion. Work is "
           "committed only when the human asks for it or accepts your offer; then the `request` skill runs it. "
           "`raw:` prompts bypass the harness; `quick:` and `full:` prompts are commitments at once."]
    claude_md = next((p for p in (proj / "CLAUDE.md", proj / ".claude" / "CLAUDE.md") if p.is_file()), None)
    if (claude_md is None or "## Working mode" not in claude_md.read_text()
            or not (proj / ".work" / "threads.md").is_file()):
        out.append("This project predates conversation mode. Before anything else, run "
                   "`python3 ~/dotclaude/scripts/project_update.py` (one-time, idempotent) and commit its .work changes.")
    try:
        stubs = capture.pending(proj)
    except Exception:
        stubs = []
    for st in stubs[:3]:
        out.append(f"Capture pending from an earlier session ({st['stub']}, transcript {st['transcript']}). Offer its "
                   "capture dialog first, with the `capture` skill.")
    try:
        r = resources.scan(proj) if (proj / resources.MANIFEST).is_file() else None
    except Exception:
        r = None
    if r and (r["new"] or r["edited"] or r["deleted"]):
        listed = [f"new {x['path']}" for x in r["new"]] + [f"edited {x['path']}" for x in r["edited"]] + \
                 [f"deleted {x['path']}" for x in r["deleted"]]
        out.append("Unprocessed inputs in resources/: " + ", ".join(listed[:10]) +
                   (f" and {len(listed) - 10} more" if len(listed) > 10 else "") +
                   ". Tell the human, then process them as in the orch skill \"New inputs in resources/\" "
                   "(scan --warn, then record or raise each new file).")
    try:
        reqs = re.findall(r"^## (RQ\d+)\s*\n(?:- .*\n)*?- status: (open|deferred)\s*$",
                          (proj / ".work" / "requests.md").read_text(), re.M)
    except OSError:
        reqs = []
    if reqs:
        out.append("Requests not finished: " + ", ".join(f"{r} ({s})" for r, s in reqs) +
                   " (`python3 ~/dotclaude/scripts/request.py list`).")
    return out


def session_start(inp, proj):
    if load_baseline(inp) is None or inp.get("source") in ("startup", "clear"):
        save_baseline(inp, proj)
    parts = ["Research workflow project (.work/ present). Binding: .work/contract.md, model.md, glossary.md, claims.md, "
             "resources/BRIEF.md. Follow ~/.claude/rules-card.md."]
    run = None if os.environ.get("RW_LOOP") else (rwctl.running(proj) if rwctl else None)
    if run:
        parts += side_notes(proj, run)
    elif not os.environ.get("RW_LOOP"):
        parts += conversation_notes(proj)
        try:
            digest_cache(inp).unlink()  # the first prompt (or the first after compaction) gets the full digest
        except OSError:
            pass
    if inp.get("source") == "compact":
        parts.append("Context was just compacted. Before any other work: if this session changed .work/ or committed, "
                     "run /handoff now. Then re-read .work/contract.md, model.md and glossary.md before producing anything.")
    st = head_lines(proj / ".work" / "state.md", STATE_LINES)
    if st:
        parts.append("## .work/state.md\n" + st)
    ho = latest_handoff(proj)
    if ho:
        parts.append(f"## Latest handoff: .work/handoffs/{ho.name}\n" + head_lines(ho, HANDOFF_LINES))
    emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n\n".join(parts)}})


def save_prompt(inp):
    sid = request.session_key(inp.get("session_id"))
    p = request.saved_prompt_path(sid)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"prompt": inp.get("prompt"), "transcript": inp.get("transcript_path"),
                             "time": datetime.now().isoformat(timespec="seconds")}))
    return sid


def record_note(sid, why):
    return (f"\n{why} Load the `request` skill now and follow it. Step 1, before anything else: "
            "`python3 ~/dotclaude/scripts/request.py record --session " + sid +
            " --slug <slug> --title \"<title>\"` (add `--follow-up RQ<n>` if it only continues the request in "
            "progress).\n")


def prompt(inp, proj):
    ctx = RULES_CARD.read_text()
    text = str(inp.get("prompt") or "").lstrip()
    if not os.environ.get("RW_LOOP") and text:
        if text.lower().startswith("raw:"):
            ctx += ("\nraw: prompt. Answer it directly, outside the harness: do not load the request skill, record "
                    "nothing in resources/ or .work/, dispatch no agents, run no gates, commit nothing unless asked.\n")
        elif text.startswith("/"):
            pass
        elif re.match(r"(?i)(quick|full)\s*:", text) and side_session(proj):
            save_prompt(inp)
            ctx += ("\nSide session (rw is running): this commitment is queued, not run. "
                    "`python3 ~/dotclaude/scripts/rwctl.py inbox add --kind request --text \"<the prompt verbatim>\"`; "
                    "tell the human rw does it after its current thread. Do not load the request skill.\n")
        elif re.match(r"(?i)(quick|full)\s*:", text):
            ctx += record_note(save_prompt(inp), "Commitment (`quick:` or `full:` prefix): this prompt is a request.")
        else:
            save_prompt(inp)
            if side_session(proj):
                ctx += ("\nSide session (rw is running): discuss and probe freely with the project's context (`converse` "
                        "skill, side-session rules). Write no .work or paper file and commit nothing: rw would revert it. "
                        "Anything the human keeps (a capture, an agenda change, a commitment) goes to the inbox with "
                        "`python3 ~/dotclaude/scripts/rwctl.py inbox add`; rw applies it at its next session. "
                        "\"Stop rw\": run `rw stop` (or `rw stop --soon`).\n")
            else:
                ctx += ("\nConversation: discuss with the project's context (`converse` skill). Change no paper, claim, "
                        "contract, model or agenda file. Agenda changes (add, drop, reorder, a new slate) are planning: follow "
                        "~/dotclaude/skills/agenda/SKILL.md, no request. If the human asks for committed work (write it up, "
                        "prove it, restructure a section) or accepts your offer, load the `request` skill and "
                        "record the commitment: `python3 ~/dotclaude/scripts/request.py record --session " +
                        request.session_key(inp.get("session_id")) + " --slug <slug> --title \"<title>\" --scope \"<the scope agreed in the discussion, one or two sentences>\"` "
                        "(it records the human's last prompt verbatim, with its attachments).\n")
            cache, h = digest_cache(inp), memory_hash(proj)
            try:
                old = cache.read_text().strip()
            except OSError:
                old = None
            if old != h:
                d = digest(proj)
                if d:
                    ctx += "\n# Project memory\n\n" + d + "\n"
                try:
                    STATE_DIR.mkdir(parents=True, exist_ok=True)
                    cache.write_text(h)
                except OSError:
                    pass
            else:
                rel = relevant(proj, text)
                if rel:
                    ctx += "\nRelated in project memory:\n" + "\n".join(rel) + "\n"
    emit({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}})


def write_snapshot(inp, proj, why):
    """Snapshot handoff for work /handoff did not record. Returns the file path."""
    base = load_baseline(inp) or {}
    pending = unrecorded_work(inp, proj) or ([], [])
    ts = datetime.now().strftime("%Y%m%d-%H%M")
    tag = "auto-precompact" if why == "compaction" else "auto-limit"
    out = proj / ".work" / "handoffs" / f"{ts}-{tag}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    commits, changed = pending
    status = combined_status(proj) or "clean"
    out.write_text(
        f"# Snapshot handoff {ts} (automatic, before {why})\n\n"
        "Written by a hook, not by /handoff. The next orchestrator runs /handoff first; it folds this file in.\n\n"
        f"- HEADs at session start: {fmt_heads(base.get('heads') or {'project': base.get('head')})}\n"
        f"- HEADs now: {fmt_heads(heads(proj))}\n\n"
        "## Commits this session\n\n" + ("\n".join(f"- {c}" for c in commits) or "- none") + "\n\n"
        "## Unrecorded changes (paper, deliverable, claims)\n\n" + ("\n".join(f"- {c}" for c in changed) or "- none") + "\n\n"
        "## git status of both repos (project-relative paths)\n\n```\n" + status + "\n```\n")
    return out


def pre_compact(inp, proj):
    pending = unrecorded_work(inp, proj)
    if pending and inp.get("trigger") == "manual":
        sys.stderr.write(f"Research workflow: compaction blocked. This session made {describe(*pending)} "
                         "that .work/state.md does not record yet. Run /handoff first, then /compact.\n")
        sys.exit(2)
    if pending:
        # Auto-compaction: never block (blocking a context-limit recovery fails the request). Write a snapshot instead.
        out = write_snapshot(inp, proj, "compaction")
        print(f"This is a research workflow session. A snapshot handoff was written to .work/handoffs/{out.name}. "
              "The summary must say: run /handoff first after compaction. Keep the active brief ID, the gate and round "
              "in progress, and every open issue ID.")
        return
    print("This is a research workflow session. Keep the active brief ID, the gate and round in progress, "
          "and every open issue ID in the summary.")


def end_marker(proj):
    try:
        return json.loads((proj / ".work" / ".rw" / "end.json").read_text())
    except (OSError, ValueError):
        return None


def mark_stopped(proj, data):
    p = proj / ".work" / ".rw" / "end.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dict(data, stopped=True)) + "\n")


def this_run(data):
    return data is not None and data.get("run") == os.environ.get("RW_RUN", "manual")


def last_human_prompt(transcript_path):
    """Text of the last user message typed by the human (not a tool result, not a meta message), or None."""
    try:
        lines = Path(transcript_path).read_text().splitlines()
    except (OSError, TypeError):
        return None
    for line in reversed(lines):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") != "user" or e.get("isMeta"):
            continue
        c = (e.get("message") or {}).get("content")
        if isinstance(c, str):
            return c
        if isinstance(c, list):
            if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                continue
            texts = [x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"]
            if texts:
                return "\n".join(texts)
    return None


def is_orch_turn(inp):
    t = last_human_prompt(inp.get("transcript_path"))
    return t is not None and bool(re.search(r"(^|\s|<command-name>)/orch\b", t.strip()))


def stop(inp, proj):
    try:
        log_notified_usage(inp, proj)
    except Exception:
        pass
    if inp.get("stop_hook_active"):
        return
    if load_baseline(inp) is None:
        # .work/ appeared during the session (e.g. /intake), or the baseline was lost. Start tracking now.
        save_baseline(inp, proj)
        return
    pending = unrecorded_work(inp, proj)
    if pending:
        emit({"decision": "block", "reason":
              f"Research workflow: this session made {describe(*pending)} that .work/state.md does not record yet. "
              "Run /handoff before stopping (for a commitment in a plain session: finish the request's report step, which "
              "updates state.md)."})
        return
    end = end_marker(proj)
    if this_run(end):
        if not end.get("stopped"):
            mark_stopped(proj, end)  # bin/rw ends the session and acts on the outcome
        return
    if os.environ.get("RW_LOOP") and is_orch_turn(inp):
        emit({"decision": "block", "reason":
              "rw session: do not end the turn to ask the human or to wait. Ask with AskUserQuestion (decision card "
              "first) and continue. End the session only through /handoff (stage done, or context threshold). "
              "If you are blocked by an error you cannot resolve, run /handoff with outcome `error`."})


WORKFLOW_BRANCH = re.compile(r"(^|[\s:/+])(work/[\w./-]+|workflow-migration)\b")


def push_guard(inp, proj):
    """Deny a `git push` that could publish workflow state: a workflow branch (work/*, workflow-migration),
    --all or --mirror, anything run in .work/, or a plain push while the project repo is on a workflow branch."""
    cmd = str((inp.get("tool_input") or {}).get("command") or "")
    if not re.search(r"\bgit\b[^;&|\n]*\bpush\b", cmd):
        return False
    branch = git(proj, "rev-parse", "--abbrev-ref", "HEAD") or ""
    why = None
    if WORKFLOW_BRANCH.search(cmd):
        why = "names a workflow branch (work/*, workflow-migration); those stay local"
    elif re.search(r"--(all|mirror)\b", cmd):
        why = "--all or --mirror would publish local workflow branches"
    elif re.search(r"(^|[\s/])\.work\b", cmd):
        why = "the .work repo is local only and is never pushed"
    elif branch.startswith("work/") or branch == "workflow-migration":
        why = f"the project repo is on the workflow branch {branch}, which stays local"
    if why:
        emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
              "permissionDecisionReason": f"Push guard: {why}. Blocked: {cmd[:200]}"}})
    return bool(why)


def pre_tool_use(inp, proj):
    if inp.get("tool_name") == "Bash" and push_guard(inp, proj):
        return
    role = str(inp.get("agent_type") or "")
    role = role[:-len("-mythos")] if role.endswith("-mythos") else role
    if inp.get("tool_name") not in WRITE_TOOLS or (role not in REVIEWERS and role not in SCOPED_WRITERS):
        return
    ti = inp.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("notebook_path") or ""
    target = Path(raw) if os.path.isabs(raw) else Path(inp.get("cwd") or proj) / raw
    target = Path(os.path.realpath(target))
    if role in SCOPED_WRITERS:
        scope = Path(os.path.realpath(proj / ".work" / SCOPED_WRITERS[role]))
        if scope in target.parents:
            return
        why = f"may only write in .work/{SCOPED_WRITERS[role]}/"
    else:
        issues = Path(os.path.realpath(proj / ".work" / "issues"))
        inside = issues in target.parents
        if inp.get("tool_name") == "Write" and inside and not target.exists():
            return
        why = ("may only create new files in .work/issues/" if not inside or inp.get("tool_name") != "Write"
               else "may not overwrite an existing file in .work/issues/")
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": f"Write guard: {role} {why}. Blocked: {raw}"}})


# Notifications, usage, context and limits

def notify(title, message):
    cmd = os.environ.get("RW_NOTIFY_CMD")
    try:
        if cmd:
            subprocess.run([cmd, title, message], timeout=5)
        elif sys.platform == "darwin":
            esc = lambda x: x.replace("\\", "\\\\").replace('"', '\\"')
            subprocess.Popen(["osascript", "-e",
                              f'display notification "{esc(message)}" with title "{esc(title)}" sound name "Glass"'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def status_cache_path(inp):
    sid = "".join(c for c in str(inp.get("session_id", "nosession")) if c.isalnum() or c in "-_")
    return STATE_DIR / f"{sid}.status.json"


def load_status(inp):
    try:
        return json.loads(status_cache_path(inp).read_text())
    except (OSError, ValueError):
        return {}


def context_tokens(st):
    """Tokens in the context window, from the cached statusline data. None if unknown."""
    cw = st.get("context_window") or {}
    cu = cw.get("current_usage") or {}
    if cu:
        return sum(int(cu.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    pct, size = cw.get("used_percentage"), cw.get("context_window_size")
    if pct is not None and size:
        return int(float(pct) * int(size) / 100)
    return None


def context_threshold(st):
    size = (st.get("context_window") or {}).get("context_window_size")
    return min(CONTEXT_LIMIT, int(CONTEXT_FRACTION * int(size))) if size else CONTEXT_LIMIT


def ask(inp, proj):
    qs = (inp.get("tool_input") or {}).get("questions") or []
    first = qs[0].get("question", "") if qs and isinstance(qs[0], dict) else ""
    more = f" (+{len(qs) - 1} more)" if len(qs) > 1 else ""
    notify(f"rw: input needed in {proj.name}", (first[:150] + more) or "A question is waiting.")


def find_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_key(v, key)
            if r is not None:
                return r
    return None


def record_dispatch(proj, prompt, role, tokens, session):
    m = re.search(r"\.work/briefs/([\w.-]+)\.md", str(prompt or ""))
    brief = m.group(1) if m else "none"
    stage_type = "other"
    if m:
        try:
            sm = re.search(r"^- stage type:\s*`?([\w-]+)", (proj / ".work" / "briefs" / f"{brief}.md").read_text(), re.M)
            stage_type = sm.group(1) if sm else "other"
        except OSError:
            pass
    import budgets
    budgets.log(proj, stage_type, brief, str(role or "general-purpose"), int(tokens), session or "-")


NOTE_RX = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)


def log_notified_usage(inp, proj):
    """Agent dispatches run in the background, so their tokens arrive later, in task notifications in the transcript
    (<tool-use-id>, <subagent_tokens>). Log each dispatch once; a resumed agent's later notification logs the increase."""
    try:
        lines = Path(inp.get("transcript_path")).read_text().splitlines()
    except (OSError, TypeError):
        return
    calls, seen_tokens = {}, {}
    for line in lines:
        if '"Agent"' in line and "tool_use" in line:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            for c in ((e.get("message") or {}).get("content") or []) if isinstance((e.get("message") or {}).get("content"), list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Agent":
                    calls[c.get("id")] = c.get("input") or {}
        if "subagent_tokens" in line:
            text = line.replace("\\n", "\n")
            for block in NOTE_RX.findall(text):
                tid = re.search(r"<tool-use-id>([\w-]+)</tool-use-id>", block)
                tok = re.search(r"<subagent_tokens>(\d+)</subagent_tokens>", block)
                if tid and tok:
                    seen_tokens[tid.group(1)] = max(seen_tokens.get(tid.group(1), 0), int(tok.group(1)))
    if not seen_tokens:
        return
    store = proj / ".work" / ".rw" / "usage-seen.json"
    try:
        logged = json.loads(store.read_text())
    except (OSError, ValueError):
        logged = {}
    changed = False
    for tid, tok in seen_tokens.items():
        delta = tok - int(logged.get(tid, 0))
        if delta <= 0:
            continue
        ti = calls.get(tid, {})
        record_dispatch(proj, ti.get("prompt"), ti.get("subagent_type"), delta, inp.get("session_id"))
        logged[tid] = tok
        changed = True
    if changed:
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps(logged))


def post_agent(inp, proj):
    ti = inp.get("tool_input") or {}
    tokens = find_key(inp.get("tool_response"), "totalTokens")
    if isinstance(tokens, (int, float)) and tokens > 0:  # a synchronous dispatch reports its tokens at once
        record_dispatch(proj, ti.get("prompt"), ti.get("subagent_type"), tokens, inp.get("session_id"))
        tid = inp.get("tool_use_id")
        if tid:
            store = proj / ".work" / ".rw" / "usage-seen.json"
            try:
                logged = json.loads(store.read_text())
            except (OSError, ValueError):
                logged = {}
            logged[tid] = int(tokens)
            store.parent.mkdir(parents=True, exist_ok=True)
            store.write_text(json.dumps(logged))
    log_notified_usage(inp, proj)
    req = rwctl.stop_request(proj) if (rwctl and os.environ.get("RW_LOOP")) else None
    if req and req.get("when") == "round":
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
              "The human asked rw to stop at the next clean point. Do not start another dispatch or review round. "
              "Finish the bookkeeping of the current round (reports committed, review log row, review_status.py), then "
              "run /handoff context \"stopped on request\". rw then ends the loop."}})
        return
    st = load_status(inp)
    used = context_tokens(st)
    if used is not None and used >= context_threshold(st):
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
              f"Context threshold reached ({used // 1000}k tokens in context, threshold {context_threshold(st) // 1000}k). "
              "Do not start another dispatch or review round. Finish the bookkeeping of the current round "
              "(reports committed, review log row, review_status.py), then run /handoff with outcome `context`. "
              "bin/rw starts a fresh session that resumes from the files."}})


def reset_time(st):
    rl = st.get("rate_limits") or {}
    full = [w for w in rl.values() if isinstance(w, dict) and float(w.get("used_percentage") or 0) >= 99]
    pool = full or [w for k, w in rl.items() if k == "five_hour" and isinstance(w, dict)]
    times = [int(w["resets_at"]) for w in pool if w.get("resets_at")]
    return max(times) if times else None


def stop_failure(inp, proj):
    if inp.get("error") != "rate_limit":
        return
    snap = write_snapshot(inp, proj, "usage limit") if unrecorded_work(inp, proj) else None
    resets = reset_time(load_status(inp))
    data = {"run": os.environ.get("RW_RUN", "manual"), "outcome": "limit", "reason": "subscription usage limit",
            "resets_at": resets, "snapshot": snap.name if snap else None,
            "time": datetime.now().isoformat(timespec="seconds"), "stopped": True}
    p = proj / ".work" / ".rw" / "end.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data) + "\n")
    when = datetime.fromtimestamp(resets).strftime("%H:%M") if resets else "the reset"
    notify(f"rw: usage limit in {proj.name}", f"Paused. Resumes after {when}.")


def statusline(inp):
    """Print the status line and cache the input for the other hooks. Runs in every project."""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        status_cache_path(inp).write_text(json.dumps(inp))
    except OSError:
        pass
    cw = inp.get("context_window") or {}
    pct = cw.get("used_percentage")
    model = (inp.get("model") or {}).get("display_name") or ""
    parts = [model] if model else []
    parts.append(f"ctx {int(float(pct))}%" if pct is not None else "ctx -")
    proj = project_dir(inp)
    st = proj / ".work" / "state.md"
    if st.is_file():
        m = re.search(r"^- stage:\s*(.+)$", st.read_text(), re.M)
        if m:
            parts.append(m.group(1).strip()[:40])
    print(" | ".join(parts))


def session_end(inp, proj):
    """Conversation sessions that ended without a capture leave a stub; the next session offers the capture dialog."""
    try:
        log_notified_usage(inp, proj)
    except Exception:
        pass
    if os.environ.get("RW_LOOP"):
        return
    if not request.saved_prompt_path(request.session_key(inp.get("session_id"))).is_file():
        return  # no conversation prompt in this session
    capture.do_stub(proj, inp.get("session_id"), inp.get("transcript_path") or "unknown")


EVENTS = {"session-start": session_start, "prompt": prompt, "pre-compact": pre_compact,
          "stop": stop, "pre-tool-use": pre_tool_use, "ask": ask, "post-agent": post_agent,
          "stop-failure": stop_failure, "session-end": session_end, "statusline": statusline}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in EVENTS:
        sys.stderr.write(f"usage: rw_hooks.py {{{'|'.join(EVENTS)}}}\n")
        return 0
    try:
        inp = json.loads(sys.stdin.read() or "{}")
        if sys.argv[1] == "statusline":
            statusline(inp)
            return 0
        proj = project_dir(inp)
        if not (proj / ".work").is_dir():
            return 0
        if IMPORT_ERROR is not None:
            raise IMPORT_ERROR
        EVENTS[sys.argv[1]](inp, proj)
    except SystemExit:
        raise
    except Exception as e:  # fail open
        if os.environ.get("RW_HOOKS_DEBUG"):
            raise
        sys.stderr.write(f"rw_hooks: internal error ignored: {e}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
