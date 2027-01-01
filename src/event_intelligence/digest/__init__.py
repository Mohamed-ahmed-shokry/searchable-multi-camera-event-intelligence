"""Cross-phase executive intelligence digest and briefing generator."""

from __future__ import annotations

from event_intelligence.digest.collector import (
    build_executive_digest,
    discover_case_dirs,
    summarize_alerts,
    summarize_cases,
    summarize_catalog,
    summarize_retention,
)
from event_intelligence.digest.html_report import generate_digest_html
from event_intelligence.digest.report import (
    DIGEST_RUNS_CSV_COLUMNS,
    generate_digest_markdown,
    write_digest_artifacts,
)
from event_intelligence.digest.types import (
    DigestAlertSummary,
    DigestCaseEntry,
    DigestCasesSummary,
    DigestCatalogSummary,
    DigestRetentionSummary,
    ExecutiveDigest,
)

__all__ = [
    "DIGEST_RUNS_CSV_COLUMNS",
    "DigestAlertSummary",
    "DigestCaseEntry",
    "DigestCasesSummary",
    "DigestCatalogSummary",
    "DigestRetentionSummary",
    "ExecutiveDigest",
    "build_executive_digest",
    "discover_case_dirs",
    "generate_digest_html",
    "generate_digest_markdown",
    "summarize_alerts",
    "summarize_cases",
    "summarize_catalog",
    "summarize_retention",
    "write_digest_artifacts",
]
