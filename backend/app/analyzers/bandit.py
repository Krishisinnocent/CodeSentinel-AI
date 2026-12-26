"""Bandit analyzer (priority 3): Python security checks."""
from __future__ import annotations

import json
from pathlib import Path

from app.core.config import settings

from .base import EXCLUDE_DIRS, Analyzer, AnalyzerError, CommonFinding, find_binary, run_command, to_relative

# Skipped as too noisy to be useful: assert used (B101), `random` for non-crypto use (B311),
# and the B401-B415 "you imported X" warnings (the actual dangerous *calls* are reported instead).
SKIPPED_TESTS = ("B101", "B311", *(f"B{n}" for n in range(401, 416)))

_SEVERITY = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}


_HARDCODED_SECRET = {105, 106, 107}
_SQL_INJECTION = {608}
_WEAK_CRYPTO = {303, 304, 305, 324, 502, 503, 504, 505}
_INSECURE_CONFIG = {103, 104, 108, 201, 310, 323, 501, 507}
_DANGEROUS_FUNCTION = {102, 301, 302, 306, 307, 506, 601, 602, 603, 604, 605, 606, 607, 609}


def _category(test_id: str) -> str:
    n = int(test_id[1:]) if test_id[1:].isdigit() else 0
    if n in _HARDCODED_SECRET:
        return "hardcoded_secret"
    if n in _SQL_INJECTION:
        return "sql_injection"
    if n in _WEAK_CRYPTO:
        return "weak_crypto"
    if n in _INSECURE_CONFIG:
        return "insecure_config"
    if n in _DANGEROUS_FUNCTION:
        return "dangerous_function"
    return "security"


class BanditAnalyzer(Analyzer):
    name = "bandit"

    def __init__(self, timeout: int | None = None):
        self.timeout = timeout or settings.ANALYZER_TIMEOUT_SECONDS

    def run(self, repo_path: Path) -> list[CommonFinding]:
        cmd = [
            find_binary("bandit"), "-r", ".",
            "-f", "json", "-q", "--exit-zero",
            "-s", ",".join(SKIPPED_TESTS),
            "-x", ",".join(f"./{d}" for d in EXCLUDE_DIRS),
        ]
        proc = run_command(cmd, cwd=repo_path, timeout=self.timeout)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise AnalyzerError(f"bandit produced invalid JSON: {exc}") from exc
        return normalize_bandit(data, repo_path)


def normalize_bandit(data: dict, repo_path: Path) -> list[CommonFinding]:
    findings: list[CommonFinding] = []
    for r in data.get("results", []):
        test_id = r.get("test_id", "B000")
        lines = r.get("line_range") or []
        findings.append(
            CommonFinding(
                tool="bandit",
                rule_id=f"{test_id}:{r.get('test_name', '')}".rstrip(":"),
                severity=_SEVERITY.get(str(r.get("issue_severity", "")).upper(), "medium"),
                file_path=to_relative(r.get("filename", ""), repo_path),
                line_start=r.get("line_number"),
                line_end=max(lines) if lines else r.get("line_number"),
                message=r.get("issue_text", test_id),
                category=_category(test_id),
            )
        )
    return findings
