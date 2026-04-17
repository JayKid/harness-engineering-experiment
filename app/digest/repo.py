"""Repo-root discovery for project-dieci."""
from __future__ import annotations

from pathlib import Path


class RepoNotFoundError(FileNotFoundError):
    """Raised when no suitable repo root could be located."""


def find_repo_root(start: Path | None = None) -> Path:
    """Walk upward from `start` (default: cwd) looking for a directory that
    contains both `resources/` and `initiatives/`. Return the first match.

    Raises RepoNotFoundError if nothing matches before reaching the filesystem
    root.
    """
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "resources").is_dir() and (candidate / "initiatives").is_dir():
            return candidate
    raise RepoNotFoundError(
        "Could not find project-dieci repo root. Expected a directory "
        "containing both 'resources/' and 'initiatives/'. Use --repo to override."
    )
