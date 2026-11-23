#!/usr/bin/env python3
"""Automatic token budgets for the research workflow. Stdlib only. Budgets are never a human decision.

Usage:
  budgets.py get <stage-type>            the budget for one brief of this stage type (calibrated, else default)
  budgets.py log --root R --stage-type T --brief B --role ROLE --tokens N [--session S]
                                         append one dispatch to R/.work/usage.tsv and to the global log
  budgets.py recalibrate                 rewrite budgets.json from the global log
  budgets.py mark --root R --thread T (start|end)
                                         record the 5-hour subscription limit percentage now (from the status-line
                                         cache of the newest session in this project) for thread T
  budgets.py usage --root R --thread T   one line for the human, information only: share of the 5-hour limit between
                                         the thread's marks, agent dispatches and their tokens (briefs named `T-...`)

Files:
  skills/model-routing/budgets.default.json   defaults, tracked
  skills/model-routing/budgets.json           calibrated values, git-ignored ($RW_BUDGETS overrides the path)
  ~/.claude/rw-usage.tsv                      global log across projects ($RW_USAGE_GLOBAL overrides the path)

Recalibration: per stage type, the total tokens of each brief in the global log; with at least 3 briefs,
budget = 90th percentile x 1.25, rounded up to 10k. Fewer briefs: the default.
"""
import argparse
import math
import os
import sys
from datetime import datetime
from pathlib import Path

ROUTING = Path(__file__).resolve().parent.parent / "skills" / "model-routing"
DEFAULTS = ROUTING / "budgets.default.json"
HEADER = "time\tsession\tstage_type\tbrief\trole\ttokens\n"
GLOBAL_HEADER = "time\tproject\tstage_type\tbrief\trole\ttokens\n"
MIN_SAMPLES = 3


def hooks_state_dir():
    import tempfile
    return Path(os.environ.get("RW_HOOKS_STATE_DIR", Path(tempfile.gettempdir()) / "rw-hooks"))


def limit_now(root):
    """(used_percentage, resets_at) of the 5-hour limit from the newest status-line cache of a session in `root`."""
    import json
    root = Path(root).resolve()
    best = None
    for f in hooks_state_dir().glob("*.status.json"):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        ws = d.get("workspace") or {}
        dirs = {str(Path(x).resolve()) for x in (d.get("cwd"), ws.get("current_dir"), ws.get("project_dir")) if x}
        if str(root) not in dirs:
            continue
        w = (d.get("rate_limits") or {}).get("five_hour") or {}
        if w.get("used_percentage") is None:
            continue
        m = f.stat().st_mtime
        if best is None or m > best[0]:
            best = (m, float(w["used_percentage"]), w.get("resets_at"))
    return (best[1], best[2]) if best else (None, None)


def marks_path(root):
    return Path(root) / ".work" / ".rw" / "usage-marks.json"


def mark(root, thread, which):
    import json
    pct, resets = limit_now(root)
    p = marks_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(p.read_text())
    except (OSError, ValueError):
        data = {}
    data.setdefault(thread, {})[which] = {"pct": pct, "resets_at": resets, "time": datetime.now().isoformat(timespec="seconds")}
    p.write_text(json.dumps(data, indent=2) + "\n")
    return pct


def usage_line(root, thread):
    import json
    try:
        m = json.loads(marks_path(root).read_text()).get(thread, {})
    except (OSError, ValueError):
        m = {}
    n = tok = 0
    p = Path(root) / ".work" / "usage.tsv"
    for line in p.read_text().splitlines()[1:] if p.is_file() else []:
        c = line.split("\t")
        if len(c) >= 6 and (c[3] == thread or c[3].startswith(thread + "-")) and c[5].isdigit():
            n, tok = n + 1, tok + int(c[5])
    parts = []
    s, e = m.get("start") or {}, m.get("end") or {}
    if s.get("pct") is not None and e.get("pct") is not None:
        if s.get("resets_at") and e.get("resets_at") and s["resets_at"] != e["resets_at"]:
            share = (100 - s["pct"]) + e["pct"]
            parts.append(f"about {share:.0f}% of your 5-hour limit (across a reset)")
        else:
            parts.append(f"about {max(e['pct'] - s['pct'], 0):.0f}% of your 5-hour limit")
    parts.append(f"{n} agent dispatches" + (f", {tok // 1000}k tokens in agents" if tok else ""))
    return f"Usage of {thread} (information only): " + ", ".join(parts) + "."


