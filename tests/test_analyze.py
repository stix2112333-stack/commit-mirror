from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from commit_mirror.analyze import Commit, analyze_repo


def _git(cwd: Path, *args: str, env: dict | None = None) -> None:
    base_env = {
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    base_env.update(env or {})
    subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, env={**base_env, **{"PATH": "/usr/bin:/bin:/usr/local/bin"}}
    )


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "a.txt").write_text("x")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "feat: add a")
    (repo / "a.txt").write_text("y")
    _git(repo, "commit", "-q", "-am", "fix: typo")
    (repo / "b.txt").write_text("z")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "wip")
    return repo


def test_total_count(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    stats = analyze_repo(repo)
    assert stats.total == 3


def test_prefix_detection(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    stats = analyze_repo(repo)
    assert stats.prefixes["feat"] == 1
    assert stats.prefixes["fix"] == 1
    # "wip" has no colon, no prefix
    assert "wip" not in stats.prefixes


def test_fix_ratio(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    stats = analyze_repo(repo)
    # 1 of 3 commits starts with "fix"
    assert pytest.approx(stats.fix_ratio, rel=0.01) == 1 / 3


def test_avg_subject_words(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    stats = analyze_repo(repo)
    # subjects: "feat: add a" (3), "fix: typo" (2), "wip" (1) => avg 2
    assert pytest.approx(stats.avg_subject_words, rel=0.01) == 2.0


def test_commit_prefix_parsing() -> None:
    c = Commit(
        sha="abc",
        when=datetime.now(timezone.utc),
        author="x",
        subject="feat(api): add endpoint",
    )
    assert c.prefix == "feat"

    c2 = Commit(sha="abc", when=datetime.now(timezone.utc), author="x", subject="random text")
    assert c2.prefix is None


def test_empty_repo(tmp_path: Path) -> None:
    repo = tmp_path / "empty"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    stats = analyze_repo(repo)
    assert stats.total == 0
