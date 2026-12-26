"""Run all analyzers, isolate their failures, normalize and merge the results."""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .base import Analyzer, CommonFinding
from .bandit import BanditAnalyzer
from .normalizer import attach_snippets, deduplicate
from .ruff import RuffAnalyzer
from .semgrep import SemgrepAnalyzer

from .extended import ESLintAnalyzer, StructureAnalyzer, DependencyAnalyzer, DuplicateAnalyzer

log = logging.getLogger("codesentinel.analyzers")


@dataclass
class AnalyzerRunResult:
    findings: list[CommonFinding] = field(default_factory=list)
    tool_status: dict[str, str] = field(default_factory=dict)  # tool -> "ok (12 findings)" | "error: ..."

    metadata: dict = field(default_factory=dict)

    @property
    def all_failed(self) -> bool:
        return bool(self.tool_status) and all(v.startswith("error") for v in self.tool_status.values())


def default_analyzers() -> list[Analyzer]:
    return [SemgrepAnalyzer(), RuffAnalyzer(), BanditAnalyzer(), ESLintAnalyzer(), StructureAnalyzer(), DependencyAnalyzer(), DuplicateAnalyzer()]


def run_analyzers(repo_path: Path, analyzers: list[Analyzer] | None = None) -> AnalyzerRunResult:
    """One analyzer crashing must not lose the others' results; they run in parallel
    (each is a subprocess, so threads are enough)."""
    analyzers = analyzers or default_analyzers()
    result = AnalyzerRunResult()

    def _run(a: Analyzer):
        try:
            return a.name, a.run(repo_path), None
        except Exception as exc:  # noqa: BLE001 - report any failure, keep going
            log.warning("analyzer %s failed: %s", a.name, exc)
            return a.name, [], str(exc)

    with ThreadPoolExecutor(max_workers=len(analyzers)) as pool:
        outputs = list(pool.map(_run, analyzers))

    merged: list[CommonFinding] = []
    for name, found, error in outputs:  # same order as `analyzers`
        if error:
            result.tool_status[name] = f"error: {error[:300]}"
        else:
            result.tool_status[name] = f"ok ({len(found)} findings)"
            merged.extend(found)

    result.metadata = {a.name: a.metadata for a in analyzers if hasattr(a, "metadata")}
    result.findings = deduplicate(merged)
    attach_snippets(result.findings, repo_path)
    return result
