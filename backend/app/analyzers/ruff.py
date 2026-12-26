"""Ruff analyzer (priority 2): Python unused imports and code smells.

Security rules are left to Semgrep/Bandit on purpose, so the same issue isn't reported three times.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.core.config import settings

from .base import EXCLUDE_DIRS, Analyzer, AnalyzerError, CommonFinding, find_binary, run_command, to_relative

CONFIG = Path(__file__).parent / "config" / "ruff.toml"

# rule code -> (severity, category). Anything else Ruff reports is ("low", "code_smell").
_RULES: dict[str, tuple[str, str]] = {
    "F401": ("low", "unused_import"),
    "F811": ("low", "code_smell"),      # redefinition of unused name
    "F841": ("low", "code_smell"),      # unused local variable
    "E722": ("medium", "code_smell"),   # bare except
    "B006": ("medium", "code_smell"),   # mutable default argument
    "B904": ("low", "code_smell"),      # raise without `from` inside except
    "C901": ("low", "code_smell"),      # function too complex
    "PLR0911": ("low", "code_smell"),
    "PLR0912": ("low", "code_smell"),
    "PLR0913": ("low", "code_smell"),
    "PLR0915": ("low", "code_smell"),
}


class RuffAnalyzer(Analyzer):
    name = "ruff"

    def __init__(self, timeout: int | None = None):
        self.timeout = timeout or settings.ANALYZER_TIMEOUT_SECONDS

    def run(self, repo_path: Path) -> list[CommonFinding]:
        cmd = [
            find_binary("ruff"), "check",
            "--config", str(CONFIG),          # our rules; ignores the repo's own ruff config
            "--no-cache", "--exit-zero",
            "--output-format", "json",
            "--extend-exclude", ",".join(EXCLUDE_DIRS),
            ".",
        ]
        proc = run_command(cmd, cwd=repo_path, timeout=self.timeout)
        try:
            data = json.loads(proc.stdout or "[]")
        except json.JSONDecodeError as exc:
            raise AnalyzerError(f"ruff produced invalid JSON: {exc}") from exc
        return normalize_ruff(data, repo_path)


def normalize_ruff(data: list[dict], repo_path: Path) -> list[CommonFinding]:
    findings: list[CommonFinding] = []
    for r in data:
        code = r.get("code")
        if not code:  # syntax errors have no rule code; not a lint finding
            continue
        severity, category = _RULES.get(code, ("low", "code_smell"))
        loc, end = r.get("location") or {}, r.get("end_location") or {}
        findings.append(
            CommonFinding(
                tool="ruff",
                rule_id=code,
                severity=severity,
                file_path=to_relative(r.get("filename", ""), repo_path),
                line_start=loc.get("row"),
                line_end=end.get("row"),
                message=r.get("message", code),
                category=category,
            )
        )
    return findings
