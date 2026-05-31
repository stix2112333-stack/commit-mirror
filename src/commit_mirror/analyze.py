from __future__ import annotations

import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

# Sep token unlikely to appear in commit messages
SEP = "\x1f"
LOG_FORMAT = SEP.join(["%H", "%ai", "%an", "%s"])

PREFIX_RE = re.compile(r"^([a-z]+)(\([^)]*\))?!?:\s")


@dataclass
class Commit:
    sha: str
    when: datetime
    author: str
    subject: str

    @property
    def prefix(self) -> str | None:
        m = PREFIX_RE.match(self.subject)
        return m.group(1).lower() if m else None

    @property
    def word_count(self) -> int:
        return len(self.subject.split())

    @property
    def hour(self) -> int:
        return self.when.hour

    @property
    def weekday(self) -> int:
        return self.when.weekday()  # 0 = Monday


@dataclass
class CommitStats:
    total: int
    authors: Counter[str] = field(default_factory=Counter)
    prefixes: Counter[str] = field(default_factory=Counter)
    by_hour: Counter[int] = field(default_factory=Counter)
    by_weekday: Counter[int] = field(default_factory=Counter)
    avg_subject_words: float = 0.0
    short_subjects: int = 0  # ≤ 3 words
    fix_ratio: float = 0.0
    first: datetime | None = None
    last: datetime | None = None

    @property
    def night_owl_count(self) -> int:
        # 22:00 - 04:59
        return sum(self.by_hour[h] for h in [22, 23, 0, 1, 2, 3, 4])

    @property
    def weekend_warrior_count(self) -> int:
        return self.by_weekday[5] + self.by_weekday[6]

    @property
    def busiest_weekday(self) -> int | None:
        if not self.by_weekday:
            return None
        return self.by_weekday.most_common(1)[0][0]

    @property
    def busiest_hour(self) -> int | None:
        if not self.by_hour:
            return None
        return self.by_hour.most_common(1)[0][0]


def _run_git(args: list[str], cwd: Path) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout


def _parse_commits(raw: str) -> Iterable[Commit]:
    for line in raw.splitlines():
        if not line:
            continue
        parts = line.split(SEP, 3)
        if len(parts) != 4:
            continue
        sha, when_s, author, subject = parts
        when = datetime.strptime(when_s, "%Y-%m-%d %H:%M:%S %z").astimezone(timezone.utc)
        yield Commit(sha=sha, when=when, author=author, subject=subject)


def analyze_repo(path: str | Path = ".", limit: int | None = None) -> CommitStats:
    repo = Path(path).resolve()
    args = ["log", f"--pretty=format:{LOG_FORMAT}"]
    if limit:
        args.append(f"-n{limit}")
    try:
        raw = _run_git(args, repo)
    except subprocess.CalledProcessError:
        # Empty repo or no HEAD yet — treat as zero commits.
        return CommitStats(total=0)
    commits = list(_parse_commits(raw))

    stats = CommitStats(total=len(commits))
    if not commits:
        return stats

    word_total = 0
    fix_count = 0
    for c in commits:
        stats.authors[c.author] += 1
        if c.prefix:
            stats.prefixes[c.prefix] += 1
        stats.by_hour[c.hour] += 1
        stats.by_weekday[c.weekday] += 1
        word_total += c.word_count
        if c.word_count <= 3:
            stats.short_subjects += 1
        if c.prefix == "fix" or c.subject.lower().startswith("fix "):
            fix_count += 1

    stats.avg_subject_words = word_total / len(commits)
    stats.fix_ratio = fix_count / len(commits)
    stats.first = min(c.when for c in commits)
    stats.last = max(c.when for c in commits)
    return stats
