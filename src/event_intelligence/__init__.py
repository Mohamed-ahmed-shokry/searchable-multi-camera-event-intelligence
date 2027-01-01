"""Searchable Multi-Camera Event Intelligence core CV package (Phase 11).

Consolidates proven capabilities from cv_projects/01..10 into one coherent,
runnable package:
- video: VideoSource, frame inspection, and dataset validation
- detection: YOLO11 person detection and CSV I/O
- tracking: ByteTrack / BoT-SORT tracking and CLEAR-MOT evaluation
- trajectories: ground-plane trajectory extraction and smoothing
- spatial: polygon zone and directed tripwire line reasoning
- events: stateful zone dwell-time state machine with hysteresis
- evidence: best-frame event snapshots and padded person crops
- analytics: spatial density heatmaps, zone/line count summaries, and temporal histograms
- evaluation: quantitative MOT17 and qualitative surveillance evaluation
- insights: automated behavioral anomaly detection and executive intelligence reports
- storage: SQLite intelligence.db ingestion, polygon search, and incident case bundling
- compare: multi-run comparison, spatial density diffing, and cross-run baseline analytics
- multicam: multi-camera spatial-temporal correlation, journey stitching, and co-activity surges
- batch: manifest-driven multi-run batch orchestration with regression gates and trends
- catalog: multi-run catalog indexing, federated search, and evidence integrity audit
- alerts: declarative YAML alert policy evaluation, cooldown coalescing, and triage reports
- cases: forensic alert case packaging, OpenCV visual privacy redaction, and SHA-256 verification
- retention: declarative YAML retention governance, legal-hold exemptions, and safe artifact pruning
- digest: cross-phase executive intelligence briefings across catalog, alerts, cases, and retention
- doctor: environment, dependency, YAML config, and artifact root readiness diagnostics
- replay: offline deterministic video replay, track highlighting, and frame-by-frame visual redaction
- pipeline: single-command end-to-end CV pipeline runner
- search: structured SQLite query and forensics CLI
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
