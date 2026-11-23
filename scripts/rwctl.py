#!/usr/bin/env python3
"""Control of a running `rw` loop in a research workflow project: run marker, graceful stop, side-session inbox.
Stdlib only. Everything lives in .work/.rw/, which the .work repo ignores, so nothing here ever makes a repo dirty.

  .work/.rw/running.json   written by bin/rw while its loop runs: pid, run, started, thread. A marker whose pid is gone
                           is stale and ignored.
  .work/.rw/stop.json      a stop request: `thread` (rw starts no new session; the current one finishes its thread) or
                           `round` (the orchestrator also hands off after the current review round's bookkeeping).
  .work/.rw/inbox/         things kept in a side session (a plain session while rw runs): captured ideas, questions,
                           dead ends, decisions, session summaries, agenda changes, commitments. The orchestrator applies
                           them at the start of its next session and moves each to inbox/done/.

Usage (run from the project root, or pass --root):
  rwctl.py status                          is rw running, on which thread, since when, is a stop pending, inbox size
  rwctl.py stop [--soon]                   ask rw to stop after the current thread (--soon: after the current round)
  rwctl.py inbox add --kind K --text T [--scope S] [--session SID]
        K: agenda | idea | question | deadend | decision | summary | request. For a dead end, T is "what | why".
  rwctl.py inbox list [--json]             entries not yet applied, oldest first, agenda first
  rwctl.py inbox done NAME                 move an applied entry to inbox/done/
Exit 0 on success, 1 if `stop` finds no running rw, 2 on usage errors.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

RW_DIR = Path(".work") / ".rw"
KINDS = ("agenda", "idea", "question", "deadend", "decision", "summary", "request")
ORDER = {"agenda": 0, "request": 1}


def session_tty():
    """The terminal device of the nearest ancestor process that has one (the Claude session or the rw loop)."""
    import subprocess
    if os.environ.get("RW_NOTIFY_TTY"):
        return os.environ["RW_NOTIFY_TTY"]
    pid = os.getpid()
    for _ in range(10):
        try:
            out = subprocess.run(["ps", "-o", "ppid=,tty=", "-p", str(pid)], capture_output=True, text=True,
                                 timeout=3).stdout.split()
        except (OSError, subprocess.SubprocessError):
            return None
        if len(out) < 2:
            return None
        if out[1] not in ("??", "-"):
            return f"/dev/{out[1]}"
        pid = int(out[0])
    return None


def notify(title, message):
    """Desktop notification. In iTerm2 it is iTerm2's own (escape code OSC 9 written to the session's terminal), so
    clicking it brings that tab to the front. Elsewhere on macOS: an AppleScript notification. $RW_NOTIFY_CMD overrides."""
    import subprocess
    cmd = os.environ.get("RW_NOTIFY_CMD")
    text = f"{title}: {message}".replace("\a", " ").replace("\033", " ")
    try:
        if cmd:
            subprocess.run([cmd, title, message], timeout=5)
            return
        if os.environ.get("TERM_PROGRAM") == "iTerm.app" or os.environ.get("LC_TERMINAL") == "iTerm2":
            tty = session_tty()
            if tty:
                with open(tty, "w") as f:
                    f.write(f"\033]9;{text}\a")
                return
        if sys.platform == "darwin":
            esc = lambda x: x.replace("\\", "\\\\").replace('"', '\\"')
            subprocess.Popen(["osascript", "-e",
                              f'display notification "{esc(message)}" with title "{esc(title)}" sound name "Glass"'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def d(root):
    return Path(root) / RW_DIR


def read(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, TypeError):
        return False


def running(root):
    """The run marker of a live rw loop, or None."""
    m = read(d(root) / "running.json")
    return m if m and alive(m.get("pid")) else None


def mark_running(root, pid, run, thread):
    p = d(root) / "running.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    old = read(p) or {}
    started = old.get("started") if old.get("pid") == pid else None
    p.write_text(json.dumps({"pid": pid, "run": run, "thread": thread,
                             "started": started or datetime.now().isoformat(timespec="seconds"),
                             "updated": datetime.now().isoformat(timespec="seconds")}) + "\n")


def clear_running(root, pid):
    p = d(root) / "running.json"
    m = read(p)
    if m and m.get("pid") == pid:
        p.unlink()


def request_stop(root, when):
    p = d(root) / "stop.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    old = read(p) or {}
    if old.get("when") == "round":
        when = "round"  # never weaken an earlier, sooner request
    p.write_text(json.dumps({"when": when, "time": datetime.now().isoformat(timespec="seconds")}) + "\n")


def stop_request(root):
    return read(d(root) / "stop.json")


def clear_stop(root):
    try:
        (d(root) / "stop.json").unlink()
    except OSError:
        pass


def inbox_add(root, kind, text, scope=None, session=None):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    if not str(text).strip():
        raise ValueError("empty text")
    box = d(root) / "inbox"
    box.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    base = f"{now.strftime('%Y%m%d-%H%M%S')}-{kind}"
    p, n = box / f"{base}.json", 1
    while p.exists():
        p, n = box / f"{base}-{n}.json", n + 1
    p.write_text(json.dumps({"kind": kind, "text": str(text).strip(), "scope": scope, "session": session,
                             "time": now.isoformat(timespec="seconds")}, indent=2) + "\n")
    return p.name


def inbox_list(root):
    box = d(root) / "inbox"
    items = []
    for p in sorted(box.glob("*.json")) if box.is_dir() else []:
        e = read(p)
        if e:
            items.append(dict(e, name=p.name))
    return sorted(items, key=lambda e: (ORDER.get(e["kind"], 2), e["name"]))


def inbox_done(root, name):
    src = d(root) / "inbox" / name
    if not src.is_file():
        raise ValueError(f"no inbox entry {name}")
    dst = d(root) / "inbox" / "done" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dst)


def status_lines(root):
    m = running(root)
    s = stop_request(root)
    n = len(inbox_list(root))
    out = [f"rw: running since {m['started']}, on {m.get('thread') or 'its first session'} (pid {m['pid']})" if m
           else "rw: not running"]
    if s:
        out.append("stop requested: " + ("after the current review round" if s["when"] == "round" else
                                         "after the current thread") + f" (asked {s['time']})")
    out.append(f"inbox: {n} item(s) waiting for the next rw session" if n else "inbox: empty")
    tc = Path(root) / RW_DIR / "thread-commits"
    k = len([x for x in tc.read_text().splitlines() if x.strip()]) if tc.is_file() else 0
    if k:
        out.append(f"paper: {k} workflow commit(s) waiting for the thread's approval; they become one commit then. "
                   "Do not push before that.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("stop"); p.add_argument("--soon", action="store_true")
    p = sub.add_parser("inbox"); isub = p.add_subparsers(dest="icmd", required=True)
    q = isub.add_parser("add"); q.add_argument("--kind", required=True, choices=KINDS); q.add_argument("--text", required=True)
    q.add_argument("--scope"); q.add_argument("--session")
    q = isub.add_parser("list"); q.add_argument("--json", action="store_true")
    q = isub.add_parser("done"); q.add_argument("name")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not (root / ".work").is_dir():
        print("rwctl: no .work/ here: run from the project root", file=sys.stderr)
        return 2
    try:
        if a.cmd == "status":
            print("\n".join(status_lines(root)))
            return 0
        if a.cmd == "stop":
            if not running(root):
                print("rw is not running here; nothing to stop")
                return 1
            request_stop(root, "round" if a.soon else "thread")
            print("rw will stop " + ("after the current review round, at a clean point" if a.soon
                                     else "when the current thread's session ends") +
                  ". It starts no new session and notifies you when it has stopped.")
            return 0
        if a.icmd == "add":
            print(inbox_add(root, a.kind, a.text, a.scope, a.session))
        elif a.icmd == "list":
            items = inbox_list(root)
            if a.json:
                print(json.dumps(items, indent=2))
            else:
                for e in items:
                    print(f"{e['name']}: {e['kind']}: {e['text']}" + (f" (scope: {e['scope']})" if e.get("scope") else ""))
                if not items:
                    print("inbox empty")
        elif a.icmd == "done":
            inbox_done(root, a.name)
            print(f"{a.name} applied")
        return 0
    except ValueError as e:
        print(f"rwctl: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
