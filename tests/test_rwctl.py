import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CTL = ROOT / "scripts" / "rwctl.py"
sys.path.insert(0, str(ROOT / "scripts"))
import rwctl  # noqa: E402


def run(root, *args):
    return subprocess.run([sys.executable, str(CTL), "--root", str(root), *args], capture_output=True, text=True)


def test_running_marker_and_stale_pid(tmp_path):
    (tmp_path / ".work").mkdir()
    assert rwctl.running(tmp_path) is None
    rwctl.mark_running(tmp_path, os.getpid(), "r1", "T7 (M4)")
    assert rwctl.running(tmp_path)["thread"] == "T7 (M4)"
    assert "running since" in run(tmp_path, "status").stdout
    (tmp_path / ".work/.rw/running.json").write_text(json.dumps({"pid": 999999, "run": "x"}))
    assert rwctl.running(tmp_path) is None and run(tmp_path, "stop").returncode == 1


def test_stop_never_weakens(tmp_path):
    (tmp_path / ".work").mkdir()
    rwctl.mark_running(tmp_path, os.getpid(), "r1", "x")
    assert run(tmp_path, "stop", "--soon").returncode == 0
    run(tmp_path, "stop")
    assert rwctl.stop_request(tmp_path)["when"] == "round"


def test_inbox_order_and_done(tmp_path):
    (tmp_path / ".work").mkdir()
    run(tmp_path, "inbox", "add", "--kind", "idea", "--text", "try a weaker network model")
    run(tmp_path, "inbox", "add", "--kind", "request", "--text", "quick: fix the typo", "--scope", "intro only")
    run(tmp_path, "inbox", "add", "--kind", "agenda", "--text", "make the proofs first")
    items = json.loads(run(tmp_path, "inbox", "list", "--json").stdout)
    assert [e["kind"] for e in items] == ["agenda", "request", "idea"] and items[1]["scope"] == "intro only"
    assert run(tmp_path, "inbox", "done", items[0]["name"]).returncode == 0
    assert len(rwctl.inbox_list(tmp_path)) == 2 and (tmp_path / ".work/.rw/inbox/done" / items[0]["name"]).is_file()
    assert run(tmp_path, "inbox", "add", "--kind", "nope", "--text", "x").returncode == 2


def test_notify_uses_iterm_escape_on_the_session_tty(tmp_path, monkeypatch):
    tty = tmp_path / "tty"
    tty.write_text("")
    monkeypatch.delenv("RW_NOTIFY_CMD", raising=False)
    monkeypatch.setenv("TERM_PROGRAM", "iTerm.app")
    monkeypatch.setenv("RW_NOTIFY_TTY", str(tty))
    rwctl.notify("rw: input needed in proj", "Approve the model?\a")
    assert tty.read_text() == "\033]9;rw: input needed in proj: Approve the model? \a"
