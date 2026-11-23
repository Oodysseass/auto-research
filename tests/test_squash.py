import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
REPOS = ROOT / "scripts" / "repos.py"


def g(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, check=check).stdout.strip()


def run(root, *args):
    return subprocess.run([sys.executable, str(REPOS), "--root", str(root), *args], capture_output=True, text=True)


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "proj"
    (p / ".work").mkdir(parents=True)
    (p / "paper").mkdir()
    (p / "paper" / "main.tex").write_text("v0\n")
    g(p.parent, "init", "-q", str(p))
    assert run(p, "init").returncode == 0
    for repo in (p, p / ".work"):
        g(repo, "add", "-A")
        g(repo, "commit", "-qm", "init")
    return p


def workflow_commit(p, text, msg):
    (p / "paper" / "main.tex").write_text(text)
    r = subprocess.run([sys.executable, str(REPOS), "--root", str(p), "commit", "-m", msg], capture_output=True,
                       text=True, env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                                       "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin"})
    assert r.returncode == 0, r.stderr


def test_squash_combines_workflow_commits(proj):
    base = run(proj, "rev").stdout.strip()
    workflow_commit(proj, "v1\n", "revise intro, wip")
    workflow_commit(proj, "v2\n", "fix typo")
    assert "2 workflow commit" in run(proj, "pending").stdout
    (proj / "paper" / "notes.tex").write_text("human draft, not committed\n")
    r = run(proj, "squash", "--since", base, "-m", "rewrite the introduction")
    assert r.returncode == 0, r.stdout + r.stderr
    log = g(proj, "log", "--format=%s").splitlines()
    assert log == ["rewrite the introduction", "init"]
    assert (proj / "paper" / "main.tex").read_text() == "v2\n"
    assert "?? paper/notes.tex" in g(proj, "status", "--short", "--untracked-files=all")
    assert "M " not in g(proj, "status", "--short")
    assert "no workflow commits" in run(proj, "pending").stdout
    assert "combined into one commit" in (proj / ".work" / "decisions.md").read_text()


def test_squash_refuses_foreign_or_pushed_commits(proj, tmp_path):
    base = run(proj, "rev").stdout.strip()
    workflow_commit(proj, "v1\n", "revise intro")
    (proj / "paper" / "other.tex").write_text("coauthor\n")
    g(proj, "add", "paper/other.tex")
    g(proj, "commit", "-qm", "coauthor change")
    r = run(proj, "squash", "--since", base, "-m", "x")
    assert r.returncode == 3 and "not made by the workflow" in r.stdout
    assert len(g(proj, "log", "--format=%s").splitlines()) == 3
    remote = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(remote))
    g(proj, "remote", "add", "origin", str(remote))
    g(proj, "push", "-q", "origin", "HEAD:refs/heads/main")
    g(proj, "fetch", "-q", "origin")
    base2 = run(proj, "rev").stdout.strip()
    workflow_commit(proj, "v2\n", "a")
    g(proj, "push", "-q", "origin", "HEAD:refs/heads/main")
    g(proj, "fetch", "-q", "origin")
    r = run(proj, "squash", "--since", base2, "-m", "x")
    assert r.returncode == 3 and "remote" in r.stdout


def test_set_aside(proj):
    base = run(proj, "rev").stdout.strip()
    workflow_commit(proj, "v1\n", "draft")
    r = run(proj, "set-aside", "--since", base, "--branch", "work/T1-set-aside")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (proj / "paper" / "main.tex").read_text() == "v0\n"
    assert g(proj, "log", "-1", "--format=%s", "work/T1-set-aside") == "draft"


def test_squash_into_the_humans_branch(proj):
    base = run(proj, "rev").stdout.strip()
    workflow_commit(proj, "v1\n", "first rewrite")  # landed on main
    main = g(proj, "rev-parse", "--abbrev-ref", "HEAD")
    g(proj, "checkout", "-q", "-b", "work/T1")
    workflow_commit(proj, "v2\n", "revise")
    workflow_commit(proj, "v3\n", "revise again")
    r = run(proj, "squash", "--since", base, "--into", main, "-m", "rewrite the model section")
    assert r.returncode == 0, r.stdout + r.stderr
    assert g(proj, "rev-parse", "--abbrev-ref", "HEAD") == main
    assert g(proj, "log", "--format=%s").splitlines() == ["rewrite the model section", "init"]
    assert (proj / "paper" / "main.tex").read_text() == "v3\n"
    assert "work/T1" not in g(proj, "branch")
    assert g(proj, "status", "--short") == ""
