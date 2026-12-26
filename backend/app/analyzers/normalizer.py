"""Post-processing shared by all analyzers: de-duplication, snippets, scoring."""
from __future__ import annotations

import re
from pathlib import Path

from .base import SECURITY_CATEGORIES, SEVERITY_RANK, CommonFinding

_TOOL_PRIORITY = {"semgrep": 0, "ruff": 1, "bandit": 2}  # lower = preferred when severities tie


def deduplicate(findings: list[CommonFinding]) -> list[CommonFinding]:
    """Semgrep and Bandit often flag the same line for the same reason (e.g. eval()).
    For each (file, line, category) keep only the findings of one tool: the one reporting the
    highest severity (ties go to Semgrep > Ruff > Bandit). Different rules from that same tool
    on the same line are all kept."""
    groups: dict[tuple, list[CommonFinding]] = {}
    out: list[CommonFinding] = []
    for f in findings:
        if f.category not in SECURITY_CATEGORIES or f.line_start is None:
            out.append(f)
        else:
            groups.setdefault((f.file_path, f.line_start, f.category), []).append(f)
    for group in groups.values():
        winner = max(group, key=lambda f: (SEVERITY_RANK[f.severity], -_TOOL_PRIORITY.get(f.tool, 9))).tool
        out.extend(f for f in group if f.tool == winner)
    out.sort(key=lambda f: (-SEVERITY_RANK[f.severity], f.file_path, f.line_start or 0, f.tool, f.rule_id))
    return out


# --- code snippets --------------------------------------------------------------
# Credential-looking quoted strings (no whitespace, 8+ chars) - masked on a hardcoded_secret finding's own lines.
_QUOTED_VALUE = re.compile(r"""(["'])([^"'\s]{8,})\1""")
# `password = "..."`, `"api_key": "..."` etc. - masked in every snippet, including context lines.
_SECRET_ASSIGN = re.compile(
    r"""(?i)((?:password|passwd|pwd|secret|api_?key|token|private_?key)\w*["']?\s*[:=]\s*)(["'])[^"']{6,}\2"""
)
# Well-known credential formats.
_TOKEN = re.compile(
    r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}|xox[baprs]-[A-Za-z0-9-]{10,}"
)


def attach_snippets(findings: list[CommonFinding], repo_path: Path, context: int = 3, max_lines: int = 30) -> None:
    """Fill `code_snippet` with the lines around each finding (a few lines, never whole files).
    Secrets are masked so we never copy a live credential into the database or an LLM prompt."""
    root = repo_path.resolve()
    cache: dict[str, list[str] | None] = {}
    for f in findings:
        if f.line_start is None:
            continue
        if f.file_path not in cache:
            cache[f.file_path] = _read_lines(root, f.file_path)
        lines = cache[f.file_path]
        if not lines:
            continue
        end = f.line_end or f.line_start
        lo = max(1, f.line_start - context)
        hi = min(len(lines), min(end, f.line_start + max_lines) + context)
        own_lines = range(f.line_start - lo, end - lo + 1) if f.category == "hardcoded_secret" else ()
        f.code_snippet = mask_secrets(lines[lo - 1:hi], own_lines)


def _read_lines(root: Path, rel: str) -> list[str] | None:
    try:
        path = (root / rel).resolve()
        if not path.is_relative_to(root):  # a symlink pointing outside the checkout
            return None
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None


def mask_secrets(lines: list[str], own_lines=()) -> str:
    """Never copy a live credential into the database or into an LLM prompt."""
    out = []
    for i, line in enumerate(lines):
        if i in own_lines:
            line = _QUOTED_VALUE.sub(lambda m: f"{m.group(1)}***REDACTED***{m.group(1)}", line)
        line = _SECRET_ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}***REDACTED***{m.group(2)}", line)
        line = _TOKEN.sub("***REDACTED***", line)
        out.append(line)
    return "\n".join(out)


# --- scoring ----------------------------------------------------------------------
_PENALTY = {"critical": 20, "high": 8, "medium": 3, "low": 1, "info": 0}


def compute_score(findings: list[CommonFinding] | list) -> int:
    """0-100 health score. Severity-weighted penalty, halving the score for every 50 penalty points,
    so one critical issue hurts a lot but a big repo with many low findings doesn't just bottom out at 0."""
    penalty = sum(_PENALTY.get(f.severity, 0) for f in findings)
    return round(100 * 0.5 ** (penalty / 50))
