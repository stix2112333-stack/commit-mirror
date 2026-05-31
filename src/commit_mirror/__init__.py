"""commit-mirror — an honest mirror of your git habits."""

__version__ = "0.1.0"

from .analyze import analyze_repo, CommitStats

__all__ = ["analyze_repo", "CommitStats"]
