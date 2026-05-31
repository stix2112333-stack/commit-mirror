from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from . import __version__
from .analyze import CommitStats, analyze_repo

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

JABS_FIX = [
    "your codebase is held together by hope and the word `fix`",
    "if you remove all 'fix' commits, the repo halves",
    "every fix is a footprint of yesterday's confidence",
]
JABS_SHORT = [
    "average subject {n:.1f} words. The compiler is more verbose than you",
    "average subject {n:.1f} words. Future-you is going to hate present-you",
    "you committed {short} times in 3 words or fewer. archaeologists weep",
]
JABS_NIGHT = [
    "{n} commits between 22:00 and 05:00. sleep is a feature, not a bug",
    "{n} late-night commits. the morning code review will be a humbling read",
]
JABS_WEEKEND = [
    "{n} weekend commits. the work-life balance is balancing on one toe",
    "{n} weekend commits. boundaries are a setting you can toggle",
]
PRAISES_CONVENTIONAL = [
    "{pct:.0f}% of commits use conventional prefixes. someone here reads the docs",
]


def _bar(value: int, scale: int, width: int = 20) -> str:
    if scale == 0:
        return ""
    return "█" * max(0, int(round(value / scale * width)))


def _ansi(s: str, code: str) -> str:
    return f"\033[{code}m{s}\033[0m"


def _render(stats: CommitStats) -> str:
    if stats.total == 0:
        return "no commits found in this repo. start with a good one."

    out = []
    out.append(_ansi("commit-mirror", "1;36"))
    out.append("")
    out.append(f"  total commits      {stats.total}")
    out.append(f"  unique authors     {len(stats.authors)}")
    span = (stats.last - stats.first).days if stats.first and stats.last else 0
    out.append(f"  time span          {span} days")
    out.append(
        f"  avg subject words  {stats.avg_subject_words:.1f}"
    )
    out.append(f"  short subjects     {stats.short_subjects} (≤3 words)")
    out.append("")

    if stats.prefixes:
        out.append(_ansi("conventional prefixes", "1"))
        total_prefixed = sum(stats.prefixes.values())
        out.append(
            f"  {total_prefixed}/{stats.total} commits use prefixes "
            f"({100 * total_prefixed / stats.total:.0f}%)"
        )
        max_p = max(stats.prefixes.values())
        for prefix, n in stats.prefixes.most_common(6):
            out.append(f"    {prefix:<10} {_bar(n, max_p)} {n}")
        out.append("")

    out.append(_ansi("when you commit", "1"))
    max_w = max(stats.by_weekday.values()) if stats.by_weekday else 0
    for i, name in enumerate(WEEKDAYS):
        n = stats.by_weekday.get(i, 0)
        out.append(f"    {name}  {_bar(n, max_w)} {n}")
    out.append("")

    out.append(_ansi("hours of day (UTC)", "1"))
    max_h = max(stats.by_hour.values()) if stats.by_hour else 0
    for h in range(24):
        n = stats.by_hour.get(h, 0)
        out.append(f"    {h:02d}h {_bar(n, max_h)} {n}")
    out.append("")

    out.append(_ansi("the mirror speaks", "1;33"))
    notes = []
    if stats.fix_ratio > 0.25:
        notes.append(
            f"  • {stats.fix_ratio * 100:.0f}% of commits are fixes — "
            + random.choice(JABS_FIX)
        )
    if stats.avg_subject_words < 5:
        notes.append(
            "  • " + random.choice(JABS_SHORT).format(
                n=stats.avg_subject_words, short=stats.short_subjects
            )
        )
    if stats.night_owl_count > stats.total * 0.15:
        notes.append(
            "  • " + random.choice(JABS_NIGHT).format(n=stats.night_owl_count)
        )
    if stats.weekend_warrior_count > stats.total * 0.2:
        notes.append(
            "  • " + random.choice(JABS_WEEKEND).format(n=stats.weekend_warrior_count)
        )
    total_prefixed = sum(stats.prefixes.values())
    if stats.total and total_prefixed / stats.total > 0.6:
        notes.append(
            "  • " + random.choice(PRAISES_CONVENTIONAL).format(
                pct=100 * total_prefixed / stats.total
            )
        )
    if not notes:
        notes.append("  • a clean record. boring, but clean.")
    out.extend(notes)
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="commit-mirror",
        description="An honest mirror of your git habits.",
    )
    p.add_argument("path", nargs="?", default=".", help="Path to git repo (default: .)")
    p.add_argument("-n", "--limit", type=int, default=None,
                   help="Only analyze last N commits")
    p.add_argument("--seed", type=int, default=None,
                   help="Random seed for deterministic jabs")
    p.add_argument("--version", action="version", version=f"commit-mirror {__version__}")
    args = p.parse_args(argv)

    if args.seed is not None:
        random.seed(args.seed)

    try:
        stats = analyze_repo(args.path, limit=args.limit)
    except FileNotFoundError:
        print(f"commit-mirror: path not found: {args.path}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"commit-mirror: {e}", file=sys.stderr)
        return 1

    print(_render(stats))
    return 0


if __name__ == "__main__":
    sys.exit(main())
