"""Multi-run intelligence catalog, federated search, and evidence integrity audit."""

from __future__ import annotations

from event_intelligence.catalog.audit import audit_catalog, audit_run
from event_intelligence.catalog.discovery import (
    build_catalog_index,
    discover_run_dirs,
    inspect_run_entry,
)
from event_intelligence.catalog.report import (
    generate_catalog_audit_markdown,
    generate_catalog_index_markdown,
    generate_federated_search_markdown,
    write_catalog_audit_artifacts,
    write_catalog_index_artifacts,
)
from event_intelligence.catalog.search import (
    resolve_evidence_path,
    search_catalog_events,
    search_catalog_insights,
    search_catalog_journeys,
)
from event_intelligence.catalog.types import (
    CatalogAuditReport,
    CatalogIndex,
    CatalogRunEntry,
    FederatedEventHit,
    FederatedInsightHit,
    FederatedJourneyHit,
    FederatedSearchReport,
    RunAuditFinding,
    RunAuditResult,
)

__all__ = [
    "CatalogAuditReport",
    "CatalogIndex",
    "CatalogRunEntry",
    "FederatedEventHit",
    "FederatedInsightHit",
    "FederatedJourneyHit",
    "FederatedSearchReport",
    "RunAuditFinding",
    "RunAuditResult",
    "audit_catalog",
    "audit_run",
    "build_catalog_index",
    "discover_run_dirs",
    "generate_catalog_audit_markdown",
    "generate_catalog_index_markdown",
    "generate_federated_search_markdown",
    "inspect_run_entry",
    "resolve_evidence_path",
    "search_catalog_events",
    "search_catalog_insights",
    "search_catalog_journeys",
    "write_catalog_audit_artifacts",
    "write_catalog_index_artifacts",
]
