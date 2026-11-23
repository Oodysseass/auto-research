#!/usr/bin/env python3
"""Record one review round in one call. Stdlib only. Run from the project root (or pass --root).

Usage:
  review_round.py <slug> --gate G1 --reviewer conformance-reviewer --round 2 --model claude-sonnet-5-5 \
                  --report .work/issues/<slug>.G1.conformance-reviewer.r2.json [--brief .work/briefs/<id>.md] [--name N]

It replaces the manual steps of a round:
  1. validates the report against schemas/issue-report.schema.json (an invalid report is not recorded: exit 1);
  2. appends the Review log row to the brief: round, gate, reviewer, model, commit (`<project>+<.work>`), verdict,
     counts by severity, and the content hashes (the same cell as `review_status.py --hashes`);
  3. commits the `.work` repo once: the report, any producer responses and rulings for this slug, and the brief,
     with the message "review <name>, round <n>" (name: --name, else the slug with spaces);
  4. prints the `review_status.py` verdict lines, ending with `overall: ...`.
Exit 0 when recorded, 1 on an invalid report, 2 on usage errors.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import repos  # noqa: E402
import review_status  # noqa: E402
from validate_issue_json import check  # noqa: E402

SCHEMA = HERE.parent / "schemas" / "issue-report.schema.json"
HEADER = "| round | gate | reviewer | model | commit | verdict | blocking | major | minor | hashes |"


def add_row(brief, row):
    text = Path(brief).read_text()
    if "## Review log" not in text:
        text = text.rstrip("\n") + "\n\n## Review log\n\n" + HEADER + "\n|---|---|---|---|---|---|---|---|---|---|\n"
    head, _, rest = text.partition("## Review log")
    lines = rest.split("\n")
    last = max((i for i, l in enumerate(lines) if l.strip().startswith("|")), default=None)
    if last is None:
        lines[1:1] = ["", HEADER, "|---|---|---|---|---|---|---|---|---|---|", row]
    else:
        lines.insert(last + 1, row)
    Path(brief).write_text(head + "## Review log" + "\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--root", default=".")
    for k in ("gate", "reviewer", "model", "report"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--brief")
    ap.add_argument("--name")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    issues = root / ".work" / "issues"
    rep_path = Path(a.report) if Path(a.report).is_absolute() else root / a.report
    try:
        data = json.loads(rep_path.read_text())
    except (OSError, ValueError) as e:
        print(f"review_round: cannot read {a.report}: {e}", file=sys.stderr)
        return 1
    errs = check(data, json.loads(SCHEMA.read_text()))
    if errs:
        print(f"review_round: invalid report, not recorded: {a.report}", file=sys.stderr)
        for e in errs:
            print(f"  {e}", file=sys.stderr)
        return 1
    briefs = [Path(a.brief) if Path(a.brief).is_absolute() else root / a.brief] if a.brief else \
        review_status.find_briefs(issues, a.slug)
    if not briefs:
        print(f"review_round: no brief with `- artifact slug: {a.slug}`; pass --brief", file=sys.stderr)
        return 2
    brief = briefs[-1]
    fields = review_status.parse_brief(brief)[0]
    try:
        hashes = review_status.format_hashes(review_status.content_hashes(root, fields))
    except ValueError as e:
        print(f"review_round: {e}", file=sys.stderr)
        return 2
    counts = {s: sum(1 for i in data.get("issues", []) if i.get("severity") == s) for s in ("blocking", "major", "minor")}
    try:
        commit = repos.rev(root)
    except Exception:
        commit = "none"
    add_row(brief, f"| {a.round} | {a.gate} | {a.reviewer} | {a.model} | {commit} | {data.get('verdict', '?')} | "
                   f"{counts['blocking']} | {counts['major']} | {counts['minor']} | {hashes} |")
    work = root / ".work"
    paths = [str(brief.relative_to(work))] + [str(p.relative_to(work)) for p in issues.glob(f"{a.slug}.*.json")]
    g = ["git", "-C", str(work)]
    subprocess.run(g + ["add", "--"] + paths, check=True, capture_output=True)
    if subprocess.run(g + ["diff", "--cached", "--quiet"]).returncode != 0:
        name = a.name or a.slug.replace("-", " ")
        subprocess.run(g + ["commit", "-qm", f"review {name}, round {a.round}"], check=True, capture_output=True)
    return review_status.main([str(issues), a.slug, "--brief", str(brief)])


if __name__ == "__main__":
    sys.exit(main())
