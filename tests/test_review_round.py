import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "review_status"
RR = ROOT / "scripts" / "review_round.py"


def g(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, check=True).stdout


def project(tmp_path):
    root = tmp_path / "p"
    shutil.copytree(FIX / "open", root)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "repos.py"), "--root", str(root), "init"], check=True,
                   capture_output=True)
    for repo in (root, root / ".work"):
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
    return root


def test_one_call_records_a_round(tmp_path):
    root = project(tmp_path)
    rep = {"gate": "G1", "reviewer": "conformance-reviewer", "model": "m", "artifact": "paper/lemma.tex",
           "commit": "x+y", "issues": [], "verdict": "accept"}
    p = root / ".work/issues/lemma.G1.conformance-reviewer.r2.json"
    p.write_text(json.dumps(rep))
    before = g(root / ".work", "rev-list", "--count", "HEAD").strip()
    r = subprocess.run([sys.executable, str(RR), "lemma", "--root", str(root), "--gate", "G1", "--reviewer",
                        "conformance-reviewer", "--round", "2", "--model", "claude-sonnet-5-5", "--report", str(p),
                        "--name", "lemma 1"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "overall:" in r.stdout
    brief = (root / ".work/briefs/S1-lemma.md").read_text()
    row = [l for l in brief.splitlines() if l.startswith("| 2 | G1 |")]
    assert row and "accept | 0 | 0 | 0 | paper/lemma.tex=" in row[0] and "claims=" in row[0]
    assert int(g(root / ".work", "rev-list", "--count", "HEAD")) == int(before) + 1
    assert g(root / ".work", "log", "-1", "--format=%s").strip() == "review lemma 1, round 2"
    assert g(root / ".work", "status", "--short").strip() == ""


def test_invalid_report_is_not_recorded(tmp_path):
    root = project(tmp_path)
    p = root / ".work/issues/lemma.G1.conformance-reviewer.r2.json"
    p.write_text(json.dumps({"gate": "G1"}))
    r = subprocess.run([sys.executable, str(RR), "lemma", "--root", str(root), "--gate", "G1", "--reviewer",
                        "conformance-reviewer", "--round", "2", "--model", "m", "--report", str(p)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "invalid report" in r.stderr
    assert "| 2 | G1 |" not in (root / ".work/briefs/S1-lemma.md").read_text()
