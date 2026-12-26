"""Shared types for static analyzers.

Every analyzer (Semgrep, Ruff, Bandit) turns its tool-specific output into the same
`CommonFinding`, so the rest of the system (database, API, AI agent) never needs
to know which tool produced a result.

    Semgrep result ─┐
    Ruff result    ─┼─> Normalizer ─> CommonFinding ─> findings table
    Bandit result  ─┘
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

# --- vocabulary ---------------------------------------------------------------
SEVERITIES = ("critical", "high", "medium", "low", "info")
SEVERITY_RANK = {name: i for i, name in enumerate(reversed(SEVERITIES))}  # info=0 ... critical=4

CATEGORIES = (
    "sql_injection",
    "hardcoded_secret",
    "dangerous_function",
    "weak_crypto",
    "insecure_config",
    "security",        # security issue that doesn't fit a category above
    "unused_import",
    "code_smell",
)
SECURITY_CATEGORIES = frozenset(
    {"sql_injection", "hardcoded_secret", "dangerous_function", "weak_crypto", "insecure_config", "security"}
)

# Directories that never contain code we want to judge.
EXCLUDE_DIRS = (
    ".git", "node_modules", "venv", ".venv", "env", "__pycache__", "site-packages",
    "dist", "build", "vendor", ".tox", ".mypy_cache", ".next", "coverage",
)


class AnalyzerError(Exception):
    """An analyzer could not run (missing binary, crash, timeout, unreadable output)."""


@dataclass
class CommonFinding:
    tool: str
    rule_id: str
    severity: str            # one of SEVERITIES
    file_path: str           # POSIX path relative to the repository root
    line_start: int | None
    line_end: int | None
    message: str
    category: str            # one of CATEGORIES
    code_snippet: str | None = None

    def __post_init__(self) -> None:
        if self.severity not in SEVERITY_RANK:
            raise ValueError(f"unknown severity {self.severity!r}")
        # Fit database column limits.
        self.rule_id = self.rule_id[:150]
        self.file_path = self.file_path[:500]


class Analyzer(ABC):
    name: str = "base"

    @abstractmethod
    def run(self, repo_path: Path) -> list[CommonFinding]:
        """Analyze the checkout at `repo_path`; return normalized findings."""


# --- helpers ------------------------------------------------------------------
def find_binary(name: str) -> str:
    """Locate a CLI tool. Also checks next to the running Python, so a Celery worker
    started as `venv/bin/python -m celery ...` finds tools without an activated venv."""
    candidate = Path(sys.executable).parent / name
    if candidate.exists():
        return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    raise AnalyzerError(f"'{name}' is not installed (pip install {name})")


def run_command(cmd: list[str], cwd: Path, timeout: int, ok_codes: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False,
            env=_clean_env(),
        )
    except subprocess.TimeoutExpired as exc:
        raise AnalyzerError(f"{cmd[0]} timed out after {timeout}s") from exc
    if proc.returncode not in ok_codes:
        tail = (proc.stderr or proc.stdout or "").strip()[-500:]
        raise AnalyzerError(f"{Path(cmd[0]).name} exited with {proc.returncode}: {tail}")
    return proc


def _clean_env() -> dict[str, str]:
    """Don't hand our secrets (DB password, API keys, GitHub token) to analyzer processes."""
    import os

    keep = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE",
            "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy")
    return {k: v for k, v in os.environ.items() if k in keep}


def to_relative(path: str, repo_path: Path) -> str:
    """Make a tool-reported path repo-relative and POSIX-style."""
    p = Path(path)
    try:
        if p.is_absolute():
            p = p.resolve().relative_to(repo_path.resolve())
    except ValueError:
        pass
    return p.as_posix().removeprefix("./")
