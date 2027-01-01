# Project Map — Searchable Multi-Camera Event Intelligence

A concise navigation guide for contributors and agents. For the original phase plan see
[`project_phases.md`](project_phases.md); for the full chronological phase log see
[`ROADMAP.md`](ROADMAP.md).

## 1. What This Project Does

Turns single- and multi-camera video footage into structured, searchable CV intelligence:

```text
video -> vision -> behavior -> events -> search -> insight
```

The current repository covers Track A (`cv_projects/01..10`, research experiments) and
Track B (`src/event_intelligence/`, integrated offline Python package + unified CLI).
Productization (dashboard/API/auth/deployment) is intentionally deferred to Phase 12.

## 2. Key Directories

| Path | Responsibility |
| --- | --- |
| `src/event_intelligence/` | Integrated CV package and `event-intelligence` CLI |
| `cv_projects/01..10_*/` | Reproducible phase experiments, notebooks, scripts, and notes |
| `configs/` | Shared declarative YAML configs (pipelines, scenes, policies, topologies, batch manifests) |
| `tests/` | Unit and integration test suite (`pytest`, default locked environment) |
| `docs/` | `PROJECT.md` (this map), `project_phases.md` (phase plan), `ROADMAP.md` (phase execution log) |
| `data/` | Local datasets such as MOT17 / fallback clips (gitignored) |
| `outputs/` | Generated run, batch, catalog, alert, case, retention, digest, and doctor artifacts (gitignored) |

## 3. Package Map (`src/event_intelligence/`)

| Subpackage / Module | Purpose |
| --- | --- |
| `video/` | `VideoSource`, frame metadata inspection, dataset validation |
| `detection/` | YOLO11 person detection and CSV I/O (requires optional `detection-cpu` or `detection-cuda` extra) |
| `tracking/` | ByteTrack / BoT-SORT tracking and CLEAR-MOT evaluation |
| `trajectories/` | Ground-plane anchor extraction and smoothing |
| `spatial/` | Polygon zone and directed tripwire line reasoning (`shapely`) |
| `events/` | Stateful zone dwell-time state machine with entry/grace hysteresis |
| `evidence/` | Best-frame event snapshots, padded crops, and evidence video clips |
| `analytics/` | Spatial density heatmaps, zone/line summaries, and temporal histograms |
| `evaluation/` | Quantitative MOT17 and qualitative surveillance evaluation |
| `insights/` | Automated behavioral anomaly detection and reporting |
| `storage/` | SQLite `intelligence.db` ingestion, spatial polygon search, and incident bundles |
| `compare/` | Multi-run KPI/config/spatial diffs, baseline trends, and regression gates |
| `multicam/` | Cross-camera spatial-temporal correlation, journey stitching, topology validation, clock calibration |
| `batch/` | Declarative YAML multi-run batch orchestration |
| `catalog/` | Multi-run catalog indexing, federated search, and evidence integrity audit |
| `alerts/` | Declarative YAML alert policy evaluation, cooldown coalescing, and triage reports |
| `cases/` | Forensic alert case packaging, OpenCV privacy redaction, and SHA-256 verification |
| `retention/` | Declarative YAML retention governance, legal-hold exemptions, and safe pruning |
| `digest/` | Cross-phase executive briefings aggregating catalog, alerts, cases, and retention |
| `doctor/` | Runtime, dependency, optional extra, YAML config, and artifact root readiness diagnostics |
| `replay/` | Offline deterministic video replay, subject highlighting, and frame-by-frame visual redaction |
| `pipeline.py` | End-to-end single- and multi-camera pipeline runner |
| `search.py` | SQLite query and forensics CLI |
| `__main__.py` | Unified CLI dispatcher (`event-intelligence <subcommand>`) |

## 4. Traced Workflow

```text
event-intelligence pipeline --video <source> --config configs/pipeline.yaml
  -> video.VideoSource reads frames & metadata
  -> detection/tracking (or precomputed CSVs) produces track detections
  -> trajectories extracts smoothed ground-plane paths
  -> spatial evaluates polygon zones & tripwire lines
  -> events runs stateful dwell-time lifecycle with hysteresis
  -> evidence + analytics produce snapshots, clips, heatmaps, and summaries
  -> insights flags behavioral anomalies
  -> storage ingests all outputs into <run_dir>/intelligence.db
  -> catalog / alerts / cases / retention / digest operate offline over outputs/
```

## 5. Entry Points & Common Commands

```bash
# Sync locked default environment (no GPU/torch required)
uv sync --locked

# Verify runtime, dependencies, YAML configs, and artifact roots
uv run --locked event-intelligence doctor --configs-dir configs --roots outputs/runs outputs/batches outputs/cases

# Lint, format check, CLI smoke checks, and full test suite (matches .github/workflows/ci.yml)
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

Run `uv run --locked event-intelligence <subcommand> --help` for any subcommand:
`pipeline`, `search`, `multicam`, `compare`, `evaluate`, `batch`, `catalog`, `alerts`, `cases`, `retention`, `digest`, `doctor`, `replay`.

## 6. Key Invariants & Failure Modes

- **Locked dependencies:** `uv.lock` is authoritative. Never pass `--all-extras` because `detection-cpu` and `detection-cuda` conflict intentionally.
- **Default CI environment:** CI runs without PyTorch/Ultralytics. Modules outside `detection/` and `tracking/` must stay runnable in the default locked environment.
- **Safe reporting defaults:** `digest` always runs retention in dry-run mode; `retention` requires explicit `--apply` to delete artifacts.
- **SQLite portability:** Use `contextlib.closing(...)` for connections and `Path.as_posix()` when embedding cross-platform paths in structured reports.
- **Generated artifacts:** Keep `data/` and `outputs/` untracked; never commit generated run outputs or model weights.

## 7. Authoritative Files

- Packaging & extras: [`pyproject.toml`](../pyproject.toml)
- CI contract: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)
- Repository rules: [`AGENTS.md`](../AGENTS.md)
- Phase roadmap & DoD: [`docs/project_phases.md`](project_phases.md)
- Chronological phase history: [`docs/ROADMAP.md`](ROADMAP.md)
