"""Semgrep analyzer (priority 1): multi-language security rules."""
from __future__ import annotations

import json
import re
from pathlib import Path

from app.core.config import settings

from .base import (
    EXCLUDE_DIRS, Analyzer, AnalyzerError, CommonFinding, find_binary, run_command, to_relative,
)

BUNDLED_RULES = Path(__file__).parent / "rules" / "semgrep_rules.yml"

_SEVERITY = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}

# For registry rules (p/security-audit ...) that don't carry our `category` metadata.
_CATEGORY_HINTS = (
    ("sql_injection", re.compile(r"sql", re.I)),
    ("hardcoded_secret", re.compile(r"secret|hardcoded|password|api[-_]?key|token|private[-_]key|credential", re.I)),
    ("weak_crypto", re.compile(r"md5|sha1|\bdes\b|ecb|weak|insecure-hash|crypto|cipher", re.I)),
    ("dangerous_function", re.compile(r"exec|eval|pickle|deserial|subprocess|shell|command|yaml\.load|unsafe", re.I)),
)


class SemgrepAnalyzer(Analyzer):
    name = "semgrep"

    def __init__(self, config: str | None = None, timeout: int | None = None):
        self.config = config or settings.SEMGREP_CONFIG or str(BUNDLED_RULES)
        self.timeout = timeout or settings.ANALYZER_TIMEOUT_SECONDS

    def run(self, repo_path: Path) -> list[CommonFinding]:
        cmd = [
            find_binary("semgrep"), "scan",
            "--config", self.config,
            "--json", "--quiet",
            "--metrics=off", "--disable-version-check",
            "--timeout", "30", "--max-target-bytes", "1000000",
        ]
        for d in EXCLUDE_DIRS:
            cmd += ["--exclude", d]
        cmd.append(".")
        # exit 0 = ok (findings do not change the exit code without --error)
        proc = run_command(cmd, cwd=repo_path, timeout=self.timeout)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise AnalyzerError(f"semgrep produced invalid JSON: {exc}") from exc
        return normalize_semgrep(data, repo_path)


def normalize_semgrep(data: dict, repo_path: Path) -> list[CommonFinding]:
    findings: list[CommonFinding] = []
    for r in data.get("results", []):
        extra = r.get("extra", {}) or {}
        meta = extra.get("metadata", {}) or {}
        rule_id = _short_rule_id(r.get("check_id", "semgrep.unknown"))

        severity = meta.get("cs_severity") or _SEVERITY.get(str(extra.get("severity", "")).upper(), "medium")
        category = meta.get("category") or _guess_category(rule_id, meta)

        findings.append(
            CommonFinding(
                tool="semgrep",
                rule_id=rule_id,
                severity=severity,
                file_path=to_relative(r.get("path", ""), repo_path),
                line_start=(r.get("start") or {}).get("line"),
                line_end=(r.get("end") or {}).get("line"),
                message=(extra.get("message") or rule_id).strip(),
                category=category,
            )
        )
    return findings


def _short_rule_id(check_id: str) -> str:
    # Rules loaded from a file get the file's directory path glued on in front
    # ("home.user.app.analyzers.rules.python-eval"). Keep only our own id.
    if ".rules." in check_id:
        return check_id.rsplit(".rules.", 1)[1]
    return check_id


def _guess_category(rule_id: str, meta: dict) -> str:
    text = rule_id
    if meta.get("cwe"):
        text += " " + " ".join(meta["cwe"] if isinstance(meta["cwe"], list) else [str(meta["cwe"])])
    for category, rx in _CATEGORY_HINTS:
        if rx.search(text):
            return category
    return "security" if str(meta.get("category", "")).lower() == "security" else "code_smell"
