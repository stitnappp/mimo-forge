"""Git repository analysis utilities."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileChange:
    path: str
    additions: int
    deletions: int
    status: str  # added, modified, deleted, renamed
    diff: str
    content: str


@dataclass
class PRContext:
    """Context extracted from a git diff or PR."""
    title: str
    description: str
    base_branch: str
    head_branch: str
    files: list[FileChange]
    total_additions: int
    total_deletions: int
    repo_root: Path

    @property
    def languages(self) -> dict[str, int]:
        lang_map: dict[str, int] = {}
        for f in self.files:
            ext = Path(f.path).suffix.lower()
            lang_map[ext] = lang_map.get(ext, 0) + f.additions + f.deletions
        return dict(sorted(lang_map.items(), key=lambda x: -x[1]))

    @property
    def summary(self) -> str:
        return (
            f"PR: {self.title}\n"
            f"Files changed: {len(self.files)} | "
            f"+{self.total_additions} -{self.total_deletions}\n"
            f"Languages: {', '.join(self.languages.keys())}"
        )


def get_diff(base: str = "main", head: str = "HEAD", repo: str = ".") -> str:
    """Get git diff between two refs."""
    result = subprocess.run(
        ["git", "diff", f"{base}...{head}", "--stat", "-p"],
        capture_output=True, text=True, cwd=repo,
    )
    return result.stdout


def get_changed_files(base: str = "main", head: str = "HEAD", repo: str = ".") -> list[str]:
    """Get list of changed files between two refs."""
    result = subprocess.run(
        ["git", "diff", f"{base}...{head}", "--name-only"],
        capture_output=True, text=True, cwd=repo,
    )
    return [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]


def read_file_content(path: str, repo: str = ".") -> str:
    """Read file content safely."""
    full = Path(repo) / path
    if not full.exists():
        return ""
    try:
        return full.read_text(errors="replace")[:100_000]
    except Exception:
        return ""