def calibrated_path():
    return Path(os.environ.get("RW_BUDGETS", ROUTING / "budgets.json"))


def global_path():
    return Path(os.environ.get("RW_USAGE_GLOBAL", Path.home() / ".claude" / "rw-usage.tsv"))


def _load(p):
    import json
    try:
        return {k: v for k, v in json.loads(Path(p).read_text()).items() if not k.startswith("_")}
    except (OSError, ValueError):
        return {}


def get(stage_type):
    cal, dfl = _load(calibrated_path()), _load(DEFAULTS)
    key = stage_type if stage_type in dfl or stage_type in cal else "other"
    return int(cal.get(key) or dfl.get(key) or dfl.get("other", 300000))


def _append(p, header, row):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.is_file() or p.stat().st_size == 0
    with p.open("a") as f:
        if new:
            f.write(header)
        f.write("\t".join(str(x).replace("\t", " ") for x in row) + "\n")


def log(root, stage_type, brief, role, tokens, session="-"):
    t = datetime.now().strftime("%Y-%m-%dT%H:%M")
    _append(Path(root) / ".work" / "usage.tsv", HEADER, [t, session, stage_type, brief, role, int(tokens)])
    _append(global_path(), GLOBAL_HEADER, [t, Path(root).resolve(), stage_type, brief, role, int(tokens)])


def percentile(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def recalibrate():
    import json
    totals = {}
    p = global_path()
    if p.is_file():
        for line in p.read_text().splitlines()[1:]:
            c = line.split("\t")
            if len(c) >= 6 and c[5].strip().isdigit():
                key = (c[2], c[1], c[3])
                totals[key] = totals.get(key, 0) + int(c[5])
    per_type = {}
    for (st, _, _), n in totals.items():
        per_type.setdefault(st, []).append(n)
    dfl = _load(DEFAULTS)
    out = {"_doc": "Generated by budgets.py recalibrate. Do not edit."}
    for st in sorted(set(dfl) | set(per_type)):
        xs = per_type.get(st, [])
        if len(xs) >= MIN_SAMPLES:
            out[st] = int(math.ceil(percentile(xs, 0.9) * 1.25 / 10000) * 10000)
        elif st in dfl:
            out[st] = dfl[st]
    calibrated_path().write_text(json.dumps(out, indent=2) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("get"); p.add_argument("stage_type")
    p = sub.add_parser("log")
    for k in ("--root", "--stage-type", "--brief", "--role", "--tokens"):
        p.add_argument(k, required=True)
    p.add_argument("--session", default="-")
    sub.add_parser("recalibrate")
    p = sub.add_parser("mark"); p.add_argument("--root", default="."); p.add_argument("--thread", required=True)
    p.add_argument("which", choices=("start", "end"))
    p = sub.add_parser("usage"); p.add_argument("--root", default="."); p.add_argument("--thread", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "mark":
        pct = mark(a.root, a.thread, a.which)
        print(f"{a.thread} {a.which}: " + (f"{pct:.0f}% of the 5-hour limit used" if pct is not None else "limit unknown"))
        return 0
    if a.cmd == "usage":
        print(usage_line(a.root, a.thread))
        return 0
    if a.cmd == "get":
        print(get(a.stage_type))
    elif a.cmd == "log":
        log(a.root, a.stage_type, a.brief, a.role, a.tokens, a.session)
    else:
        out = recalibrate()
        print(f"budgets.json: {len(out) - 1} stage types")
    return 0


if __name__ == "__main__":
    sys.exit(main())
