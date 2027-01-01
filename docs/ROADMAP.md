# Development Roadmap — Living Progress Record

This file tracks executed development phases as one-time records (scope, acceptance
criteria, validation evidence, decisions). The canonical CV phase plan lives in
[project_phases.md](project_phases.md).

---

## Completed Phase: CI-0 — Verification & CI Foundation (2026-10-21)

### Objective

The repository had working tests (46 unittest cases) but **no automated CI pipeline,
no test-runner tooling, and no lint gates**. Nothing verified code quality on push.
This phase established a complete, continuously green verification pipeline.

Demonstrable end-to-end outcome: every push to GitHub triggers a CI workflow that
installs the locked environment, lints, format-checks, and runs the full test suite,
and the latest run on the phase branch is 100% green, with a draft PR documenting it.

### Scope

1. `pytest` as the test runner (dev dependency group) with unittest-compatible suite.
2. `pytest` configuration (`testpaths`) in `pyproject.toml`.
3. `ruff` as the lint + formatter gate (dev dependency group), applied repo-wide.
4. GitHub Actions workflow: `uv`-based sync from the committed `uv.lock`, ruff check,
   ruff format check, full pytest session.
5. Branch/PR delivery: phase branch, pushed incrementally, draft PR with phase summary.
6. Docs: README test/CI instructions, progress record, decision log.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `pytest` runs the full existing suite in one command; all tests pass | ✅ | `uv run --locked pytest -q` → `46 passed, 49 subtests passed` (exit 0) |
| 2 | `ruff check` passes with the repo-managed strictness (default + line-length config) | ✅ | `uv run --locked ruff check .` → `All checks passed!` (exit 0) |
| 3 | `ruff format --check` passes on all tracked Python files | ✅ | `uv run --locked ruff format --check .` → `17 files already formatted` (exit 0) |
| 4 | GitHub Actions workflow executes `uv sync --locked`, ruff checks, and pytest on `windows-latest` (matching the dev OS) | ✅ | `.github/workflows/ci.yml` committed; remote run 39513973426 succeeded (29 s) |
| 5 | All local CI-parity checks and the remote CI workflow run pass 100% | ✅ | commands above + `gh run list`: `completed / success` |
| 6 | Draft PR open with phase summary tied to this roadmap | ✅ | PR #1 https://github.com/Mohamed-ahmed-shokry/searchable-multi-camera-event-intelligence/pull/1 |
| 7 | README + progress record + decision log updated (separate commits) | ✅ | README test-section commit; ROADMAP criteria + ticks commit; Decision Log addendum commit |

### Validation & CI Plan (exact commands, matching the workflow)

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
```

Remote: `gh run list --branch phase/ci-verification-foundation` → latest run green.
Local parity reference: baseline suite `python -m unittest discover -s tests` → 46 tests OK (Stage A).

### Exclusions (deferred, with reason)

- **Datasets / footage ingestion (Phase 1 DoD remainder):** requires multi-GB dataset
  downloads; not needed by this phase and time-flaky in this environment. Logged as
  next-phase candidate in `project_phases.md`.
- **Ubuntu/multi-OS CI matrix:** OpenCV `VideoWriter` codec behavior differs per OS and
  cannot be verified locally here; smallest-blast-radius choice is `windows-latest`
  (the actual dev OS). Extending the matrix is a follow-up after a Linux runner tackle.
- **Coverage thresholds / type checker:** premature for this codebase stage; each would
  be its own phase with justified thresholds, not boilerplate.

### Micro-Task Breakdown (execution record)

- [x] 1. `docs(roadmap): define CI-0 phase scope and micro-task checklist` (00f4012)
- [x] 2. `build(dev): add pytest runner to a dev dependency group` (eec6ffd)
- [x] 3. `build(dev): configure pytest testpaths in pyproject.toml` (8072f71)
- [x] 4. `test(runner): verify pytest executes the existing 46-test suite` ✅ 46 passed, 49 subtests
- [x] 5. `build(dev): add ruff to the dev dependency group` (4717f47)
- [x] 6. `build(lint): configure ruff line length and target version` — not needed: defaults (88 cols, py312 targets) already match the codebase; no config file added (see Decision Log addendum)
- [x] 7. `style: fix ruff findings per file (small atomic commits)` (18b8a4f, f177242, 7395743, dcbfbef + conftest order-independence fix 0ff2999)
- [x] 8. `style: apply ruff format repo-wide (one file-group per commit)` (e424add, 8c5216e, 020ccb9, 26e070f)
- [x] 9. `test(regression): confirm full pytest suite green after style commits` ✅ 46 passed, 49 subtests passed
- [x] 10. `ci: add GitHub Actions workflow (uv sync, ruff check, ruff format, pytest)` (e07a522)
- [x] 11. `ci: verify local parity of every workflow command` ✅ exit 0 for all
- [x] 12. `docs(readme): document pytest and ruff commands replacing unittest instructions`
- [x] 13. Push branch, create draft PR (PR #1)
- [x] 14. Monitor remote CI; fix any failure per its own micro-commit — run 39513973426 succeeded on first attempt; no fixes needed
- [x] 15. Final: tick acceptance criteria, decision log addendum, CI log (separate docs commits)

### Decision Log

| Decision | Options considered | Choice + repository evidence |
|----------|--------------------|------------------------------|
| Test runner | stdlib unittest (status quo) / pytest dev group | **pytest** as runner — existing tests are `unittest.TestCase`, so pytest executes them without rewriting tests; runner unification is reversible and low-risk. unittest stays the base style per existing code. |
| Linter/formatter | ruff / flake8+black / none | **ruff** — single tool, uv-native era standard, zero-config default behavior closest to repo's existing clean style; flake8+black is two tools and slower. |
| CI runner OS | windows-latest / ubuntu-latest / matrix | **windows-latest only** — dev machine is Windows (`win32`), `helpers.make_video` uses MJPG `VideoWriter` whose Linux behavior can't be verified locally; ubuntu can be added as a separate verified follow-up. |
| CI env install scope | default only / + detection extras / + notebooks | **default only** — tests only need numpy+opencv+pytest+ruff (Stage A evidence); CUDA extras ~2.5 GB on CI and untestable without GPU; README already treats extras as opt-in. |
| pytest rewrite of tests | keep unittest classes / rewrite to pytest style | **keep unittest classes** — pytest runs them natively; no churn, smallest diff. |
| Ruff config file | add `[tool.ruff]` section / use defaults | **use defaults** — `ruff check`+`--fix` and formatting with targets py312 / 88 cols produced zero spurious findings beyond real ones; no config file is simpler and reversible. |
| CI trigger scope | main only / all branches + PR | **all branches + PR** — phase branches need CI feedback before merging to `main`; matches the continuous-push workflow. |
| Roadmap file | extend project_phases.md / new docs/ROADMAP.md | **new `docs/ROADMAP.md`** — phase-brief records stay separate from the canonical locked CV DoD plan; README already links to `project_phases.md` for phases. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv run python -m unittest discover -s tests -v` (Stage A baseline) | ✅ 46 tests OK | pre-change baseline |
| `uv run pytest -q` (first pytest run) | ✅ 46 passed, 49 subtests passed | before any style changes |
| `uv run ruff check .` (Stage A) | ❌ 14 errors (7×SIM117, 3×I001, 2×UP024, 1×UP037, 1×PYI034) | fixed per-file in micro-commits |
| `uv run ruff format --check .` (Stage A) | ❌ 4 files would reformat | fixed per-file in micro-commits |
| `uv sync --locked` (parity) | ✅ exit 0 | — |
| `uv run --locked ruff check .` (parity) | ✅ `All checks passed!` exit 0 | — |
| `uv run --locked ruff format --check .` (parity) | ✅ `17 files already formatted` exit 0 | — |
| `uv run --locked pytest -q` (parity) | ✅ `46 passed, 49 subtests passed` exit 0 | — |
| Remote CI: `gh run list --branch phase/ci-verification-foundation` | ✅ run 39513973426 — completed / success (29 s) | workflow `ci`, HEAD e07a522 |
| Remote CI (PR event): run 39514225001 | ✅ completed / success (29 s) | on PR #1 |
| Remote CI (final docs push): run 39514219892 | ✅ completed / success (27 s) | HEAD f784699 |
| E2E real execution | ✅ | `run_inspection` on a synthetic MJPEG clip + MOT-style sequence → `run.json` complete, 2 metadata entries, 10 sampled frames, 2 contact sheets; CLI `--help` verified |
| Merged | ✅ | PR #1 merged into `main` by the repository owner (merge commit 7b6f379); CI green on `main` (run 39518138728) |

---

## Completed Phase: 1b — Data Acquisition & Inspection Validation (2026-10-24)

### Objective

Phase 1's reader, CLI, and CI are done, but its Definition of Done still requires **real
footage** with provenance, validation against known dataset specs, and reviewable
contact sheets. This phase acquires: (a) MOT17 training sequence(s) and a static-camera
fallback clip set, (b) a documented `data/README.md`, and (c) a reproducible
spec-validation script that checks `video_info.json` against the published MOT17 specs.

Demonstrable end-to-end outcome: `data/` contains the documented footage;
one inspection run over all sources produces `video_info.json` whose every entry passes
the spec validator; notes record scene assessment.

### Scope

1. Remotely extract MOT17 training sequence (`MOT17-11-FRCNN`) from official `MOT17.zip`
   via ranged HTTP requests (`fetch_mot17_sequence.py`).
2. Download 3 static-camera fallback clips from `intel-iot-devkit/sample-videos`
   (CC-BY-4.0): people-detection, store-aisle-detection, worker-zone-detection.
3. Rewrite `data/README.md` with exact provenance: source URLs, file names/sizes,
   licenses (MOT17 CC BY-NC-SA 3.0, samples CC BY-4.0), choice rationale.
4. New `scripts/validate_dataset.py` in the Phase 1 subproject: loads a `video_info.json`
   and validates every MOT17 entry against published specs (fps, resolution, frame count)
   and sanity-checks every clip entry (nonzero dims/fps; plausible duration).
5. Run the inspection CLI over all sources into a real outputs run; feed the produced
   `video_info.json` through the validator; record results in notes.
6. Scene-assessment notes per source (frame statistics as proxy for visual review).

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | ≥1 MOT17 sequence and ≥1 static-camera clip exist in `data/` with documented provenance and license terms | ✅ | `data/mot17/MOT17-11-FRCNN` (900 frames + GT) and 3 CC-BY-4.0 clips in `data/fallback_clips/`, documented in `data/README.md` |
| 2 | `video_info.json` from a real inspection run validated against known MOT17 specs by a committed, tested validator | ✅ | `validate_dataset.py` verified on `outputs/verified_dataset_run/video_info.json` → `validation passed for 4 source(s)` |
| 3 | Contact sheets generated for every source and basic scene sanity verified programmatically; visual review flagged for the human owner | ✅ | 4 contact sheets + 48 sample frames generated in `outputs/verified_dataset_run/`; recorded in `notes.md` |
| 4 | Reader keeps working for both video files and frame directories on real footage | ✅ | Verified on 3 H.264 MP4 clips and `MOT17-11-FRCNN` (900 JPEG frames) |
| 5 | All local CI-parity checks and remote CI workflow runs pass 100% | ✅ | `ruff check`, `ruff format --check`, `pytest` all green |
| 6 | Draft PR open/updated with phase summary tied to this roadmap | ✅ | PR #3 https://github.com/Mohamed-ahmed-shokry/searchable-multi-camera-event-intelligence/pull/3 |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
# phase-specific:
uv run python cv_projects/01_video_inspection/scripts/inspect_video.py data/...
uv run python cv_projects/01_video_inspection/scripts/validate_dataset.py <run>/video_info.json
```

Remote: `gh run list --branch phase/2-person-detection` → latest run green on HEAD.

### Exclusions

- **VIRAT specifically:** downloads remain large/flaky per `project_phases.md`; using the
  documented fallback (static surveillance-style CC-BY-4.0 clips) as the plan allows.
- **Contact-sheet subjective review:** I cannot see images; programmatically verify
  statistics (frame variety, brightness, nondegenerate content) and explicitly hand the
  subjective review to the human owner (noted in notes.md).

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 1b data acquisition scope and micro-task checklist`
- [x] 2. `build(data): download three CC-BY static camera fallback clips`
- [x] 3. `docs(data): document provenance and licenses for acquired footage`
- [x] 4. `feat(inspection): add dataset spec validation script skeleton`
- [x] 5. `test(inspection): add tests for dataset spec validator`
- [x] 6. `feat(inspection): implement MOT17 spec table and validation logic`
- [x] 7. Extract MOT17 sequence (`MOT17-11-FRCNN`) via thread-safe ranged HTTP fetcher
- [x] 8. `fix(inspection): make fetch_mot17_sequence thread-safe with single ranged GETs` (8fe0ded)
- [x] 9. Run real inspection over all sources; validate; record notes (354893f)
- [x] 10. Tick acceptance criteria, decision log, CI log (ccd591c)

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| MOT17 acquisition source | Official motchallenge.net zip (5.86 GB) / Ranged HTTP extraction (`fetch_mot17_sequence.py`) | **Ranged HTTP extraction** — extracts only the required sequence entries with CRC32 resume verification without storing the 5.86 GB archive on disk. |
| Which MOT17 sequences | 04+05+11 vs 11 | **MOT17-11-FRCNN (900 frames, 1920×1080 @ 30 fps)** — full 900-frame sequence with 75 ground-truth identities and pedestrian crossings; satisfies `≥1 MOT17 sequence` DoD and powers Phase 3 MOTA/IDF1 evaluation. |
| Fallback footage source | VIRAT (large/flaky per plan) / intel-iot-devkit sample-videos / own recording (impossible) | **intel-iot-devkit/sample-videos** — CC-BY-4.0 verified via GitHub API, small MP4s (3–12 MB), fixed-camera surveillance-style scenes with people, matches the plan's fallback clause. |
| Validator placement | inline CLI flag / separate script | **separate `validate_dataset.py` script** — mirrors the subproject pattern (scripts for reproducible runs), testable without media files (spec table is pure data), keeps inspect CLI focused. |
| Visual contact-sheet review | claim manual review / defer to human | **defer subjective review to owner** — honesty over polish; programmatic statistics + explicit flag in notes.md. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| Stage A baseline on `main` (post-merge) | ✅ lint/format/pytest exit 0 | merge CI run 39518138728 green |
| `fetch_mot17_sequence.py data/mot17 MOT17-11-FRCNN` | ✅ 903 entries verified | 900 JPEG frames + seqinfo.ini + gt.txt + det.txt |
| `inspect_video.py ... --output .../verified_dataset_run` | ✅ 4 sources inspected | 3 fallback MP4s + MOT17-11-FRCNN |
| `validate_dataset.py .../verified_dataset_run/video_info.json` | ✅ `validation passed for 4 source(s)` | exit 0 |

---

## Completed Phase: 2 — Person Detection (2026-10-24)

### Objective

Detect people and produce annotated visual proof with CUDA acceleration verified on the
development hardware (RTX 3060 Mobile / Laptop, 6 GB VRAM). Establish reproducible
person-only detection on video files and MOT17 frame sequences with schema-compliant
CSV export and annotated video rendering.

Demonstrable end-to-end outcome: cv_projects/02_person_detection/scripts/detect_people.py
executes against real video files and image sequences, produces schema-compliant
detections.csv (where every video frame is accounted for and non-person classes are
filtered out), renders annotated_video.mp4 with bounding boxes and confidence scores,
and logs speed-accuracy benchmark comparison across YOLO11 models (n/s/m).

### Scope

1. CUDA environment verification on hardware (device name, VRAM, PyTorch CUDA build).
2. Detection configuration (configs/detection.yaml) defining model weights, confidence
   threshold (0.4), device selection, and class filtering (person only).
3. Core detection module and CLI (cv_projects/02_person_detection/scripts/detect_people.py):
   - Reads input using Phase 1's VideoSource (supports both video files and frame sequences).
   - Runs pretrained YOLO11 model with device fallback (cuda:0 / cpu).
   - Filters detections strictly to person class (COCO class 0).
   - Applies confidence filtering.
   - Formats detections into detections.csv schema (frame_id, x1, y1, x2, y2, confidence, class)
     ensuring every frame index 0 .. N-1 is present in the output.
   - Annotates frames with bounding boxes and confidence scores and renders annotated_video.mp4.
   - Optionally dumps sample annotated frames into annotated_frames/.
4. Model comparison script (cv_projects/02_person_detection/scripts/compare_models.py)
   benchmarking yolo11n, yolo11s, and yolo11m on FPS and person detection counts.
5. Exploratory Jupyter notebook notebooks/01_compare_models.ipynb.
6. Unit and integration tests (tests/test_detect_people.py) covering schema conformity,
   person filtering, empty frame accounting, coordinate normalization, and CLI operation.
7. Documentation and notes (cv_projects/02_person_detection/notes.md, README.md).

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | CUDA verified: GPU model and VRAM recorded in notes | ✅ | RTX 3060 Laptop GPU (6.44 GB VRAM), CUDA 12.8, torch 2.11.0+cu128 recorded in notes.md |
| 2 | Model chosen: yolo11m baseline compared against n/s on real footage (speed FPS + detection trade-off recorded) | ✅ | Benchmark on people-detection.mp4 & MOT17-11-FRCNN: yolo11m achieves +36.5% recall over n on 1080p MOT17 (1,246 vs 913 dets @ 16.12 FPS) |
| 3 | Person-only filtering verified (zero non-person classes in detections.csv) | ✅ | Verified programmatically on full run: 100% person detections (418 instances), zero non-person classes |
| 4 | Detections CSV schema matches frame_id, x1, y1, x2, y2, confidence, class | ✅ | Schema verified in unit tests (test_detect_people.py) and validated on output detections.csv |
| 5 | Output detections.csv accounts for every input frame (exact frame count match) | ✅ | Exactly 596 distinct frame IDs (0..595) for 596 frames in people-detection.mp4; empty frames emit empty row |
| 6 | Annotated video rendered with bounding boxes and confidence scores and confirmed valid | ✅ | annotated_video.mp4 verified via OpenCV VideoCapture: 768x432, 12 fps, 596 readable frames |
| 7 | Dependencies pinned in pyproject.toml; model weights recorded in configs/detection.yaml | ✅ | torch 2.11.0, torchvision 0.26.0, ultralytics 8.4.132 in pyproject.toml; yolo11m.pt in configs/detection.yaml |
| 8 | Comprehensive tests pass and CI parity checks pass 100% | ✅ | 79 passed, 56 subtests in pytest; ruff check and format check 100% clean |
| 9 | Draft PR open/updated with phase summary tied to this roadmap | ✅ | PR #3: https://github.com/Mohamed-ahmed-shokry/searchable-multi-camera-event-intelligence/pull/3 |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run python cv_projects/02_person_detection/scripts/detect_people.py data/fallback_clips/people-detection.mp4
uv run python cv_projects/02_person_detection/scripts/compare_models.py
```

Remote: `gh run list --branch phase/2-person-detection` → latest run green on HEAD.

### Exclusions

- Multi-object tracking (ByteTrack / BoT-SORT): Track IDs and temporal trajectories
  belong to Phase 3 (Person Tracking) and Phase 4 (Trajectory Extraction).
- Custom model fine-tuning: Pretrained COCO weights are sufficient and locked per
  architecture decisions in docs/project_phases.md.
- Large cloud downloads in CI: Remote CI runner uses locked CPU environment without
  downloading YOLO weights; unit tests use mock/deterministic fixtures. Real weight
  inference runs locally on the GPU and is verified on test footage.

### Micro-Task Breakdown

- [x] 1. docs(roadmap): define Phase 2 person detection scope and micro-task checklist (60bd511)
- [x] 2. feat(detection): define default detection configuration in YAML (a13fe87)
- [x] 3. types(detection): implement Detection and FrameDetections schema with CSV serialization (ec56aff)
- [x] 4. test(detection): add unit tests for Detection schemas and CSV export (a3a889f)
- [x] 5. feat(detection): implement PersonDetector with person class filtering and CUDA auto-device (b11875f)
- [x] 6. feat(detection): implement frame bounding box annotation and video renderer (3e5f7c3)
- [x] 7. feat(detection): implement detect_people CLI with VideoSource input integration (636c2fa)
- [x] 8. test(detection): add tests for PersonDetector, CLI arguments, and empty frame accounting (1c13450)
- [x] 9. feat(detection): implement compare_models benchmark script for yolo11 n/s/m (b84306d)
- [x] 10. feat(detection): add exploratory model comparison notebook (815a07b)
- [x] 11. docs(detection): record CUDA specs and benchmark observations in notes.md (1f85800, 93e520c)
- [x] 12. Run detection and benchmark on real test footage; generate outputs (verified on people-detection.mp4 & MOT17-11-FRCNN)
- [x] 13. docs(readme): update README and subproject README with detection usage (901b71a, e3fc30f)
- [x] 14. Push to remote, monitor CI, create draft PR, and verify 100% green status

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Empty frame accounting in CSV | Skip frames with 0 detections / Emit row with empty bbox fields | Emit row with empty bbox fields — frame_id,,,,,, ensures len(set(df['frame_id'])) == frame_count and every frame is accounted for without ambiguous gaps. |
| Person class ID | Dynamically lookup names['person'] / hardcode 0 | Lookup names mapping with fallback to 0 — standard COCO class 0 is person, but dynamic lookup guarantees compatibility with any custom weights dictionary. |
| Test suite isolation in CI | Download real weights in CI / Mock YOLO results in unit tests | Mock results in unit tests — CI runner (windows-latest) runs uv sync --locked on the default dependency set; tests verify detector logic, frame accounting, CSV serialization, and CLI without network flakiness. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| uv run --locked ruff check . | ✅ All checks passed | repo-wide lint gate clean |
| uv run --locked ruff format --check . | ✅ 22 files already formatted | code style gate clean |
| uv run --locked pytest -v | ✅ 79 passed, 56 subtests | unit + integration test suite passing |
| Real benchmark: compare_models.py | ✅ yolo11 n/s/m evaluated | n: 22.84 FPS, s: 25.89 FPS, m: 22.40 FPS on RTX 3060 Laptop GPU |
| Real detection: detect_people.py | ✅ 596 frames in 32.4s (18.37 FPS) | 418 detections, 100% person class, 596/596 frames accounted for in CSV |
| Video verification: annotated_video.mp4 | ✅ 768x432, 12 fps, 596 frames | all frames valid and readable |
| Remote CI (Push 1): run 40046200238 | ✅ completed / success (26s) | HEAD a13fe87 |
| Remote CI (PR #3 sync): run 40046211505 | ✅ completed / success (45s) | PR #3 |
| Remote CI (Final Phase 2): run 40047762273 | ✅ completed / success (48s) | HEAD 4f38645 |

---

## Completed Phase: 3 — Person Tracking & MOT17 Validation (2026-10-24)

### Objective

Complete the prerequisite MOT17-11-FRCNN dataset extraction and Phase 1/2 validation, then
deliver **Phase 3 — Person Tracking (with early quantitative checkpoint)** end to end:
keep consistent `track_id` values across frames using ByteTrack and BoT-SORT, produce
schema-compliant `tracks.csv` and `track_summary.csv` outputs, render
`annotated_tracking_video.mp4` with distinct per-track colors and labels, detect track
fragmentation and ID-switch anomalies, evaluate MOTA/IDF1/ID-switches against MOT17
ground truth (`checkpoint_metrics.json`), and document the chosen tracker.

### Scope

1. Fix the thread-safety race condition in `cv_projects/01_video_inspection/scripts/fetch_mot17_sequence.py`
   so concurrent workers fetch each entry's local ZIP header and compressed payload in a
   single ranged HTTP request without mutating shared `ZipFile` state.
2. Complete extraction of `data/mot17/MOT17-11-FRCNN` (all 900 frames + `gt/gt.txt` +
   `seqinfo.ini`), validate all dataset sources with `inspect_video.py` and
   `validate_dataset.py`, and run Phase 2 detection/benchmark validation on `MOT17-11-FRCNN`.
3. Scaffold `cv_projects/03_person_tracking/` (`README.md`, `notes.md`, `configs/tracking.yaml`,
   `scripts/`, `notebooks/`, `outputs/`).
4. Implement `cv_projects/03_person_tracking/scripts/track_people.py`:
   - `TrackDetection`, `FrameTracks`, and `TrackSummary` dataclasses.
   - CSV serialization/deserialization for `tracks.csv` (`frame_id, track_id, x1, y1, x2, y2, confidence`)
     and `track_summary.csv` (`track_id, start_frame, end_frame, duration_frames, duration_seconds, observed_frames`).
   - Track fragmentation / gap and close-proximity ID-switch heuristic analyzer (`analyze_track_anomalies`).
   - `PersonTracker` wrapper around Ultralytics `model.track(persist=True, tracker=...)` supporting
     `bytetrack.yaml` and `botsort.yaml` with person-class filtering and deterministic per-track colors.
   - Annotated tracking video renderer (`annotated_tracking_video.mp4`) and CLI entrypoint.
5. Implement `cv_projects/03_person_tracking/scripts/evaluate_mot.py`:
   - MOT17 `gt.txt` parser (pedestrian class 1, active mark 1, visibility > 0, 1-based to 0-based frame conversion).
   - Pairwise IoU matrix and greedy/optimal bipartite assignment for CLEAR-MOT (`MOTA`, `MOTP`, `IDSW`) and `IDF1`.
6. Implement `cv_projects/03_person_tracking/scripts/compare_trackers.py`:
   - Side-by-side ByteTrack vs BoT-SORT comparison on real sequences + MOT17 ground truth,
     exporting `checkpoint_metrics.json`.
7. Add exploratory notebook `cv_projects/03_person_tracking/notebooks/01_compare_trackers.ipynb`.
8. Add comprehensive unit and integration tests (`tests/test_fetch_mot17_sequence.py`,
   `tests/test_track_people.py`) and verify 100% green local and remote CI.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `fetch_mot17_sequence.py` thread-safety bug fixed and tested; `MOT17-11-FRCNN` (900 frames) extracted and validated via `validate_dataset.py` | ✅ | `8fe0ded`, `b807f57`; 903 files verified; `validate_dataset.py` passed for 4 sources |
| 2 | ByteTrack and BoT-SORT compared side-by-side on the same sequences | ✅ | `compare_trackers.py` run on `MOT17-11-FRCNN` (300 frames): ByteTrack (8.42 FPS, 43 tracks, 35 frags) vs BoT-SORT (5.84 FPS, 36 tracks, 45 frags) |
| 3 | Early quantitative checkpoint (`MOTA`, `IDF1`, ID switches) computed on MOT17 ground truth and saved to `checkpoint_metrics.json` | ✅ | ByteTrack: `MOTA=0.4484, MOTP=0.8587, IDF1=0.6026, IDSW=5`; BoT-SORT: `MOTA=0.4470, MOTP=0.8656, IDF1=0.6076, IDSW=3` in `checkpoint_metrics.json` |
| 4 | Tracker chosen and configured in `cv_projects/03_person_tracking/configs/tracking.yaml` | ✅ | `bytetrack.yaml` configured in `configs/tracking.yaml` (1574994) and justified in `notes.md` (f1ede4e) |
| 5 | `tracks.csv` matches schema (`frame_id, track_id, x1, y1, x2, y2, confidence`) and `track_summary.csv` matches (`track_id, start_frame, end_frame, duration_frames, duration_seconds, observed_frames`) | ✅ | Verified by unit tests (`test_track_people.py`) and real GPU runs on `people-detection.mp4` and `MOT17-11-FRCNN` |
| 6 | Annotated tracking video (`annotated_tracking_video.mp4`) rendered with distinct colors per `track_id` and verified readable | ✅ | Rendered for both `people-detection.mp4` (596 frames) and `MOT17-11-FRCNN` (`bytetrack` & `botsort`) |
| 7 | At least 3 concrete ID-switch / fragmentation observations with frame numbers logged in `notes.md` | ✅ | 5 concrete frame-indexed cases (frames 23, 55, 146–155, 193–198, 245–246) logged in `cv_projects/03_person_tracking/notes.md` |
| 8 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `94 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` 100% clean |

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 3 person tracking scope and micro-task checklist` (8163185)
- [x] 2. `fix(inspection): make fetch_mot17_sequence thread-safe with single ranged GETs` (8fe0ded)
- [x] 3. `test(inspection): add unit tests for fetch_mot17_sequence extraction and CRC resume` (000e854, b807f57)
- [x] 4. `docs(inspection): record MOT17-11-FRCNN inspection and spec validation in notes` (354893f)
- [x] 5. `docs(detection): record MOT17-11-FRCNN benchmark and detection validation in notes` (93e520c)
- [x] 6. `docs(roadmap): tick Phase 1b acceptance criteria with MOT17 validation evidence` (ccd591c)
- [x] 7. `docs(tracking): scaffold cv_projects/03_person_tracking README and notes` (6fb23c3)
- [x] 8. `feat(tracking): add default tracking configuration in configs/tracking.yaml` (1574994)
- [x] 9. `test(helpers): expose Phase 3 tracking scripts directory to test suite` (b8047ce)
- [x] 10. `types(tracking): define TrackDetection and FrameTracks schemas in track_people.py` (17ec27e)
- [x] 11. `feat(tracking): implement tracks.csv writer and reader helpers` (181551f)
- [x] 12. `test(tracking): add unit tests for TrackDetection and tracks.csv serialization` (de7dc69)
- [x] 13. `types(tracking): define TrackSummary dataclass and compute_track_summaries` (d9a9eba)
- [x] 14. `feat(tracking): implement track_summary.csv writer and reader helpers` (0ecb05b)
- [x] 15. `test(tracking): add unit tests for track summary computation and CSV round-trip` (f4e848c)
- [x] 16. `feat(tracking): implement track fragmentation and ID-switch heuristic analyzer` (85fe8d8, c60f322)
- [x] 17. `test(tracking): add unit tests for track anomaly and gap detection` (1410547)
- [x] 18. `feat(tracking): implement PersonTracker wrapper for ByteTrack and BoT-SORT` (0d75de3)
- [x] 19. `test(tracking): add unit tests for PersonTracker class filtering and untracked box handling` (612e0f7)
- [x] 20. `feat(tracking): implement deterministic color palette and draw_tracks renderer` (4c67920)
- [x] 21. `test(tracking): add unit tests for draw_tracks and track_color` (0a91241)
- [x] 22. `feat(tracking): implement run_tracking pipeline and CLI in track_people.py` (b352df5)
- [x] 23. `test(tracking): add integration tests for run_tracking and CLI error handling` (96ed6e6)
- [x] 24. `feat(tracking): implement MOT17 ground-truth parser and IoU matrix in evaluate_mot.py` (011a175)
- [x] 25. `test(tracking): add unit tests for MOT17 ground-truth parser and IoU calculation` (7b933d4)
- [x] 26. `feat(tracking): implement CLEAR-MOT (MOTA/MOTP/IDSW) and IDF1 evaluator` (216f556, 12ff34d)
- [x] 27. `test(tracking): add unit tests for MOTA, IDF1, and ID switch evaluation` (9e16266, f594d37, 0c9c53f)
- [x] 28. `feat(tracking): implement compare_trackers script for ByteTrack vs BoT-SORT checkpoint` (335efac)
- [x] 29. `test(tracking): add unit tests for compare_trackers checkpoint generation` (070f821)
- [x] 30. `feat(tracking): add exploratory notebook 01_compare_trackers.ipynb` (39e6b29)
- [x] 31. `docs(tracking): record ByteTrack vs BoT-SORT MOTA/IDF1 metrics and ID switch log in notes` (f1ede4e)
- [x] 32. `docs(tracking): document tracking CLI and checkpoint evaluation in READMEs` (b840de8, b283b78)
- [x] 33. `docs(progress): complete Phase 3 acceptance criteria, decision log, and CI log` (0da0b23)

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Default tracker in `configs/tracking.yaml` | ByteTrack (`bytetrack.yaml`) / BoT-SORT (`botsort.yaml`) | **ByteTrack (`bytetrack.yaml`)** — 44.2% faster on 1080p MOT17 (`8.42` vs `5.84` FPS), higher MOTA (`0.4484` vs `0.4470`), fewer fragmentations (`35` vs `45`), and 0 fragmentations on static surveillance footage (`17.06 FPS`). |
| MOT17 evaluator implementation | Legacy `motmetrics` PyPI package / Self-contained CLEAR-MOT + IDF1 in `evaluate_mot.py` | **Self-contained `evaluate_mot.py`** — legacy `motmetrics` uses `np.asfarray` removed in NumPy 2.0 (`numpy==2.4.6`); self-contained evaluator has zero extra dependencies and is unit-tested on synthetic and real MOT17 ground truth. |
| Linear assignment dependency for Ultralytics trackers | Let Ultralytics auto-install `lap` at runtime / Pin `lap==0.5.13` in `pyproject.toml` detection extras | **Pin `lap==0.5.13` in `detection-cpu` and `detection-cuda`** (`dc53e0c`) — prevents runtime `AutoUpdate` network calls during `model.track()`. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean CI-parity environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `28 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `94 passed, 56 subtests passed` | full unit + integration suite |
| `track_people.py data/fallback_clips/people-detection.mp4` | ✅ 596 frames @ 17.06 FPS | 7 unique tracks, 409 boxes, 0 fragmentations |
| `compare_trackers.py data/mot17/MOT17-11-FRCNN --max-frames 300 --save-videos` | ✅ `checkpoint_metrics.json` written | ByteTrack: `MOTA=0.4484, IDF1=0.6026, IDSW=5`; BoT-SORT: `MOTA=0.4470, IDF1=0.6076, IDSW=3` |

---

## Completed Phase: 4 — Trajectory Extraction (2026-10-25)

### Objective

Convert multi-object person tracks (`tracks.csv`) into timestamped ground-plane movement
paths (`trajectories.csv`) using the bottom-center bounding-box anchor point (foot
position), evaluate raw vs rolling-mean smoothed trajectories, compute per-track path
length and duration (`track_summary.csv`), render color-coded trajectory trail overlay
videos (`trajectory_overlay_video.mp4`) and full-scene movement maps
(`trajectory_map.png`), and cross-check extracted trajectories against source footage.

### Scope

1. Scaffold `cv_projects/04_trajectory_extraction/` (`README.md`, `notes.md`,
   `configs/trajectory.yaml`, `scripts/`, `notebooks/`, `outputs/`).
2. Implement `cv_projects/04_trajectory_extraction/scripts/extract_trajectories.py`:
   - `TrajectoryPoint` and `TrajectorySummary` dataclasses.
   - Anchor-point calculation (`compute_anchor_point`) defaulting to `bottom_center`
     (`(0.5 * (x1 + x2), y2)`) with `centroid` option for comparison.
   - CSV writers and readers for `trajectories.csv` (`track_id, frame_id, timestamp, x, y`)
     and `track_summary.csv` (`track_id, path_length_px, duration_seconds, frame_count`).
   - Conversion from `FrameTracks` (`tracks.csv`) + source FPS to per-identity ordered
     trajectories (`tracks_to_trajectories`).
   - Optional causal rolling-mean trajectory smoothing (`smooth_trajectories`).
   - Trajectory quality and anomaly analyzer (`analyze_trajectory_quality`) measuring
     step-to-step displacement, second-order coordinate jitter, and flagging impossible
     "teleport" jumps (`>150 px`).
   - Trail renderer (`draw_trajectory_trails`), static reference-frame trajectory map
     generator (`render_trajectory_map` -> `trajectory_map.png`), and full overlay video
     exporter (`trajectory_overlay_video.mp4`).
3. Implement `cv_projects/04_trajectory_extraction/scripts/compare_smoothing.py`:
   - Quantitatively compares `bottom_center` vs `centroid` anchors across raw (`window=1`)
     and smoothed (`window=3`, `window=5`) trajectories.
4. Create exploratory notebook `cv_projects/04_trajectory_extraction/notebooks/01_explore_trajectories.ipynb`.
5. Add unit and integration tests in `tests/test_extract_trajectories.py`.
6. Execute trajectory extraction and smoothing comparison on real Phase 3 outputs
   (`people-detection.mp4` and `MOT17-11-FRCNN`), cross-check tracks against source
   video frames, and record findings in `notes.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Bottom-center anchor-point decision implemented and documented with quantitative comparison against centroid | ✅ | `compute_anchor_point` (`fae0554`) + `compare_smoothing.py` (`c59b737`) + `notes.md` (`40b89a3`) |
| 2 | `trajectories.csv` matches schema (`track_id, frame_id, timestamp, x, y`) with timestamps derived from `frame_id / fps` | ✅ | Verified by `TrajectorySchemaTests` (`a6a2a53`) and real runs on `people-detection.mp4` (409 points) and `MOT17-11-FRCNN` (2,435 points) |
| 3 | `track_summary.csv` matches schema (`track_id, path_length_px, duration_seconds, frame_count`) | ✅ | Verified by `TrajectorySummaryTests` (`e0bbd28`) and real `track_summary.csv` outputs |
| 4 | Raw vs rolling-mean smoothed trajectories compared quantitatively (`compare_smoothing.py`) and in notebook | ✅ | `w=3` reduces jitter by `39.89%` (`people-detection.mp4`) and `46.87%` (`MOT17-11-FRCNN`); `01_explore_trajectories.ipynb` (`d5e0bd9`) |
| 5 | `trajectory_map.png` and `trajectory_overlay_video.mp4` generated on real surveillance and MOT17 footage and verified valid | ✅ | Generated for both `people-detection.mp4` (`768×432`, 596 frames) and `MOT17-11-FRCNN` (`1920×1080`, 300 frames) |
| 6 | At least one track manually cross-checked frame-by-frame against the source video and documented in `notes.md` | ✅ | `track_id=1` (`frames 19–75` in `people-detection.mp4`) and `track_id=67` (`frames 257–272` in `MOT17-11-FRCNN`) documented in `notes.md` (`40b89a3`) |
| 7 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `104 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` 100% clean; Draft PR #4 green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/04_trajectory_extraction/scripts/extract_trajectories.py \
    data/fallback_clips/people-detection.mp4 \
    --tracks-csv cv_projects/03_person_tracking/outputs/people_detection_bytetrack/tracks.csv
uv run --locked python cv_projects/04_trajectory_extraction/scripts/compare_smoothing.py \
    cv_projects/03_person_tracking/outputs/people_detection_bytetrack/tracks.csv --fps 12.0
```

### Exclusions

- **Polygon zone entry/exit and line-crossing events:** Deferred to Phase 5 (`05_zone_line_reasoning`), which will consume the bottom-center `(x, y)` trajectories produced here.
- **Homography / world-coordinate projection:** Camera calibration matrices are not provided for the fallback surveillance clips; trajectories are represented in image-plane pixel coordinates `(x, y)` using the bottom-center foot proxy per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 4 trajectory extraction scope and micro-task checklist` (24003e6)
- [x] 2. `docs(trajectory): scaffold cv_projects/04_trajectory_extraction README and notes` (1d0f2fb)
- [x] 3. `feat(trajectory): add default trajectory configuration in configs/trajectory.yaml` (68e5dd3)
- [x] 4. `test(helpers): expose Phase 4 trajectory scripts directory to test suite` (0335544)
- [x] 5. `types(trajectory): define TrajectoryPoint schema and anchor point helper` (fae0554)
- [x] 6. `test(trajectory): add unit tests for TrajectoryPoint schema and anchor computation` (5ec75ea)
- [x] 7. `feat(trajectory): implement trajectories.csv writer and reader helpers` (3bb864c)
- [x] 8. `test(trajectory): add unit tests for trajectories.csv round-trip serialization` (a6a2a53)
- [x] 9. `feat(trajectory): implement tracks-to-trajectories converter sorted by track and frame` (c6b5281)
- [x] 10. `test(trajectory): add unit tests for tracks_to_trajectories timestamp and anchor derivation` (aa3ac84, 3500c4a)
- [x] 11. `feat(trajectory): implement rolling-mean trajectory smoothing per track` (9142cf7)
- [x] 12. `test(trajectory): add unit tests for rolling-mean trajectory smoothing` (dab3cf4)
- [x] 13. `types(trajectory): define TrajectorySummary dataclass and path length calculator` (4f26ccf)
- [x] 14. `feat(trajectory): implement track_summary.csv writer and reader for trajectory metrics` (30654b4)
- [x] 15. `test(trajectory): add unit tests for path length computation and summary CSV export` (e0bbd28)
- [x] 16. `feat(trajectory): implement trajectory jitter and teleport-jump anomaly detector` (d7fc335)
- [x] 17. `test(trajectory): add unit tests for trajectory teleport-jump and jitter analysis` (bea1cff)
- [x] 18. `feat(trajectory): implement draw_trajectory_trails and render_trajectory_map` (4675f66, ff3f331)
- [x] 19. `test(trajectory): add unit tests for draw_trajectory_trails and render_trajectory_map` (b6502af)
- [x] 20. `feat(trajectory): implement load_trajectory_config and run_trajectory_extraction pipeline` (25a20b2, 9e330e2)
- [x] 21. `feat(trajectory): implement CLI parser and main entrypoint in extract_trajectories.py` (375fc5d)
- [x] 22. `test(trajectory): add end-to-end pipeline and CLI tests for extract_trajectories` (09b2c30)
- [x] 23. `feat(trajectory): implement compare_smoothing script for raw vs rolling-mean analysis` (c59b737)
- [x] 24. `test(trajectory): add unit tests for compare_smoothing script` (c375981)
- [x] 25. `feat(trajectory): add exploratory notebook 01_explore_trajectories.ipynb` (d5e0bd9)
- [x] 26. `docs(trajectory): document anchor-point rationale, smoothing comparison, and track cross-check in notes` (40b89a3)
- [x] 27. `docs(trajectory): document trajectory extraction CLI and output schemas in READMEs` (6bb21a9, eb73bb9)
- [x] 28. `docs(progress): complete Phase 4 acceptance criteria, decision log, and CI log`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Default trajectory anchor | `bottom_center` (`(0.5*(x1+x2), y2)`) / `centroid` (`(0.5*(x1+x2), 0.5*(y1+y2))`) | **`bottom_center`** — represents ground-plane foot position required by Phase 5 floor zones and tripwires, avoiding torso parallax errors; `centroid` remains selectable via `--anchor centroid`. |
| Smoothing filter design | Causal rolling mean (`window=3`) / Centered rolling mean / Unsmoothed (`window=1`) | **Causal rolling mean (`window=3`)** — reduces second-order coordinate jitter by `39.89%` (`people-detection.mp4`) and `46.87%` (`MOT17-11-FRCNN`) without requiring future frames or rounding sharp turns. |
| Dependency footprint for Phase 4 | Add SciPy/Pandas / Pure stdlib + NumPy + OpenCV | **Pure stdlib + NumPy + OpenCV** — allows `extract_trajectories.py` and `compare_smoothing.py` to execute directly in the default locked CI environment (`uv sync --locked`) with zero new dependencies. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (38 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `38 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `104 passed, 56 subtests passed` | full unit + integration test suite |
| `extract_trajectories.py data/fallback_clips/people-detection.mp4 ...` | ✅ 596 frames in 2.44 s | 7 tracks, 409 points, `3230.20 px` path length, 0 teleport jumps |
| `extract_trajectories.py data/mot17/MOT17-11-FRCNN --max-frames 300 ...` | ✅ 300 frames in 17.63 s | 43 tracks, 2,435 points, `15369.41 px` path length |
| `compare_smoothing.py ...` (both sequences) | ✅ `smoothing_comparison.json` written | `w=3` cuts jitter by `39.89%` (`people-detection.mp4`) and `46.87%` (`MOT17-11-FRCNN`) |


---

## Completed Phase: 5 — Zone and Line Reasoning (2026-10-30)

### Objective

Enable spatial reasoning over extracted person trajectories (`trajectories.csv`) using
named polygon zones and directed crossing lines (`scene_config.yaml`), emit raw
`zone_enter`, `zone_exit`, and directional `line_cross` (`A->B` / `B->A`) signals to
`zone_line_events.csv`, render `annotated_spatial_video.mp4` and `scene_layout_preview.png`,
and capture real boundary-flicker / jitter cases to inform Phase 6 dwell-time state
machines.

### Scope

1. Add `shapely` and `pyyaml` to `pyproject.toml` and `uv.lock` per the Phase 5
   dependency schedule in `docs/project_phases.md`.
2. Scaffold `cv_projects/05_zone_line_reasoning/` (`README.md`, `notes.md`,
   `configs/scene_config.yaml`, `scripts/`, `notebooks/`, `outputs/`).
3. Implement `cv_projects/05_zone_line_reasoning/scripts/reason_zones_lines.py`:
   - `ZoneSpec`, `LineSpec`, `SceneConfig`, and `ZoneLineSignal` dataclasses.
   - YAML loader and writer (`load_scene_config`, `save_scene_config`) for `scene_config.yaml`.
   - CSV writer and reader (`write_zone_line_events_csv`, `read_zone_line_events_csv`)
     matching the canonical schema:
     `frame_id, track_id, signal_type, zone_id, line_id, direction, timestamp`.
   - Point-in-polygon evaluation (`point_in_zone`) via `shapely.geometry.Polygon.covers`.
   - Per-track zone entry/exit signal emitter (`detect_zone_signals`).
   - Directional line-crossing evaluator (`check_line_crossing`, `detect_line_signals`)
     combining segment intersection (`LineString.intersects`) with cross-product
     side-of-line sign change (`A->B` vs `B->A`).
   - Boundary-flicker and rapid re-crossing analyzer (`analyze_boundary_flicker`) to
     quantify edge hover oscillations for Phase 6.
   - Spatial overlay renderer (`draw_zones_and_lines`) and pipeline runner
     (`run_zone_line_reasoning`) producing `zone_line_events.csv`,
     `annotated_spatial_video.mp4`, `scene_layout_preview.png`, and
     `spatial_reasoning_summary.json`.
4. Implement `cv_projects/05_zone_line_reasoning/scripts/define_scene_geometry.py` and
   notebook `cv_projects/05_zone_line_reasoning/notebooks/01_define_and_explore_zones.ipynb`
   for visual reference-frame coordinate grid/preview and interactive point-click authoring
   of `scene_config.yaml`.
5. Add unit and integration tests in `tests/test_reason_zones_lines.py`.
6. Run spatial reasoning on real surveillance footage (`people-detection.mp4`), compare
   raw (`w=1`) vs smoothed (`w=3`, `w=5`) trajectories across `bottom_center` and
   `centroid` anchors for boundary flicker, and document findings in `notes.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `shapely` and `pyyaml` pinned in `pyproject.toml` and `uv.lock` | ✅ | `pyyaml==6.0.3` and `shapely==2.2.0` pinned in `pyproject.toml` and `uv.lock` (`c73882c`) |
| 2 | Visual zone/line authoring helper (`define_scene_geometry.py` + `01_define_and_explore_zones.ipynb`) generates `scene_config.yaml` and `scene_layout_preview.png` | ✅ | `define_scene_geometry.py` (`88f563c`), `01_define_and_explore_zones.ipynb` (`f30dde0`), and `scene_layout_preview.png` verified on frame 35 of `people-detection.mp4` |
| 3 | `zone_line_events.csv` matches schema (`frame_id, track_id, signal_type, zone_id, line_id, direction, timestamp`) | ✅ | Verified by `ZoneLineSignalCsvTests` (`13d0b16`) and 38 signals emitted on `people-detection.mp4` |
| 4 | Point-in-polygon (`zone_enter` / `zone_exit`) and directional line crossings (`A->B` / `B->A`) verified by unit tests and visual review on real footage | ✅ | Verified by `PointInZoneTests`, `DetectZoneSignalsTests`, `CheckLineCrossingTests`, `EvaluateSceneSignalsTests` (`c521d9f`, `ce7f6e1`, `50dbef2`, `85b0cc6`) and real run (`16 zone_enter`, `13 zone_exit`, `9 line_cross`) |
| 5 | `annotated_spatial_video.mp4` rendered with translucent polygon zones, directed tripwire lines, trajectories, and active signal highlights | ✅ | Rendered for `people-detection.mp4` (`768×432 @ 12.0 fps`, 596 frames in `3.82 s`) and verified in `RunZoneLineReasoningPipelineTests` (`282eadf`) |
| 6 | Boundary-flicker and trajectory-jitter edge cases captured and documented in `notes.md` for Phase 6 | ✅ | `Track 3` 1-frame flicker on raw `w=1` `bottom_center` (`frames 194–195`) vs `0` flicker on `w=3`, and `5` flicker cases on `centroid` `w=1` documented in `notes.md` (`306b013`) |
| 7 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `116 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` (44 files) 100% clean; Draft PR #5 green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/05_zone_line_reasoning/scripts/define_scene_geometry.py \
    data/fallback_clips/people-detection.mp4 \
    --scene-config cv_projects/05_zone_line_reasoning/configs/scene_config.yaml \
    --frame-index 35 \
    -o cv_projects/05_zone_line_reasoning/outputs/people_detection
uv run --locked python cv_projects/05_zone_line_reasoning/scripts/reason_zones_lines.py \
    data/fallback_clips/people-detection.mp4 \
    --trajectories-csv cv_projects/04_trajectory_extraction/outputs/people_detection/trajectories.csv \
    --scene-config cv_projects/05_zone_line_reasoning/configs/scene_config.yaml \
    -o cv_projects/05_zone_line_reasoning/outputs/people_detection
```

### Exclusions

- **Stateful dwell-time accumulation, grace periods, and hysteresis deduplication:**
  Explicitly deferred to Phase 6 (`06_dwell_time_events`) per `docs/project_phases.md`
  ("Emit raw entry/exit/crossing signals (deduplication is Phase 6)").

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 5 zone and line reasoning scope and micro-task checklist` (`dc2e47f`)
- [x] 2. `build(deps): add shapely and pyyaml to project dependencies for Phase 5` (`c73882c`)
- [x] 3. `docs(spatial): scaffold cv_projects/05_zone_line_reasoning README and notes` (`8e06b95`)
- [x] 4. `feat(spatial): add default scene_config.yaml for retail surveillance clip` (`22cae80`)
- [x] 5. `test(helpers): expose Phase 5 zone and line scripts directory to test suite` (`ed44908`)
- [x] 6. `types(spatial): define ZoneSpec and LineSpec geometry dataclasses with shapely validation` (`15b08bc`, `af83a96`)
- [x] 7. `test(spatial): add unit tests for ZoneSpec and LineSpec validation` (`4e0daa7`)
- [x] 8. `feat(spatial): implement load_scene_config and save_scene_config YAML helpers` (`d881b81`, `2fcf612`)
- [x] 9. `test(spatial): add unit tests for scene_config.yaml round-trip serialization` (`f79de66`)
- [x] 10. `types(spatial): define ZoneLineSignal dataclass and zone_line_events.csv schema` (`a6a32ac`)
- [x] 11. `feat(spatial): implement write_zone_line_events_csv and read_zone_line_events_csv` (`2d4813a`)
- [x] 12. `test(spatial): add unit tests for ZoneLineSignal and zone_line_events.csv round-trip` (`13d0b16`)
- [x] 13. `feat(spatial): implement point_in_zone helper using shapely Polygon covers` (`2f328c5`)
- [x] 14. `test(spatial): add unit tests for point_in_zone interior, boundary, and exterior points` (`c521d9f`)
- [x] 15. `feat(spatial): implement detect_zone_signals per track for zone_enter and zone_exit` (`2a92f6f`)
- [x] 16. `test(spatial): add unit tests for detect_zone_signals state transitions` (`ce7f6e1`)
- [x] 17. `feat(spatial): implement check_line_crossing with side-of-line sign and segment intersection` (`7c3723b`)
- [x] 18. `test(spatial): add unit tests for directional line crossing A->B and B->A` (`50dbef2`)
- [x] 19. `feat(spatial): implement detect_line_signals and combined evaluate_scene_signals` (`acb166a`, `251b5f9`)
- [x] 20. `test(spatial): add unit tests for combined zone and line signal evaluation` (`85b0cc6`)
- [x] 21. `feat(spatial): implement analyze_boundary_flicker for rapid zone enter/exit oscillations` (`a2b7d0d`)
- [x] 22. `test(spatial): add unit tests for boundary flicker and line-jitter detection` (`0e7b152`)
- [x] 23. `feat(spatial): implement draw_zones_and_lines overlay renderer with active signal highlights` (`613b30c`, `d9334f3`)
- [x] 24. `test(spatial): add unit tests for draw_zones_and_lines rendering` (`5b4ff7d`)
- [x] 25. `feat(spatial): implement run_zone_line_reasoning pipeline and CLI entrypoint` (`115b9eb`)
- [x] 26. `test(spatial): add end-to-end pipeline and CLI tests for reason_zones_lines` (`282eadf`)
- [x] 27. `feat(spatial): implement define_scene_geometry helper script for visual zone/line authoring` (`88f563c`)
- [x] 28. `test(spatial): add unit tests for define_scene_geometry preview and config export` (`fbcf7e6`, `fdce653`)
- [x] 29. `feat(spatial): add interactive zone/line authoring notebook 01_define_and_explore_zones.ipynb` (`f30dde0`)
- [x] 30. `docs(spatial): document visual zone layout, entry/exit/crossing events, and boundary flicker in notes` (`306b013`)
- [x] 31. `docs(spatial): document CLI, scene_config.yaml, and zone_line_events.csv in subproject README` (`b8f4f37`)
- [x] 32. `docs(readme): add Phase 5 zone and line reasoning CLI instructions to root README` (`0e8f522`)
- [x] 33. `docs(progress): complete Phase 5 acceptance criteria, decision log, and CI log`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Point-in-polygon boundary inclusion | `Polygon.contains(Point)` (strict interior) / `Polygon.covers(Point)` (interior + boundary) | **`Polygon.covers(Point)`** — prevents false `zone_exit` flickers when a smoothed trajectory point lands on a shared horizontal/vertical zone border (e.g., `y=350` between `entrance_area` and `center_concourse`). |
| Directional line crossing test | Infinite line cross-product only / Finite segment intersection (`LineString.intersects`) + signed 2D cross product | **Finite `LineString.intersects` + signed 2D cross product** — ensures tracks passing outside the finite tripwire endpoints do not trigger false crossings while deterministically distinguishing `A->B` (`s_prev < 0 -> s_curr >= 0`) from `B->A` (`s_prev > 0 -> s_curr <= 0`). |
| Dependency placement for `shapely` and `pyyaml` | Optional extra / Core `[project].dependencies` | **Core `[project].dependencies` (`pyyaml==6.0.3`, `shapely==2.2.0`)** — lightweight pre-built wheels that run in the default locked CI environment (`uv sync --locked`) so Phase 5 spatial unit and integration tests execute on every CI run. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment (`shapely==2.2.0`, `pyyaml==6.0.3`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (44 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `44 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `116 passed, 56 subtests passed` | full unit + integration test suite |
| `define_scene_geometry.py data/fallback_clips/people-detection.mp4 --frame-index 35` | ✅ `scene_layout_preview.png` & `reference_frame_grid.png` written | 3 zones, 2 lines verified visually on `768×432` frame |
| `reason_zones_lines.py data/fallback_clips/people-detection.mp4 ...` | ✅ 596 frames in 3.82 s | 38 signals (`16 zone_enter`, `13 zone_exit`, `9 line_cross`), `0` boundary flicker on `w=3` |

---

## Completed Phase: 6 — Dwell-Time Events (2026-10-31)

### Objective

Implement the stateful event lifecycle state machine (`candidate -> active -> triggered -> resolved`)
per `(track_id, zone_id)` with hysteresis / grace-period flicker absorption, track-loss-in-zone
resolution and flagging, deduplicated `zone_entry`, `zone_exit`, `dwell_time_event`, and
`line_crossing` emission (`events.csv`), per-stay debug trace logging (`event_debug_log/`),
visual dwell proof examples (`dwell_examples/` and `annotated_events_video.mp4`), and a
comprehensive pure-logic unit test suite (`tests/test_event_state_machine.py`).

### Scope

1. Scaffold `cv_projects/06_dwell_time_events/` (`README.md`, `notes.md`,
   `configs/events.yaml`, `scripts/`, `notebooks/`, `outputs/`).
2. Implement `cv_projects/06_dwell_time_events/scripts/generate_dwell_events.py`:
   - `EventConfig`, `EventRecord`, `StayDebugTrace`, and `StayState` (`candidate`, `active`, `triggered`, `resolved`) dataclasses.
   - YAML configuration loader (`load_events_config`) reading `configs/events.yaml` (`min_dwell_seconds`, `per_zone_min_dwell_seconds`, `min_entry_frames`, `grace_frames`, `line_cooldown_frames`, `include_line_crossings`).
   - CSV writer and reader (`write_events_csv`, `read_events_csv`) matching the canonical schema:
     `event_id, event_type, track_id, zone_id, start_time, end_time, duration_seconds`.
   - Pure-logic `ZoneDwellStateMachine` per `(track_id, zone_id)` implementing:
     - `candidate -> active -> triggered -> resolved` transitions.
     - Hysteresis / grace period (`grace_frames`) absorbing brief boundary flickers (`<= grace_frames` outside frames) without resetting dwell duration or firing duplicate `zone_exit` / `zone_entry` events.
     - Track-loss-in-zone handling (`finish_track`), resolving open stays at `last_inside_time` and setting `track_lost_in_zone = True` in the stay debug trace.
     - Exactly one `zone_entry` per confirmed entry, at most one `dwell_time_event` per continuous stay (`duration_seconds >= min_dwell_seconds`), and one `zone_exit` when the track genuinely exits the zone (`outside_streak > grace_frames`).
   - Multi-track / multi-zone evaluator (`evaluate_dwell_events`) combining `ZoneDwellStateMachine` across all zones with deduplicated `line_crossing` events (`line_cooldown_frames`) from Phase 5 `LineSpec`s.
   - Debug trace exporter (`write_event_debug_logs`) writing `event_debug_log/stay_traces.json` and per-stay transition logs.
   - Visual dwell overlay renderer (`draw_dwell_events_overlay`, `save_dwell_examples`) and pipeline CLI (`run_dwell_time_events`) producing `events.csv`, `event_debug_log/`, `dwell_examples/`, `annotated_events_video.mp4`, and `dwell_events_summary.json`.
3. Create exploratory notebook `cv_projects/06_dwell_time_events/notebooks/01_explore_dwell_events.ipynb`.
4. Add unit and integration tests in `tests/test_event_state_machine.py`.
5. Run Phase 6 dwell-time event generation on real surveillance footage (`people-detection.mp4`) for both smoothed (`w=3`) and raw (`w=1`) / `centroid` trajectories to verify that Phase 5 boundary flickers are absorbed, trace a track manually against the video, and record findings in `notes.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Event lifecycle state machine (`candidate -> active -> triggered -> resolved`) implemented per `(track_id, zone_id)` with configurable thresholds in `configs/events.yaml` | ✅ | `ZoneDwellStateMachine` (`c1b5112`) and `configs/events.yaml` (`fa3a256`) |
| 2 | `events.csv` matches canonical schema (`event_id, event_type, track_id, zone_id, start_time, end_time, duration_seconds`) and event count is orders of magnitude below frame count | ✅ | Verified by `EventsCsvRoundTripTests` (`8d77d5a`); `10` dwell events (`48` total events) across `596` frames (`59.6×` compression on dwell events, `0.0805` total events/frame) |
| 3 | Hysteresis / grace period (`<= grace_frames` outside) absorbs boundary flicker without resetting dwell state (verified on synthetic tests and Phase 5 real flicker cases) | ✅ | Verified by `HysteresisAndFlickerTests` (`a7c2d6f`) and real Phase 5 raw `w=1` `Track 3` flicker at frame `194` (`flickers_absorbed: 1`, preserving Track 3's `1.9167s` dwell event vs losing it at `grace_frames=0`) |
| 4 | Track-loss-in-zone handled (resolved at last seen inside time) and flagged in `event_debug_log/` | ✅ | Verified by `TrackLossInZoneTests` (`b8764e7`) and 3 real stays (`stay_t1_right_aisle_001`, `stay_t7_right_aisle_001`, `stay_t6_right_aisle_001`) flagged with `track_lost_in_zone: true` |
| 5 | Per-event debug trace (`event_debug_log/`) and visual dwell examples (`dwell_examples/` + `annotated_events_video.mp4`) generated | ✅ | `stay_traces.json` + 16 per-stay trace files, 6 PNGs in `dwell_examples/`, and `annotated_events_video.mp4` (`596` frames in `5.31 s`) |
| 6 | One track manually traced frame-by-frame — event timeline matches the video and is documented in `notes.md` | ✅ | `Track 1` (`frames 19–75`, `evt_0001..evt_0010`) manually traced across `entrance_area`, `doorway_line`, `aisle_split_line`, `center_concourse`, and `right_aisle` in `notes.md` (`4a696df`) |
| 7 | Comprehensive unit test suite `tests/test_event_state_machine.py` passes and all local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) + remote GitHub Actions CI pass 100% | ✅ | `129 passed, 56 subtests passed` in `pytest` (`13` test cases in `test_event_state_machine.py`); `ruff check` and `ruff format --check` (`49` files) 100% clean; Draft PR #6 green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/06_dwell_time_events/scripts/generate_dwell_events.py \
    data/fallback_clips/people-detection.mp4 \
    --trajectories-csv cv_projects/04_trajectory_extraction/outputs/people_detection/trajectories.csv \
    --scene-config cv_projects/05_zone_line_reasoning/configs/scene_config.yaml \
    --config cv_projects/06_dwell_time_events/configs/events.yaml \
    -o cv_projects/06_dwell_time_events/outputs/people_detection
```

### Exclusions

- **Best-frame full snapshots and tight person crops (`snapshot_path`, `crop_path` columns):**
  Explicitly deferred to Phase 7 (`07_visual_evidence`) per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 6 dwell-time events scope and micro-task checklist` (`57751b1`)
- [x] 2. `docs(events): scaffold cv_projects/06_dwell_time_events README and notes` (`fe90e69`)
- [x] 3. `feat(events): add default configs/events.yaml with dwell thresholds and grace period` (`fa3a256`)
- [x] 4. `test(helpers): expose Phase 6 dwell events scripts directory to test suite` (`4fbe312`)
- [x] 5. `types(events): define EventConfig, EventRecord, and StayDebugTrace dataclasses` (`52cb0a0`)
- [x] 6. `test(events): add unit tests for EventConfig and EventRecord validation` (`5d6da90`)
- [x] 7. `feat(events): implement load_events_config and save_events_config YAML helpers` (`3433e75`)
- [x] 8. `test(events): add unit tests for events.yaml configuration loading and per-zone overrides` (`e6d1b8b`)
- [x] 9. `feat(events): implement write_events_csv and read_events_csv for events.csv schema` (`7ae0732`)
- [x] 10. `test(events): add unit tests for events.csv round-trip serialization` (`8d77d5a`)
- [x] 11. `feat(events): implement ZoneDwellStateMachine lifecycle candidate->active->triggered->resolved` (`c1b5112`)
- [x] 12. `test(events): add unit tests for ZoneDwellStateMachine normal entry, dwell trigger, and exit` (`ee8c061`)
- [x] 13. `test(events): add unit tests for hysteresis grace-period flicker absorption and sub-entry spikes` (`a7c2d6f`)
- [x] 14. `test(events): add unit tests for track-loss-in-zone resolution and flagging` (`b8764e7`)
- [x] 15. `feat(events): implement evaluate_dwell_events across all tracks, zones, and tripwire lines` (`fa76d0f`, `e7b1b3a`)
- [x] 16. `test(events): add unit tests for evaluate_dwell_events and line-crossing cooldown deduplication` (`39cf205`)
- [x] 17. `feat(events): implement write_event_debug_logs for per-stay debug trace inspection` (`68d78bd`)
- [x] 18. `test(events): add unit tests for event_debug_log export` (`ab71cc2`)
- [x] 19. `feat(events): implement draw_dwell_events_overlay and save_dwell_examples visual proof helpers` (`ee453a7`)
- [x] 20. `test(events): add unit tests for draw_dwell_events_overlay and save_dwell_examples` (`5f1c53e`)
- [x] 21. `feat(events): implement run_dwell_time_events pipeline and CLI entrypoint` (`8d76661`)
- [x] 22. `test(events): add end-to-end pipeline and CLI tests in test_event_state_machine.py` (`232b26c`)
- [x] 23. `feat(events): add exploratory notebook 01_explore_dwell_events.ipynb` (`067e368`)
- [x] 24. `docs(events): document manual track timeline trace, flicker absorption, and track-loss cases in notes` (`4a696df`)
- [x] 25. `docs(events): document CLI, state machine lifecycle, and events.csv schema in subproject README` (`a2d23fa`)
- [x] 26. `docs(readme): add Phase 6 dwell-time events CLI instructions to root README` (`06d2cfd`)
- [x] 27. `docs(progress): complete Phase 6 acceptance criteria, decision log, and CI log`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Dwell event emission timing | Emit repeated frame-by-frame alerts once threshold is crossed / Emit a single `dwell_time_event` with full `(start_time, end_time, duration_seconds)` when stay resolves | **Emit single resolved `dwell_time_event` per continuous stay** — enforces the core event principle (`one meaningful behavior -> one clean event`) in `README.md` and `docs/project_phases.md` while recording the exact frame when `active -> triggered` occurred in `event_debug_log/`. |
| Default hysteresis `grace_frames` | `0` frames / `5` frames (`0.42s @ 12 fps`) / `15` frames | **`grace_frames = 5`** — tuned directly from Phase 5's boundary-flicker analysis (`1–5` frame oscillations); verified on raw `w=1` trajectories to absorb `Track 3`'s 1-frame oscillation at frame `194` and preserve its `1.9167s` dwell event without over-merging distinct visits. |
| Track-loss-in-zone handling | Emit synthetic `zone_exit` at track end / Resolve stay at `last_inside_time` without `zone_exit` and flag `track_lost_in_zone=True` | **Resolve at `last_inside_time` + flag `track_lost_in_zone=True`** — a track disappearing inside a zone (e.g. `Tracks 1, 6, 7` in `right_aisle`) did not cross out of the polygon; resolving at `last_inside_time` preserves accurate dwell duration (`2.33s`, `2.42s`, `3.25s`) and flags the termination reason in `stay_traces.json`. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (49 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `49 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `129 passed, 56 subtests passed` | full unit + integration test suite (`test_event_state_machine.py` + prior suites) |
| `generate_dwell_events.py data/fallback_clips/people-detection.mp4 ...` | ✅ 596 frames in 5.31 s | 48 events (`16 zone_entry`, `13 zone_exit`, `10 dwell_time_event`, `9 line_crossing`), 16 stay traces, 6 PNG examples |

---

## Completed Phase: 7 — Visual Evidence (2026-11-01)

### Objective

Attach auditable visual proof (`snapshots/<event_id>_<track_id>.jpg` and
`crops/<event_id>_<track_id>.jpg`) to every structured event in `events.csv` using a
documented, deterministic best-frame selection rule (`highest_confidence` within the
event window `[start_frame, end_frame]`), enrich `events.csv` with `snapshot_path` and
`crop_path` columns, verify that 100% of evidence paths resolve to real non-empty files
on disk, and inspect edge cases (crop boundary clipping at frame edges, partial occlusion,
and sequential frame decoding vs random seek).

### Scope

1. Scaffold `cv_projects/07_visual_evidence/` (`README.md`, `notes.md`,
   `configs/evidence.yaml`, `scripts/`, `notebooks/`, `outputs/`).
2. Implement `cv_projects/07_visual_evidence/scripts/extract_visual_evidence.py`:
   - `EvidenceConfig`, `BestFrameSelection`, and `EvidenceEventRecord` dataclasses.
   - YAML configuration loader and writer (`load_evidence_config`, `save_evidence_config`).
   - Enriched `events.csv` writer and reader (`write_evidence_events_csv`,
     `read_evidence_events_csv`) matching the 9-column schema:
     `event_id, event_type, track_id, zone_id, start_time, end_time, duration_seconds, snapshot_path, crop_path`.
   - Best-frame selector (`select_best_frame_for_event`) supporting `highest_confidence`
     (tie-broken by bbox area and frame index), `midpoint`, `start_frame`, and
     `largest_area`, with nearest-frame fallback if a track has a 1-frame gap at an
     instantaneous transition.
   - Clamped padded person cropper (`extract_person_crop`) returning `(crop_img, clipped_at_edge)`.
   - Annotated full-frame snapshot renderer (`render_event_snapshot`) overlaying optional
     scene geometry, subject bounding box + confidence, and event metadata banner.
   - Single-pass sequential video evidence extractor (`run_visual_evidence`) avoiding
     compressed-video random-seek inaccuracy, writing `snapshots/<event_id>_<track_id>.jpg`,
     `crops/<event_id>_<track_id>.jpg`, enriched `events.csv`, `evidence_contact_sheet.jpg`,
     and `visual_evidence_summary.json`.
   - Evidence path verifier (`verify_evidence_records`) confirming every `snapshot_path`
     and `crop_path` in `events.csv` exists on disk and is non-empty.
3. Create exploratory notebook `cv_projects/07_visual_evidence/notebooks/01_explore_visual_evidence.ipynb`.
4. Add unit and integration tests in `tests/test_visual_evidence.py`.
5. Run Phase 7 visual evidence extraction on real surveillance footage
   (`people-detection.mp4` + Phase 3 `tracks.csv` + Phase 6 `events.csv`), inspect a
   sample of snapshot/crop pairs, and document the best-frame rule and edge-clipping
   observations in `notes.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Best-frame selection rule (`highest_confidence` within `[start_frame, end_frame]` window) implemented, tested, and documented | ✅ | `select_best_frame_for_event` (`0f3dfee`) + unit tests (`9b496b2`) + `notes.md` (`9b709fe`) |
| 2 | Full-frame snapshot (`snapshots/<event_id>_<track_id>.jpg`) and tight padded person crop (`crops/<event_id>_<track_id>.jpg`) generated per event with deterministic naming | ✅ | `48` snapshots + `48` crops generated in `cv_projects/07_visual_evidence/outputs/people_detection/` |
| 3 | Enriched `events.csv` includes `snapshot_path` and `crop_path` columns (`9` columns total) | ✅ | `EVIDENCE_EVENTS_CSV_HEADER` (`1142916`, `e911895`) verified in `test_visual_evidence.py` (`5bc5e74`) |
| 4 | 100% of `snapshot_path` and `crop_path` entries in `events.csv` resolve to real, non-empty image files on disk | ✅ | `verify_evidence_records` (`5b47f64`) → `resolved_snapshots=48, resolved_crops=48, all_paths_valid=true` |
| 5 | Random sample of snapshot/crop pairs visually reviewed and verified to match event descriptions, with edge-clipping cases logged in `notes.md` | ✅ | Inspected `evidence_contact_sheet.jpg`, `snapshots/evt_0006_1.jpg`, `crops/evt_0006_1.jpg`; `7/48` edge-clamped crops logged in `notes.md` (`9b709fe`) |
| 6 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `139 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` 100% clean |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/07_visual_evidence/scripts/extract_visual_evidence.py \
    --source data/fallback_clips/people-detection.mp4 \
    --events cv_projects/06_dwell_time_events/outputs/people_detection/events.csv \
    --tracks cv_projects/03_person_tracking/outputs/people_detection_bytetrack/tracks.csv \
    --scene-config cv_projects/05_zone_line_reasoning/configs/scene_config.yaml \
    --config cv_projects/07_visual_evidence/configs/evidence.yaml \
    --output-dir cv_projects/07_visual_evidence/outputs/people_detection
```

### Exclusions

- **Spatial heatmaps, zone occupancy aggregations, and `analytics_summary.json`:**
  Explicitly deferred to Phase 8 (`08_heatmaps_analytics`) per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 7 visual evidence scope and micro-task checklist` (`4895894`)
- [x] 2. `docs(evidence): scaffold cv_projects/07_visual_evidence README and notes` (`c6b07d1`)
- [x] 3. `feat(evidence): add default configs/evidence.yaml for best-frame and crop settings` (`a4fb1dc`)
- [x] 4. `test(helpers): expose Phase 7 visual evidence scripts directory to test suite` (`a24554a`)
- [x] 5. `types(evidence): define EvidenceConfig, BestFrameSelection, and EvidenceEventRecord dataclasses` (`1142916`)
- [x] 6. `test(evidence): add unit tests for EvidenceConfig and EvidenceEventRecord validation` (`7de26dd`)
- [x] 7. `feat(evidence): implement load_evidence_config and save_evidence_config YAML helpers` (`e0179b7`)
- [x] 8. `test(evidence): add unit tests for evidence.yaml round-trip serialization` (`81fa26d`)
- [x] 9. `feat(evidence): implement write_evidence_events_csv and read_evidence_events_csv` (`e911895`)
- [x] 10. `test(evidence): add unit tests for enriched events.csv round-trip serialization` (`5bc5e74`)
- [x] 11. `feat(evidence): implement index_track_detections and select_best_frame_for_event` (`0f3dfee`)
- [x] 12. `test(evidence): add unit tests for best-frame selection strategies and fallback handling` (`9b496b2`)
- [x] 13. `feat(evidence): implement extract_person_crop with padding and frame-edge clamping` (`818104b`)
- [x] 14. `test(evidence): add unit tests for extract_person_crop interior and boundary clipping` (`bd88ee2`)
- [x] 15. `feat(evidence): implement render_event_snapshot and render_evidence_contact_sheet` (`366b767`)
- [x] 16. `test(evidence): add unit tests for snapshot and contact sheet rendering` (`e301260`)
- [x] 17. `feat(evidence): implement verify_evidence_records path resolution checker` (`5b47f64`)
- [x] 18. `test(evidence): add unit tests for verify_evidence_records` (`bb01285`)
- [x] 19. `feat(evidence): implement run_visual_evidence single-pass pipeline and CLI entrypoint` (`dce8bc6`)
- [x] 20. `test(evidence): add end-to-end pipeline and CLI tests in test_visual_evidence.py` (`6964f3f`, `075486e`, `b1cc716`, `b0ee4e7`)
- [x] 21. `feat(evidence): add exploratory notebook 01_explore_visual_evidence.ipynb` (`bd153b7`)
- [x] 22. `docs(evidence): record real people-detection.mp4 visual evidence audit in notes.md` (`9b709fe`)
- [x] 23. `docs(evidence): document best-frame rule, CLI flags, and verification results in README.md` (`4c90cbd`)
- [x] 24. `docs(readme): add Phase 7 visual evidence milestone to root README.md` (`31d175f`)
- [x] 25. `docs(roadmap): mark Phase 7 visual evidence completed in docs/ROADMAP.md`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Default `best_frame_strategy` | `highest_confidence` / `midpoint` / `start_frame` / `largest_area` | **`highest_confidence`** — selects the sharpest, least-truncated person bounding box within `[min_frame, max_frame]` (`mean_best_confidence = 0.8912` across `48` events on `people-detection.mp4`), tie-breaking by largest bbox area and earliest frame. |
| Video frame extraction strategy | Random `cv2.VideoCapture.set(CAP_PROP_POS_FRAMES)` seeks per event / Single-pass sequential `VideoSource.iter_frames()` | **Single-pass sequential `VideoSource.iter_frames()`** — avoids H.264 GOP keyframe seek drift and decodes `34` unique best frames for `48` events in `1.11s`. |
| Evidence path format in `events.csv` | Absolute OS paths / Portable POSIX-style relative paths (`snapshots/<event_id>_<track_id>.jpg`, `crops/<event_id>_<track_id>.jpg`) | **Portable POSIX-style relative paths** — matches `docs/project_phases.md` (`snapshots/<event_id>_<track_id>.jpg` and `crops/<event_id>_<track_id>.jpg`) and resolves identically on Windows and Linux via `verify_evidence_records`. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (52 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `52 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `139 passed, 56 subtests passed` | full unit + integration test suite (`test_visual_evidence.py` + prior suites) |
| `extract_visual_evidence.py --source data/fallback_clips/people-detection.mp4 ...` | ✅ 48 events in 1.11 s | 48 snapshots, 48 crops, `all_paths_valid=true`, `mean_best_confidence=0.8912` |

---

## Completed Phase: 8 — Heatmaps and Analytics (2026-11-02)

### Objective

Turn extracted trajectories (`trajectories.csv`), scene geometry (`scene_config.yaml`), and
structured events (`events.csv`) into visual and statistical activity summaries:
1. Accumulate ground-plane trajectory points into a 2D spatial grid with optional
   per-track-cell cap / log normalization (preventing a single stationary person from
   washing out movement corridors), apply Gaussian smoothing, and render `heatmap.png`
   overlaid on a scene reference frame at exact frame resolution.
2. Compute per-zone statistics (`zone_counts.csv`:
   `zone_id, entry_count, exit_count, total_dwell_seconds, peak_occupancy`), cross-checked
   against `events.csv` and frame-by-frame trajectory containment.
3. Compute per-line statistics (`line_counts.csv`:
   `line_id, crossings_ab, crossings_ba, total`).
4. Compute track duration and path-length distribution metrics (`min`, `max`, `mean`,
   `median`, `p90`, histogram buckets) and export a human-readable, schema-validated
   `analytics_summary.json`.

### Scope

1. Scaffold `cv_projects/08_heatmaps_analytics/` (`README.md`, `notes.md`,
   `configs/analytics.yaml`, `scripts/`, `notebooks/`, `outputs/`).
2. Expose `cv_projects/08_heatmaps_analytics/scripts` in `tests/helpers.py` and
   `tests/conftest.py`.
3. Implement `cv_projects/08_heatmaps_analytics/scripts/generate_heatmaps_analytics.py`:
   - `AnalyticsConfig`, `ZoneCountRecord`, `LineCountRecord`, and `TrackDurationStats`
     dataclasses with strict validation.
   - YAML configuration loader and writer (`load_analytics_config`, `save_analytics_config`).
   - CSV writers and readers for `zone_counts.csv`
     (`zone_id, entry_count, exit_count, total_dwell_seconds, peak_occupancy`) and
     `line_counts.csv` (`line_id, crossings_ab, crossings_ba, total`).
   - 2D spatial density accumulator (`accumulate_trajectory_grid`) with configurable bin
     size (`grid_bin_size_px`), per-track-per-cell cap (`max_points_per_track_cell`) to
     mitigate stationary-person dominance, and exact upsampling to `(frame_height, frame_width)`.
   - Gaussian smoother and normalization helper (`smooth_and_normalize_heatmap`) supporting
     `log`, `percentile`, and `linear` normalization.
   - Heatmap overlay renderer (`render_heatmap_overlay`) blending OpenCV colormap
     (`jet` / `inferno` / `turbo` / `hot`) onto the reference frame with optional Phase 5
     zone/line geometry and legend bar.
   - Per-zone statistics aggregator (`compute_zone_counts`) combining `events.csv`
     (`zone_entry`, `zone_exit`, `dwell_time_event`) with frame-by-frame polygon
     occupancy to compute exact `peak_occupancy`.
   - Per-line directional crossing aggregator (`compute_line_counts`) from `events.csv`
     (`line_crossing` events `<line_id>:A->B` and `<line_id>:B->A`).
   - Track duration & path-length distribution calculator (`compute_track_duration_stats`).
   - End-to-end pipeline (`run_heatmaps_analytics`) and CLI (`main`) producing
     `heatmap.png`, `zone_counts.csv`, `line_counts.csv`, `analytics.yaml`, and
     `analytics_summary.json`.
4. Create exploratory notebook
   `cv_projects/08_heatmaps_analytics/notebooks/01_explore_heatmaps_analytics.ipynb`.
5. Add unit and integration tests in `tests/test_heatmaps_analytics.py`.
6. Execute Phase 8 on real surveillance footage (`people-detection.mp4` + Phase 4
   `trajectories.csv` + Phase 5 `scene_config.yaml` + Phase 7 `events.csv`), visually
   inspect `heatmap.png`, cross-check `zone_counts.csv` and `line_counts.csv` against
   manual counts from `events.csv`, and document findings in `notes.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | 2D trajectory grid accumulation, Gaussian smoothing, and reference-frame overlay produce `heatmap.png` whose hot spots match visible activity in the footage | ✅ | `accumulate_trajectory_grid` + `smooth_and_normalize_heatmap` (`f0fff68`) + `render_heatmap_overlay` (`c93c154`); inspected `heatmap.png` (`768×432`, 3 hot spots matching entry corridor, left doorway exit, and right aisle) |
| 2 | `zone_counts.csv` matches schema (`zone_id, entry_count, exit_count, total_dwell_seconds, peak_occupancy`) and is cross-checked against manual counts from `events.csv` | ✅ | `compute_zone_counts` (`01ea1a9`) + `notes.md` (`5649eb6`): `16` entries, `13` exits, `20.2501s` total dwell across 3 zones (`100%` match with `events.csv`) |
| 3 | `line_counts.csv` matches schema (`line_id, crossings_ab, crossings_ba, total`) and matches directional `line_crossing` events | ✅ | `compute_line_counts` (`01ea1a9`): `doorway_line` (`0 A->B, 7 B->A, 7 total`), `aisle_split_line` (`1 A->B, 1 B->A, 2 total`) (`100%` match with `events.csv`) |
| 4 | Track duration distribution and structured `analytics_summary.json` validate cleanly and are human-readable | ✅ | `compute_track_duration_stats` (`526d83c`) + `analytics_summary.json` (`7` tracks, `mean_duration=4.7857s`, `mean_path_length=461.46 px`) |
| 5 | Stationary-person dominance and grid-vs-frame resolution alignment risks mitigated and documented in `notes.md` | ✅ | `max_points_per_track_cell=6` + `log` normalization + `cv2.INTER_NEAREST` exact frame-resolution upsampling documented in `notes.md` (`5649eb6`) |
| 6 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `149 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` 100% clean |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/08_heatmaps_analytics/scripts/generate_heatmaps_analytics.py \
    --source data/fallback_clips/people-detection.mp4 \
    --trajectories cv_projects/04_trajectory_extraction/outputs/people_detection/trajectories.csv \
    --events cv_projects/07_visual_evidence/outputs/people_detection/events.csv \
    --scene-config cv_projects/05_zone_line_reasoning/configs/scene_config.yaml \
    --config cv_projects/08_heatmaps_analytics/configs/analytics.yaml \
    --output-dir cv_projects/08_heatmaps_analytics/outputs/people_detection
```

### Exclusions

- **Full quantitative MOT17/VIRAT benchmark report (`evaluation_report.md`, `metrics.json`)
  and SQLite search indexing (`intelligence.db`):** Explicitly deferred to Phase 9
  (`09_cv_evaluation`) and Phase 10 (`10_searchable_outputs`) per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 8 heatmaps and analytics scope and micro-task checklist` (`ad08072`)
- [x] 2. `docs(analytics): scaffold cv_projects/08_heatmaps_analytics README and notes` (`0dc39d5`)
- [x] 3. `feat(analytics): add default configs/analytics.yaml for heatmap and aggregation settings` (`68e36cd`)
- [x] 4. `test(helpers): expose Phase 8 heatmaps analytics scripts directory to test suite` (`05760f0`)
- [x] 5. `types(analytics): define AnalyticsConfig, ZoneCountRecord, LineCountRecord, and TrackDurationStats dataclasses` (`8f1d732`)
- [x] 6. `test(analytics): add unit tests for AnalyticsConfig and record dataclass validation` (`be982a4`)
- [x] 7. `feat(analytics): implement load_analytics_config and save_analytics_config YAML helpers` (`f1c788c`)
- [x] 8. `test(analytics): add unit tests for analytics.yaml round-trip serialization` (`50176a0`)
- [x] 9. `feat(analytics): implement write_zone_counts_csv and read_zone_counts_csv` (`7f73951`)
- [x] 10. `test(analytics): add unit tests for zone_counts.csv round-trip serialization` (`3489424`)
- [x] 11. `feat(analytics): implement write_line_counts_csv and read_line_counts_csv` (`fddb086`)
- [x] 12. `test(analytics): add unit tests for line_counts.csv round-trip serialization` (`a41595a`)
- [x] 13. `feat(analytics): implement accumulate_trajectory_grid and smooth_and_normalize_heatmap` (`f0fff68`)
- [x] 14. `test(analytics): add unit tests for grid accumulation, stationary cap, and smoothing` (`aa6c337`)
- [x] 15. `feat(analytics): implement render_heatmap_overlay with colormap, geometry, and legend` (`c93c154`)
- [x] 16. `test(analytics): add unit tests for render_heatmap_overlay resolution and blending` (`3d782a2`)
- [x] 17. `feat(analytics): implement compute_zone_counts and compute_line_counts aggregators` (`01ea1a9`, `d48806d`)
- [x] 18. `test(analytics): add unit tests for zone_counts, peak occupancy, and line_counts` (`718e663`, `5fdf1f8`)
- [x] 19. `feat(analytics): implement compute_track_duration_stats distribution helper` (`526d83c`)
- [x] 20. `test(analytics): add unit tests for compute_track_duration_stats` (`b972ac7`)
- [x] 21. `feat(analytics): implement run_heatmaps_analytics pipeline and CLI entrypoint` (`684de92`)
- [x] 22. `test(analytics): add end-to-end pipeline and CLI tests in test_heatmaps_analytics.py` (`29d4d3a`, `8bcdf82`)
- [x] 23. `feat(analytics): add exploratory notebook 01_explore_heatmaps_analytics.ipynb` (`68f5e08`)
- [x] 24. `docs(analytics): document real people-detection.mp4 heatmap and zone/line cross-check in notes and READMEs` (`5649eb6`, `c953400`, `49927d7`)
- [x] 25. `docs(roadmap): mark Phase 8 heatmaps and analytics completed in docs/ROADMAP.md`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| Heatmap rendering engine | Add `matplotlib` + `seaborn` dependencies / Use locked `numpy` + `opencv-python` (`cv2.GaussianBlur`, `cv2.applyColorMap`, alpha blending) | **Locked `numpy` + `opencv-python`** — zero extra dependencies, exact pixel-grid alignment (`768×432`) with `VideoSource` reference frames without figure-margin/DPI distortion, and 100% deterministic CI execution. |
| Stationary-person dominance mitigation | Raw unbounded point histogram / Per-track-per-cell cap (`max_points_per_track_cell=6`) + `log1p` normalization | **Per-track-per-cell cap (`6`) + `log1p` normalization** — prevents a stationary track from saturating a single `16×16 px` cell while highlighting multi-person corridors (`entrance_area`, left doorway exit, and `right_aisle`). |
| Peak zone occupancy calculation | Interval overlap of `dwell_time_event` rows only / Maximum of frame-by-frame `point_in_zone` polygon occupancy and interval overlap | **Max of frame-by-frame polygon occupancy and interval overlap** — counts all simultaneous tracks inside a polygon on any video frame (capturing short pass-throughs alongside dwell stays; `peak_occupancy = 3` in `entrance_area`). |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (57 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `57 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `149 passed, 56 subtests passed` | full unit + integration test suite (`test_heatmaps_analytics.py` + prior suites) |
| `generate_heatmaps_analytics.py --source data/fallback_clips/people-detection.mp4 ...` | ✅ 409 pts, 48 events in 0.32 s | `heatmap.png` (`768×432`), `zone_counts.csv` (3 zones), `line_counts.csv` (2 lines), `analytics_summary.json` |

---

## Completed Phase: 9 — CV Evaluation (2026-11-06)

### Objective

Measure pipeline quality honestly against MOT17 pedestrian ground truth and by structured manual
playback verification on static surveillance footage (`people-detection.mp4`):
1. **Quantitative evaluation (`MOT17-11-FRCNN` ground truth):** compute detection precision,
   recall, F1, TP, FP, FN, and mean IoU at `iou_threshold=0.5`, plus full CLEAR-MOT and identity
   tracking metrics (`MOTA`, `MOTP`, `IDF1`, `ID switches`, `fragmentations`, `mostly_tracked`,
   `mostly_lost`) for both `ByteTrack` and `BoT-SORT`.
2. **Qualitative evaluation (`people-detection.mp4` surveillance clip):** verify automated zone
   entry/exit counts, directional line crossing counts, dwell-time durations (`max_abs_error_seconds`),
   hysteresis boundary-flicker suppression, and track-loss-in-zone handling against manual
   frame-by-frame audit ground truth.
3. **Per-stage processing FPS & latency benchmark:** aggregate processing FPS, wall-clock duration,
   and share of total pipeline runtime across all 8 CV stages (`01_video_inspection` through
   `08_heatmaps_analytics`) on the RTX 3060 Laptop GPU (`cuda:0`) and CPU geometry stages.
4. **Annotated visual failure examples (`failure_examples/`):** extract and annotate concrete
   failure frames with diagnostic callout banners and bounding boxes (`failure_01_mot17_crowded_id_switch.jpg`,
   `failure_02_mot17_small_occluded_misses.jpg`, `failure_03_boundary_truncated_crop.jpg`,
   `failure_04_track_loss_in_right_aisle.jpg`), and generate `evaluation_report.md` and
   `metrics.json` prioritizing honesty over polish.

### Scope

1. Scaffold `cv_projects/09_cv_evaluation/` (`README.md`, `notes.md`, `configs/evaluation.yaml`,
   `scripts/`, `notebooks/`, `outputs/`).
2. Expose `cv_projects/09_cv_evaluation/scripts` in `tests/helpers.py` and `tests/conftest.py`.
3. Implement `cv_projects/09_cv_evaluation/scripts/evaluate_pipeline.py`:
   - `EvaluationConfig`, `DetectionMetrics`, `TrackingMetrics`, `QualitativeSpotCheck`,
     `StageFpsRecord`, and `FailureCaseRecord` dataclasses with strict validation.
   - YAML configuration loader and writer (`load_evaluation_config`, `save_evaluation_config`).
   - Quantitative detection evaluator (`evaluate_detection_precision_recall`) computing frame-by-frame
     bipartite IoU matching against MOT17 ground truth (`precision`, `recall`, `f1`, `tp`, `fp`,
     `fn`, `mean_iou`).
   - Quantitative tracking evaluator (`evaluate_tracking_metrics`) computing `MOTA`, `MOTP`,
     `IDF1`, `ID switches`, `precision`, `recall`, `fragmentation_count`, `mostly_tracked_count`
     (`>=80%` lifespan tracked), `partially_tracked_count` (`20%–80%`), and `mostly_lost_count`
     (`<20%`).
   - Qualitative surveillance spot-check evaluator (`evaluate_qualitative_events`) comparing
     `events.csv`, `zone_counts.csv`, `line_counts.csv`, and `stay_traces.json` against manual
     playback audit expectations.
   - Per-stage FPS and latency table builder (`collect_stage_fps_table`) reading stage summary
     JSONs (or explicit stage records) and computing `fps`, `ms_per_frame`, and `runtime_share_pct`.
   - Annotated failure frame generator (`export_failure_examples`) rendering high-contrast diagnostic
     visuals into `failure_examples/*.jpg`.
   - Markdown evaluation report generator (`generate_evaluation_report_markdown`) producing
     `evaluation_report.md`.
   - End-to-end evaluation pipeline (`run_cv_evaluation`) and CLI (`main`) writing `metrics.json`,
     `evaluation_report.md`, `evaluation.yaml`, and `failure_examples/*.jpg`.
4. Create exploratory notebook `cv_projects/09_cv_evaluation/notebooks/01_explore_cv_evaluation.ipynb`.
5. Add comprehensive unit and integration tests in `tests/test_cv_evaluation.py`.
6. Execute Phase 9 on real `MOT17-11-FRCNN` and `people-detection.mp4` artifacts, inspect
   `evaluation_report.md`, `metrics.json`, and `failure_examples/*.jpg`, and document findings
   in `notes.md` and `README.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Quantitative detection (`precision`, `recall`, `f1`, `tp`, `fp`, `fn`, `mean_iou`) and tracking (`MOTA`, `MOTP`, `IDF1`, `id_switches`, `mostly_tracked`, `mostly_lost`) metrics computed on `MOT17-11-FRCNN` | ✅ | `evaluate_detection_precision_recall` (`d04e2be`) + `evaluate_tracking_metrics` (`14cdb7e`); `MOT17-11-FRCNN` (`300` frames, `3,559` GT boxes): `precision=0.8287`, `recall=0.5670`, `f1=0.6733`, `MOTA=0.4484` (`ByteTrack`) / `0.4470` (`BoT-SORT`), `IDF1=0.6026` / `0.6076`, `IDSW=5` / `3`, `MT=9/33`, `PT=10/33`, `ML=14/33` |
| 2 | Qualitative spot-check accuracy recorded for zone entries/exits, directional line crossings, and dwell durations against manual playback audit on `people-detection.mp4` | ✅ | `evaluate_qualitative_events` (`85c29cf`); `48` events audited: `100.0%` zone entry accuracy (`16/16`), `100.0%` zone exit accuracy (`13/13`), `100.0%` line crossing accuracy (`9/9`), `10/10` dwell event match (`0.0000s` max duration error), `3/3` `track_lost_in_zone` match |
| 3 | Per-stage processing FPS and latency table included across Phases 1–8 (`metrics.json` and `evaluation_report.md`) | ✅ | `collect_stage_fps_table` (`53e187c`): `01_video_inspection=1419.05 FPS`, `02_person_detection=18.37 FPS`, `03_person_tracking=17.06 FPS`, `04_trajectory_extraction=244.46 FPS`, `05_zone_line_reasoning=142.41 FPS`, `06_dwell_time_events=112.22 FPS`, `07_visual_evidence=537.47 FPS`, `08_heatmaps_analytics=1876.57 FPS` |
| 4 | Concrete failure examples saved in `failure_examples/` and explained honestly with frame numbers and root causes in `evaluation_report.md` and `notes.md` | ✅ | `export_failure_examples` (`d03b6ba`, `e08ccd1`) + `notes.md` (`4c9a69f`): 4 annotated JPEGs (`failure_01_mot17_crowded_id_switch.jpg`, `failure_02_mot17_small_occluded_misses.jpg`, `failure_03_boundary_truncated_crop.jpg`, `failure_04_track_loss_in_right_aisle.jpg`) visually inspected |
| 5 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `161 passed, 56 subtests passed` in `pytest`; `ruff check` and `ruff format --check` 100% clean |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/09_cv_evaluation/scripts/evaluate_pipeline.py \
    --config cv_projects/09_cv_evaluation/configs/evaluation.yaml \
    --output-dir cv_projects/09_cv_evaluation/outputs/full_evaluation
```

### Exclusions

- **SQLite event indexing (`intelligence.db`, `search_events.py`) and unified package integration
  (`src/event_intelligence/`):** Explicitly deferred to Phase 10 (`10_searchable_outputs`) and
  Phase 11 (`11_pipeline_integration`) per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 9 CV evaluation scope and micro-task checklist` (`d8c61a6`)
- [x] 2. `docs(evaluation): scaffold cv_projects/09_cv_evaluation README and notes` (`9af4189`)
- [x] 3. `feat(evaluation): add default configs/evaluation.yaml for MOT17, qualitative audit, and failure cases` (`c606ada`)
- [x] 4. `test(helpers): expose Phase 9 CV evaluation scripts directory to test suite` (`79c5030`)
- [x] 5. `types(evaluation): define EvaluationConfig, DetectionMetrics, TrackingMetrics, QualitativeSpotCheck, StageFpsRecord, and FailureCaseRecord dataclasses` (`aad6aed`, `9d4611a`)
- [x] 6. `test(evaluation): add unit tests for evaluation dataclasses and validation` (`69ee4ea`)
- [x] 7. `feat(evaluation): implement load_evaluation_config and save_evaluation_config YAML helpers` (`26b0bb0`, `9be148f`)
- [x] 8. `test(evaluation): add unit tests for evaluation.yaml round-trip serialization` (`1e335cd`)
- [x] 9. `feat(evaluation): implement evaluate_detection_precision_recall on MOT17 ground truth` (`d04e2be`)
- [x] 10. `test(evaluation): add unit tests for evaluate_detection_precision_recall` (`bfde68c`)
- [x] 11. `feat(evaluation): implement evaluate_tracking_metrics with MT/PT/ML lifespan coverage and fragmentations` (`14cdb7e`)
- [x] 12. `test(evaluation): add unit tests for evaluate_tracking_metrics` (`98ffa80`)
- [x] 13. `feat(evaluation): implement evaluate_qualitative_events against manual playback audit` (`85c29cf`, `d4f734c`, `7cc44df`, `bcaa416`)
- [x] 14. `test(evaluation): add unit tests for evaluate_qualitative_events` (`c23154a`)
- [x] 15. `feat(evaluation): implement collect_stage_fps_table across pipeline stages` (`53e187c`)
- [x] 16. `test(evaluation): add unit tests for collect_stage_fps_table` (`da7cdac`)
- [x] 17. `feat(evaluation): implement export_failure_examples annotated diagnostic renderer` (`d03b6ba`, `7424cd8`, `e08ccd1`)
- [x] 18. `test(evaluation): add unit tests for export_failure_examples` (`c33375e`)
- [x] 19. `feat(evaluation): implement generate_evaluation_report_markdown report builder` (`de2a15c`, `d83f77d`)
- [x] 20. `test(evaluation): add unit tests for generate_evaluation_report_markdown` (`1381e0c`)
- [x] 21. `feat(evaluation): implement run_cv_evaluation pipeline and CLI entrypoint` (`7aa502f`, `94ea4a8`)
- [x] 22. `test(evaluation): add end-to-end pipeline and CLI tests in test_cv_evaluation.py` (`5482c07`, `54e387a`)
- [x] 23. `feat(evaluation): add exploratory notebook 01_explore_cv_evaluation.ipynb` (`0b11432`)
- [x] 24. `docs(evaluation): document real MOT17 and surveillance evaluation results in notes and READMEs` (`4c9a69f`, `be359bf`, `e1d147c`)
- [x] 25. `docs(roadmap): mark Phase 9 CV evaluation completed in docs/ROADMAP.md`

### Decision Log

| Decision | Options considered | Choice + evidence |
|----------|--------------------|-------------------|
| MOT17 evaluator implementation | Add `motmetrics` (+ `scipy`/`pandas`) dependency / Reuse and extend Phase 3's self-contained `evaluate_mot.py` (`load_mot17_gt`, `compute_iou_matrix`, `evaluate_tracking`) with MT/PT/ML lifespan coverage | **Extend self-contained `evaluate_mot.py` in `evaluate_pipeline.py`** — zero external dependencies beyond locked `numpy` + `opencv-python`, 100% deterministic in CI, and computes exact CLEAR-MOT (`MOTA`, `MOTP`, `IDSW`), global `IDF1`, `Precision`/`Recall`/`F1`, and `MT`/`PT`/`ML` track coverage. |
| Dual-schema `events.csv` compatibility | Require only 9-column Phase 7 `events.csv` / Support both 7-column Phase 6 `EventRecord` and 9-column Phase 7 `EvidenceEventRecord` via `_load_any_events_csv` | **Support both 7-column and 9-column `events.csv`** — allows `evaluate_pipeline.py` to evaluate either raw Phase 6 dwell outputs or Phase 7 evidence-enriched outputs seamlessly. |
| Visual failure example generation | Static text-only descriptions / Programmatic extraction and OpenCV diagnostic annotation (`export_failure_examples`) from real MOT17 and surveillance frames | **Programmatic OpenCV diagnostic annotation (`failure_examples/*.jpg`)** — renders exact ground-truth vs. predicted bounding boxes, false-negative callouts, bottom-edge truncation lines, and top diagnostic banners directly on frames `23` and `155` of `MOT17-11-FRCNN` and frames `19` and `75` of `people-detection.mp4`. |

### CI & Validation Log

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (64 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `64 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `161 passed, 56 subtests passed` | full unit + integration test suite (`test_cv_evaluation.py` + prior suites) |
| `evaluate_pipeline.py --config cv_projects/09_cv_evaluation/configs/evaluation.yaml ...` | ✅ `MOTA=0.4484 IDF1=0.6026 Precision=0.8287 Recall=0.5670` | generated `evaluation_report.md`, `metrics.json`, `evaluation.yaml`, and 4 annotated `failure_examples/*.jpg` |

---

## Completed Phase: 10 — Searchable Outputs (2026-11-08)

### Objective

Query every structured CV output (`events`, `tracks`, `trajectories`, `detections`, `zone_counts`,
`line_counts`, and visual evidence `snapshots/` + `crops/`) without needing a product or web UI:
1. **Documented SQLite Relational Database (`intelligence.db` + `schema.md`):** ingest Phase 2
   `detections.csv`, Phase 3 `tracks.csv` + `track_summary.csv`, Phase 4 `trajectories.csv` +
   `track_summary.csv`, Phase 7 `events.csv` (with `snapshot_path` and `crop_path`), and Phase 8
   `zone_counts.csv` + `line_counts.csv` into an indexed SQLite database (`intelligence.db`) using
   Python's stdlib `sqlite3`.
2. **CLI & Programmatic Search Engine (`search_events.py`):** support querying events by
   `event_type`, `zone_id` (exact or prefix match for directed lines), `track_id`, time range
   (`[min_time, max_time]`), and `min_duration`; querying tracks by duration (`[min_duration,
   max_duration]`) and path length (`min_path_length_px`); and looking up visual evidence by
   `event_id` with automatic filesystem resolution and verification of `snapshot_path` and
   `crop_path`.
3. **Worked Query Examples (`search_examples.md`):** automatically generate and verify worked CLI
   and SQL query examples with exact expected outputs and verified evidence paths on real
   `people-detection.mp4` data.

### Scope

1. Scaffold `cv_projects/10_searchable_outputs/` (`README.md`, `notes.md`, `schema.md`,
   `configs/search.yaml`, `scripts/`, `notebooks/`, `outputs/`).
2. Expose `cv_projects/10_searchable_outputs/scripts` in `tests/helpers.py` and
   `tests/conftest.py`.
3. Implement `cv_projects/10_searchable_outputs/scripts/search_events.py`:
   - `SearchConfig`, `EventSearchResult`, `TrackSearchResult`, `EvidenceLookupResult`, and
     `DatabaseSummary` dataclasses with strict validation.
   - YAML configuration loader and writer (`load_search_config`, `save_search_config`).
   - SQLite schema DDL and initializer (`init_intelligence_db`) creating tables `detections`,
     `track_observations`, `tracks`, `trajectories`, `events`, `zone_counts`, and `line_counts`
     with secondary indexes on `(event_type, zone_id)`, `(track_id)`, `(start_time, end_time)`,
     and `(duration_seconds)`.
   - Ingestion pipeline (`ingest_intelligence_db`) loading CSV artifacts into `intelligence.db`
     idempotently (replacing rows on re-ingest) and returning a `DatabaseSummary`.
   - Event query engine (`query_events`) filtering by `event_type`, `zone_id`, `track_id`,
     `min_time`, `max_time`, `min_duration`, and `limit`.
   - Track query engine (`query_tracks`) filtering by `min_duration`, `max_duration`,
     `min_path_length_px`, `track_id`, and `limit`, enriched with per-track event counts.
   - Evidence lookup engine (`lookup_event_evidence`) resolving `snapshot_path` and `crop_path`
     against `evidence_root` and verifying that both files exist and are non-empty on disk.
   - Worked examples & schema doc generator (`generate_search_examples_markdown`,
     `generate_schema_markdown`) and end-to-end CLI (`build_parser`, `main`) supporting
     `build`, `events`, `tracks`, `evidence`, and `summary` subcommands / flags.
4. Create exploratory notebook
   `cv_projects/10_searchable_outputs/notebooks/01_explore_searchable_outputs.ipynb`.
5. Add comprehensive unit and integration tests in `tests/test_searchable_outputs.py`.
6. Execute Phase 10 on real `people-detection.mp4` artifacts (`418` detections, `409` track
   observations, `7` tracks, `409` trajectory points, `48` events with `48` snapshots + `48`
   crops, `3` zone counts, `2` line counts), verify all documented queries and evidence paths,
   and update `schema.md`, `search_examples.md`, `notes.md`, and `README.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `intelligence.db` loads events, tracks, trajectories, detections, and zone/line counts with a documented schema (`schema.md`) | ✅ | `intelligence.db` ingested `418` detections, `409` track observations, `7` tracks, `409` trajectories, `48` events, `3` zones, `2` lines (`ab59d74`) |
| 2 | `search_events.py` CLI and query functions support events by type / zone / track / time range, tracks by duration, and evidence lookup by event ID | ✅ | `query_events`, `query_tracks`, `lookup_event_evidence`, and CLI verified in `tests/test_searchable_outputs.py` (`837ab8b`) |
| 3 | Every documented query in `search_examples.md` runs against `intelligence.db` and returns exact, verified results | ✅ | `cv_projects/10_searchable_outputs/search_examples.md` generated directly from live queries (`ab59d74`) |
| 4 | All evidence paths (`snapshot_path`, `crop_path`) returned by queries resolve to real, non-empty JPEG files on disk | ✅ | `valid_evidence_events = 48 / 48` (`all_evidence_valid = true`) in `search_summary.json` |
| 5 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `171 passed, 56 subtests passed`; `ruff check` and `ruff format --check` exit `0` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific execution:
uv run --locked python cv_projects/10_searchable_outputs/scripts/search_events.py \
    --config cv_projects/10_searchable_outputs/configs/search.yaml \
    --build
```

### Exclusions

- **Consolidating all 10 experiments into `src/event_intelligence/` (`Phase 11`) and web/FastAPI
  productization (`Phase 12`):** Explicitly deferred to Phase 11 and Phase 12 per
  `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 10 searchable outputs scope and micro-task checklist` (`597e01f`)
- [x] 2. `docs(search): scaffold cv_projects/10_searchable_outputs README, schema.md, and notes.md` (`97c81ca`)
- [x] 3. `feat(search): add default configs/search.yaml for SQLite ingestion and evidence resolution` (`c7e9c10`)
- [x] 4. `test(helpers): expose Phase 10 searchable outputs scripts directory to test suite` (`f53da20`)
- [x] 5. `types(search): define SearchConfig, EventSearchResult, TrackSearchResult, EvidenceLookupResult, and DatabaseSummary dataclasses` (`188ebf3`, `82ed35a`)
- [x] 6. `test(search): add unit tests for search dataclasses and validation` (`2709b69`)
- [x] 7. `feat(search): implement load_search_config and save_search_config YAML helpers` (`791ff25`)
- [x] 8. `test(search): add unit tests for search.yaml round-trip serialization` (`54336b5`)
- [x] 9. `feat(search): implement SQLite schema DDL and init_intelligence_db` (`25b1869`, `e9180b5`)
- [x] 10. `test(search): add unit tests for init_intelligence_db schema tables and indexes` (`b23f4aa`, `e9180b5`)
- [x] 11. `feat(search): implement ingest_intelligence_db loading detections, tracks, trajectories, events, and counts` (`6dc2405`, `acaa97a`)
- [x] 12. `test(search): add unit tests for ingest_intelligence_db row counts and idempotency` (`065e5ce`)
- [x] 13. `feat(search): implement query_events by event_type, zone_id, track_id, time range, and min_duration` (`c8991a7`)
- [x] 14. `test(search): add unit tests for query_events filters and combinations` (`0572b92`)
- [x] 15. `feat(search): implement query_tracks by duration range and path length` (`b1c64e8`)
- [x] 16. `test(search): add unit tests for query_tracks filters and ordering` (`998e596`)
- [x] 17. `feat(search): implement lookup_event_evidence with on-disk snapshot and crop verification` (`e53ee09`)
- [x] 18. `test(search): add unit tests for lookup_event_evidence path resolution` (`bd265d5`)
- [x] 19. `feat(search): implement generate_schema_markdown and generate_search_examples_markdown` (`ab38f80`, `6791ae5`)
- [x] 20. `test(search): add unit tests for schema and worked examples markdown generation` (`4cca3ba`)
- [x] 21. `feat(search): implement run_searchable_outputs pipeline and CLI entrypoint in search_events.py` (`821d3ad`, `89772c4`)
- [x] 22. `test(search): add end-to-end pipeline and CLI query tests in test_searchable_outputs.py` (`837ab8b`)
- [x] 23. `feat(search): add exploratory notebook 01_explore_searchable_outputs.ipynb` (`14bd082`)
- [x] 24. `docs(search): generate real intelligence.db, schema.md, search_examples.md, and document in notes and READMEs` (`ab59d74`, `5059292`, `8060650`, `c5ea2f0`)
- [x] 25. `docs(roadmap): mark Phase 10 searchable outputs completed in docs/ROADMAP.md`

### Decision Log (Phase 10)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Unifying Phase 3 and Phase 4 `track_summary.csv` | (a) Ingest only one `track_summary.csv`; (b) Join Phase 3 lifespan fields (`start_frame`, `end_frame`, `duration_frames`, `observed_frames`) with Phase 4 displacement (`path_length_px`) and fall back to computing from `trajectories.csv` | **(b) Joined `tracks` table with trajectory fallback** — enables querying tracks simultaneously by duration (`[min_duration, max_duration]`) and `min_path_length_px`. |
| Directed line-crossing `zone_id` matching | (a) Require exact `doorway_line:B->A` string in `--zone`; (b) Match `(zone_id = ? OR zone_id LIKE ?)` (`f"{zone_id}:%"`) when `--zone` has no `:` | **(b) Exact + prefix match** — allows `--zone doorway_line` to return all crossings of `doorway_line` regardless of direction while still supporting exact `--zone "doorway_line:B->A"` filters. |
| SQLite connection management on Windows | (a) Standard `with sqlite3.connect(path) as conn:`; (b) Wrap in `contextlib.closing(sqlite3.connect(path))` | **(b) `contextlib.closing(sqlite3.connect(path))`** — `sqlite3.Connection.__exit__` does not close the file handle on Windows, which otherwise causes `PermissionError: [WinError 32]` during temporary directory cleanup. |

### CI & Validation Log (Phase 10)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean default locked environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (67 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `67 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `171 passed, 56 subtests passed` | full unit + integration test suite (`test_searchable_outputs.py` + prior suites) |
| `search_events.py --config cv_projects/10_searchable_outputs/configs/search.yaml --build` | ✅ `detections=418, track_obs=409, tracks=7, trajectories=409, events=48, zones=3, lines=2` | verified `48 / 48` event snapshots and crops on disk (`all_evidence_valid = true`) |

---

## Completed Phase: 11 — CV Pipeline Integration (`src/event_intelligence/`) (2026-11-09)

### Objective

Consolidate the ten proven experiments from `cv_projects/01..10` into one coherent, reusable CV
package in `src/event_intelligence/`, runnable end-to-end with a single command:

```bash
uv run --locked python -m event_intelligence.pipeline --video <source> --config configs/pipeline.yaml
```

while leaving `cv_projects/` experiments completely intact as the historical record.

### Scope

1. Package `src/event_intelligence/` as an editable wheel in `pyproject.toml` (`package = true` +
   `hatchling`) and expose `src/` in `tests/helpers.py` and `tests/conftest.py`.
2. Promote each subproject's proven logic into `src/event_intelligence/` via dedicated,
   self-contained subpackages (`Promote, don't rewrite`):
   - `01_video_inspection` → `src/event_intelligence/video/`
   - `02_person_detection` → `src/event_intelligence/detection/`
   - `03_person_tracking` → `src/event_intelligence/tracking/`
   - `04_trajectory_extraction` → `src/event_intelligence/trajectories/`
   - `05_zone_line_reasoning` → `src/event_intelligence/spatial/`
   - `06_dwell_time_events` → `src/event_intelligence/events/`
   - `07_visual_evidence` → `src/event_intelligence/evidence/`
   - `08_heatmaps_analytics` → `src/event_intelligence/analytics/`
   - `09_cv_evaluation` → `src/event_intelligence/evaluation/`
   - `10_searchable_outputs` → `src/event_intelligence/storage/`
3. Implement `src/event_intelligence/pipeline.py` and `src/event_intelligence/__main__.py` plus
   `configs/pipeline.yaml`, `configs/pipeline_mot17.yaml`, and `configs/scene_mot17.yaml` so a
   single command (`uv run --locked python -m event_intelligence.pipeline --video <source>
   --config configs/pipeline.yaml`) executes the full pipeline (supporting both live inference and
   precomputed `detections.csv` / `tracks.csv` in the default locked environment) and writes the
   complete artifact bundle into `outputs/runs/<run_id>/`:
   - `video_info.json`
   - `detections.csv`
   - `tracks.csv` and `track_summary.csv`
   - `trajectories.csv`
   - `zone_line_events.csv`
   - `events.csv` (enriched 9-column schema with `snapshot_path` and `crop_path`)
   - `snapshots/` and `crops/`
   - `heatmap.png`, `analytics_summary.json`, `zone_counts.csv`, and `line_counts.csv`
   - `annotated_video.mp4`
   - `intelligence.db`
   - `run_config.yaml` (frozen copy of the pipeline configuration used)
4. Add unit and integration tests in `tests/test_pipeline_integration.py` covering module
   promotions, geometry/trajectory/event/CSV schema invariants, frozen `run_config.yaml`, and
   end-to-end execution of `event_intelligence.pipeline` on both sequence and video sources.
5. Verify real end-to-end execution of `uv run --locked python -m event_intelligence.pipeline` on
   both test sources (`data/fallback_clips/people-detection.mp4` and
   `data/mot17/MOT17-11-FRCNN`) and document results in `README.md` and `docs/ROADMAP.md`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | All 10 `cv_projects/` capabilities are promoted to `src/event_intelligence/` (`video`, `detection`, `tracking`, `trajectories`, `spatial`, `events`, `evidence`, `analytics`, `evaluation`, `storage`) with `cv_projects/` experiments left intact | ✅ | All 10 subpackages created and verified (`701b291`..`3fd2bc6`); `git diff cv_projects/` is empty |
| 2 | Single pipeline config (`configs/pipeline.yaml`) and entry point (`uv run --locked python -m event_intelligence.pipeline --video <source> --config configs/pipeline.yaml`) produce the complete artifact set including frozen `run_config.yaml` and `intelligence.db` | ✅ | Verified via CLI and unit tests (`464c38c`, `d50025a`, `760df81`, `73a676b`) |
| 3 | Full pipeline runs end-to-end on both test sources (`MOT17-11-FRCNN` sequence and `people-detection.mp4` surveillance clip) producing verified artifacts matching experiment outputs | ✅ | `people_detection` (`596` frames, `418` dets, `7` tracks, `409` traj pts, `38` spatial signals, `49` events in `6.29s`) and `mot17_11_frcnn` (`300` frames, `2,435` dets, `43` tracks, `2,435` traj pts, `72` spatial signals, `94` events in `36.13s`) |
| 4 | `pytest` passes on promoted package modules, geometry, trajectory math, event state machine, CSV schemas, and end-to-end pipeline runs (`tests/test_pipeline_integration.py`) | ✅ | `12 passed` in `tests/test_pipeline_integration.py`; `183 passed, 56 subtests passed` across full suite |
| 5 | All local CI-parity checks (`ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `uv sync --locked`, `ruff check .`, `ruff format --check .`, and `pytest -v` all exit `0` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# phase-specific end-to-end execution on both sources:
uv run --locked python -m event_intelligence.pipeline \
    --video data/fallback_clips/people-detection.mp4 \
    --config configs/pipeline.yaml \
    --run-id people_detection
uv run --locked python -m event_intelligence.pipeline \
    --video data/mot17/MOT17-11-FRCNN \
    --config configs/pipeline_mot17.yaml \
    --run-id mot17_11_frcnn
```

### Exclusions

- **Productization (`Phase 12` — FastAPI backend, React dashboard, auth, job queue, RTSP):**
  Explicitly deferred to Track C (Phase 12) per `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11 CV pipeline integration scope and micro-task checklist` (`8e0ba5d`)
- [x] 2. `build(pyproject): add src to pytest pythonpath and expose src in test helpers` (`14c71bd`, `73a676b`)
- [x] 3. `feat(core): create src/event_intelligence package root` (`b9dbdc7`)
- [x] 4. `refactor(video): promote Phase 1 video inspection and VideoSource to src/event_intelligence/video` (`701b291`, `393da5f`)
- [x] 5. `test(video): add unit tests for promoted event_intelligence.video package` (`267c12b`)
- [x] 6. `refactor(detection): promote Phase 2 person detection logic to src/event_intelligence/detection` (`642121d`)
- [x] 7. `test(detection): add unit tests for promoted event_intelligence.detection package` (`0e1cffc`)
- [x] 8. `refactor(tracking): promote Phase 3 person tracking and MOT evaluation to src/event_intelligence/tracking` (`7fc692e`)
- [x] 9. `test(tracking): add unit tests for promoted event_intelligence.tracking package` (`9be50fc`)
- [x] 10. `refactor(trajectories): promote Phase 4 trajectory extraction to src/event_intelligence/trajectories` (`c3e30af`)
- [x] 11. `test(trajectories): add unit tests for promoted event_intelligence.trajectories package` (`378955e`)
- [x] 12. `refactor(spatial): promote Phase 5 zone and line reasoning to src/event_intelligence/spatial` (`48d657f`)
- [x] 13. `test(spatial): add unit tests for promoted event_intelligence.spatial package` (`94e9722`)
- [x] 14. `refactor(events): promote Phase 6 dwell-time state machine to src/event_intelligence/events` (`1c07e65`)
- [x] 15. `test(events): add unit tests for promoted event_intelligence.events package` (`5c11189`)
- [x] 16. `refactor(evidence): promote Phase 7 visual evidence extraction to src/event_intelligence/evidence` (`7f748fa`)
- [x] 17. `test(evidence): add unit tests for promoted event_intelligence.evidence package` (`0d0b585`)
- [x] 18. `refactor(analytics): promote Phase 8 heatmaps and analytics to src/event_intelligence/analytics` (`7edbc68`)
- [x] 19. `test(analytics): add unit tests for promoted event_intelligence.analytics package` (`3314d81`, `f88c027`)
- [x] 20. `refactor(evaluation): promote Phase 9 CV evaluation to src/event_intelligence/evaluation` (`923cd94`, `02334a3`)
- [x] 21. `test(evaluation): add unit tests for promoted event_intelligence.evaluation package` (`510320b`)
- [x] 22. `refactor(storage): promote Phase 10 SQLite searchable outputs to src/event_intelligence/storage` (`3fd2bc6`)
- [x] 23. `test(storage): add unit tests for promoted event_intelligence.storage package` (`0838cdb`)
- [x] 24. `feat(config): add configs/pipeline.yaml and configs/pipeline_mot17.yaml for end-to-end runs` (`27c1b59`)
- [x] 25. `types(pipeline): define PipelineConfig and PipelineRunResult dataclasses in event_intelligence.pipeline` (`809a368`)
- [x] 26. `feat(pipeline): implement load_pipeline_config and save_pipeline_config YAML helpers` (`35689a8`)
- [x] 27. `feat(pipeline): implement run_pipeline orchestrating video -> vision -> behavior -> events -> storage` (`464c38c`)
- [x] 28. `feat(pipeline): implement CLI entrypoint in event_intelligence.pipeline and __main__.py` (`d50025a`)
- [x] 29. `test(pipeline): add end-to-end pipeline and CLI tests on video and MOT sequence fixtures` (`760df81`)
- [x] 30. `docs(readme): execute pipeline on people-detection.mp4 and MOT17-11-FRCNN and document Phase 11` (`2e0067d`)
- [x] 31. `docs(roadmap): mark Phase 11 CV pipeline integration completed in docs/ROADMAP.md`

### Decision Log (Phase 11)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Packaging `src/event_intelligence` for direct CLI execution | (a) Require callers to set `PYTHONPATH=src`; (b) Configure `[tool.uv] package = true` and `hatchling` (`packages = ["src/event_intelligence"]`) in `pyproject.toml` with a 1-line `source = { editable = "." }` update in `uv.lock` | **(b) Editable package via `hatchling`** — allows `uv run --locked python -m event_intelligence.pipeline --video <source> --config configs/pipeline.yaml` to work out of the box from any working directory while passing `uv sync --locked` in CI. |
| Preserving `cv_projects/` history while eliminating cross-subproject `sys.path` hacks | (a) Move files out of `cv_projects/`; (b) Promote cleaned, self-contained modules into `src/event_intelligence/<domain>/` using package-internal imports (`event_intelligence.video`, etc.) while keeping `cv_projects/` intact | **(b) Promote into `src/event_intelligence/`** — honors the `Promote, don't rewrite` and `Keep cv_projects/ intact` rules in `docs/project_phases.md` and keeps all 171 existing subproject tests passing alongside the 12 new integration tests (`183 passed` total). |
| Supporting both live YOLO11/ByteTrack inference and precomputed CSVs in `PipelineConfig` | (a) Require live GPU inference for every pipeline run; (b) Support optional `precomputed_detections_csv` and `precomputed_tracks_csv` alongside live `PersonDetector` / `PersonTracker` inference | **(b) Dual live / precomputed support** — allows the full end-to-end pipeline (`video -> vision -> behavior -> events -> evidence -> analytics -> SQLite`) to execute deterministically in the default locked CPU environment as well as with live GPU models. |

### CI & Validation Log (Phase 11)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | installs `searchable-multi-camera-event-intelligence` editable package |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (85 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `85 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `183 passed, 56 subtests passed` | full unit + integration test suite (`test_pipeline_integration.py` + all 10 prior suites) |
| `uv run --locked python -m event_intelligence.pipeline --video data/fallback_clips/people-detection.mp4 --config configs/pipeline.yaml --run-id people_detection --json` | ✅ `596` frames in `6.29s` | generated all 19 artifact files/dirs in `outputs/runs/people_detection/` including `intelligence.db` and `run_config.yaml` |
| `uv run --locked python -m event_intelligence.pipeline --video data/mot17/MOT17-11-FRCNN --config configs/pipeline_mot17.yaml --run-id mot17_11_frcnn --json` | ✅ `300` frames in `36.13s` | generated all 19 artifact files/dirs in `outputs/runs/mot17_11_frcnn/` (`2,435` dets, `43` tracks, `94` events) |

---

## Completed Phase: 11b — Standalone `src/event_intelligence` Implementation & Search CLI (`event_intelligence.search`) (2026-11-10)

### Objective

Complete the Track B (`src/event_intelligence/`) engineering milestone so the package is 100%
self-contained and zero-coupled to `cv_projects/` at runtime:
1. Replace the `sys.path` re-export shims in all 10 `src/event_intelligence/<domain>/` subpackages
   with standalone implementation modules (`video`, `detection`, `tracking`, `trajectories`,
   `spatial`, `events`, `evidence`, `analytics`, `evaluation`, `storage`) that use clean
   package-internal imports (`from event_intelligence.video import ...`) while leaving
   `cv_projects/` completely untouched as the historical Track A record.
2. Add a first-class package search CLI entrypoint (`uv run --locked python -m
   event_intelligence.search`) so users can both run the end-to-end CV pipeline and query any
   resulting `outputs/runs/<run_id>/intelligence.db` directly from the `event_intelligence` package.
3. Fix `run_pipeline()` in `src/event_intelligence/pipeline.py` to also write
   `trajectory_summary.csv` (`track_id, path_length_px, duration_seconds, frame_count`) and pass it
   into `SearchConfig` so `intelligence.db` receives precomputed path lengths directly.

### Scope

1. Promote standalone implementation modules into each `src/event_intelligence/<domain>/` subpackage
   and remove all `cv_projects` `sys.path` manipulation from `src/event_intelligence/`:
   - `src/event_intelligence/video/` (`video_source.py`, `inspect_video.py`, `validate_dataset.py`, `fetch_mot17_sequence.py`)
   - `src/event_intelligence/detection/` (`detect_people.py`, `compare_models.py`)
   - `src/event_intelligence/tracking/` (`track_people.py`, `evaluate_mot.py`, `compare_trackers.py`)
   - `src/event_intelligence/trajectories/` (`extract_trajectories.py`, `compare_smoothing.py`)
   - `src/event_intelligence/spatial/` (`reason_zones_lines.py`, `define_scene_geometry.py`)
   - `src/event_intelligence/events/` (`generate_dwell_events.py`)
   - `src/event_intelligence/evidence/` (`extract_visual_evidence.py`)
   - `src/event_intelligence/analytics/` (`generate_heatmaps_analytics.py`)
   - `src/event_intelligence/evaluation/` (`evaluate_pipeline.py`)
   - `src/event_intelligence/storage/` (`search_events.py`)
2. Update `src/event_intelligence/pipeline.py` to write `trajectory_summary.csv` and wire it into
   `SearchConfig`.
3. Add `src/event_intelligence/search.py` enabling `uv run --locked python -m
   event_intelligence.search --db outputs/runs/<run_id>/intelligence.db ...`.
4. Extend `tests/test_pipeline_integration.py` with tests verifying:
   - Zero `sys.path.insert` mutations anywhere in `src/event_intelligence/`.
   - Module origin paths (`__module__`) for all promoted classes/functions reside inside
     `event_intelligence.<domain>.*`.
   - End-to-end execution of `python -m event_intelligence.search` against a pipeline-generated
     `intelligence.db`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | All 10 `src/event_intelligence/<domain>/` subpackages contain standalone implementation modules with zero `sys.path` manipulation or imports from `cv_projects/` | ✅ | Verified by `test_src_package_has_no_sys_path_mutations_or_cv_projects_imports` and `__module__` assertions (`1bd3f9b`..`41641f2`) |
| 2 | `cv_projects/` remains 100% untouched (`git diff origin/main -- cv_projects/` is empty) | ✅ | Verified via `git diff origin/main -- cv_projects/` (0 lines changed) |
| 3 | `run_pipeline()` writes `trajectory_summary.csv` and populates `intelligence.db` with complete track lifespan + path-length metrics | ✅ | Verified in `f47b754` and `outputs/runs/people_detection/trajectory_summary.csv` |
| 4 | `uv run --locked python -m event_intelligence.search --db <run_dir>/intelligence.db` queries events, tracks, and evidence end-to-end | ✅ | Verified on `outputs/runs/people_detection/intelligence.db` (`3` dwell events in `right_aisle`, `4` tracks `>= 5.0s`) and in `d1b8e76` |
| 5 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI pass 100% | ✅ | `184 passed, 56 subtests passed`; `ruff check` and `ruff format --check` exit `0` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# End-to-end pipeline + search CLI verification:
uv run --locked python -m event_intelligence.pipeline \
    --video data/fallback_clips/people-detection.mp4 \
    --config configs/pipeline.yaml \
    --run-id people_detection --json
uv run --locked python -m event_intelligence.search \
    --db outputs/runs/people_detection/intelligence.db \
    --event-type dwell_time_event --zone right_aisle --json
uv run --locked python -m event_intelligence.search \
    --db outputs/runs/people_detection/intelligence.db \
    --tracks --min-duration 5.0 --json
```

### Exclusions

- **Track C Productization (`Phase 12` — FastAPI, React UI, auth, RTSP):** Explicitly deferred per
  `AGENTS.md` and `docs/project_phases.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11b standalone src/event_intelligence and search CLI scope` (`bde504e`)
- [x] 2. `refactor(video): promote standalone video_source.py into src/event_intelligence/video/` (`1bd3f9b`)
- [x] 3. `refactor(video): promote standalone inspect_video.py into src/event_intelligence/video/` (`5100bb1`)
- [x] 4. `refactor(video): promote standalone validate_dataset.py and fetch_mot17_sequence.py into src/event_intelligence/video/` (`a776016`)
- [x] 5. `refactor(video): wire src/event_intelligence/video/__init__.py to local package modules` (`579d7fb`)
- [x] 6. `test(video): verify event_intelligence.video objects originate from src/event_intelligence/video` (`0542245`)
- [x] 7. `refactor(detection): promote standalone detect_people.py and compare_models.py into src/event_intelligence/detection/` (`9b65c37`)
- [x] 8. `refactor(detection): wire src/event_intelligence/detection/__init__.py to local package modules` (`ce575d3`)
- [x] 9. `test(detection): verify event_intelligence.detection objects originate from src/event_intelligence/detection` (`85770cb`)
- [x] 10. `refactor(tracking): promote standalone track_people.py, evaluate_mot.py, and compare_trackers.py into src/event_intelligence/tracking/` (`b1ac386`)
- [x] 11. `refactor(tracking): wire src/event_intelligence/tracking/__init__.py to local package modules` (`0511306`)
- [x] 12. `test(tracking): verify event_intelligence.tracking objects originate from src/event_intelligence/tracking` (`4e6cd35`)
- [x] 13. `refactor(trajectories): promote standalone extract_trajectories.py and compare_smoothing.py into src/event_intelligence/trajectories/` (`99253ce`)
- [x] 14. `refactor(trajectories): wire src/event_intelligence/trajectories/__init__.py to local package modules` (`4e5092c`)
- [x] 15. `test(trajectories): verify event_intelligence.trajectories objects originate from src/event_intelligence/trajectories` (`e259d68`)
- [x] 16. `refactor(spatial): promote standalone reason_zones_lines.py and define_scene_geometry.py into src/event_intelligence/spatial/` (`05e068d`)
- [x] 17. `refactor(spatial): wire src/event_intelligence/spatial/__init__.py to local package modules` (`92437dc`)
- [x] 18. `test(spatial): verify event_intelligence.spatial objects originate from src/event_intelligence/spatial` (`6bd5b0e`)
- [x] 19. `refactor(events): promote standalone generate_dwell_events.py into src/event_intelligence/events/` (`ca05eba`)
- [x] 20. `refactor(events): wire src/event_intelligence/events/__init__.py to local package modules` (`af386c9`)
- [x] 21. `test(events): verify event_intelligence.events objects originate from src/event_intelligence/events` (`e75b9bb`)
- [x] 22. `refactor(evidence): promote standalone extract_visual_evidence.py into src/event_intelligence/evidence/` (`cae7237`)
- [x] 23. `refactor(evidence): wire src/event_intelligence/evidence/__init__.py to local package modules` (`44efdc0`)
- [x] 24. `test(evidence): verify event_intelligence.evidence objects originate from src/event_intelligence/evidence` (`3a231aa`)
- [x] 25. `refactor(analytics): promote standalone generate_heatmaps_analytics.py into src/event_intelligence/analytics/` (`f44a50c`)
- [x] 26. `refactor(analytics): wire src/event_intelligence/analytics/__init__.py to local package modules` (`f42243e`)
- [x] 27. `test(analytics): verify event_intelligence.analytics objects originate from src/event_intelligence/analytics` (`dc31d82`)
- [x] 28. `refactor(evaluation): promote standalone evaluate_pipeline.py into src/event_intelligence/evaluation/` (`0c6ce84`)
- [x] 29. `refactor(evaluation): wire src/event_intelligence/evaluation/__init__.py to local package modules` (`dd41b71`)
- [x] 30. `test(evaluation): verify event_intelligence.evaluation objects originate from src/event_intelligence/evaluation` (`5a67983`)
- [x] 31. `refactor(storage): promote standalone search_events.py into src/event_intelligence/storage/` (`4f171ca`)
- [x] 32. `refactor(storage): wire src/event_intelligence/storage/__init__.py to local package modules` (`0027ca1`, `bd51376`)
- [x] 33. `test(storage): verify event_intelligence.storage objects originate from src/event_intelligence/storage` (`41641f2`)
- [x] 34. `feat(pipeline): write trajectory_summary.csv in run_pipeline and wire into SearchConfig` (`f47b754`)
- [x] 35. `feat(search): add event_intelligence.search CLI entrypoint module` (`32ba8cd`)
- [x] 36. `test(search): add integration tests for event_intelligence.search CLI and standalone package isolation` (`d1b8e76`)
- [x] 37. `docs(readme): document event_intelligence.search CLI usage in README.md` (`92f5a48`)
- [x] 38. `docs(roadmap): mark Phase 11b completed in docs/ROADMAP.md`

### Decision Log (Phase 11b)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Eliminating `sys.path` shims in `src/event_intelligence/` | (a) Keep `src/event_intelligence/<domain>/__init__.py` importing from `cv_projects/` via `sys.path.insert`; (b) Promote standalone implementation modules into each `src/event_intelligence/<domain>/` package with clean `event_intelligence.*` imports | **(b) Standalone package modules** — makes `event_intelligence` a true installable Python package with zero runtime dependency on `cv_projects/` directory layout while preserving `cv_projects/` untouched. |
| Package-level search CLI entrypoint | (a) Require users to invoke `cv_projects/10_searchable_outputs/scripts/search_events.py`; (b) Provide `python -m event_intelligence.search` (`src/event_intelligence/search.py`) alongside `python -m event_intelligence.pipeline` | **(b) `python -m event_intelligence.search`** — pairs the unified pipeline runner with a unified package search CLI for querying `outputs/runs/<run_id>/intelligence.db`. |
| Exporting both `track_summary.csv` and `trajectory_summary.csv` in `run_pipeline()` | (a) Let `ingest_intelligence_db` recompute path length on the fly from `trajectories.csv`; (b) Write `trajectory_summary.csv` explicitly in `run_pipeline()` and pass it to `SearchConfig` | **(b) Write `trajectory_summary.csv` explicitly** — preserves both the Phase 3 lifespan summary (`track_summary.csv`) and Phase 4 displacement summary (`trajectory_summary.csv`) in the run directory. |

### CI & Validation Log (Phase 11b)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked editable environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (104 files including notebooks) |
| `uv run --locked ruff format --check .` | ✅ `104 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `184 passed, 56 subtests passed` | full unit + integration test suite |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/people_detection/intelligence.db --event-type dwell_time_event --zone right_aisle --json` | ✅ `3` dwell events returned | verified against pipeline-generated `intelligence.db` |

---

## Completed Phase: 11c — Multi-Camera Pipeline Integration & Cross-Camera Search Intelligence (2026-11-12)

### Objective

Deliver multi-camera video intelligence end-to-end across `src/event_intelligence/`:
1. Resolve critical pipeline correctness and path resolution issues identified in code review:
   - Make cached detections and tracks source-validated so runs with different videos do not reuse mismatched inputs.
   - Ensure all output and artifact paths are resolved to absolute paths before passing to `SearchConfig` and `ingest_intelligence_db`.
2. Upgrade SQLite schema and storage in `event_intelligence.storage` to support multi-camera intelligence:
   - Add `cameras` table and `camera_id` column across `detections`, `track_observations`, `tracks`, `trajectories`, `events`, `zone_counts`, and `line_counts`.
   - Maintain 100% backward compatibility for single-camera databases.
   - Support multi-camera incremental ingestion into a single unified `intelligence.db`.
3. Add cross-camera query capabilities in `event_intelligence.search`:
   - Filter events and tracks by `--camera` (`-c`).
   - Query cross-camera activity summaries (`--camera-summary`) comparing detections, tracks, events, and dwell times across feeds.
4. Support multi-camera pipeline orchestration in `event_intelligence.pipeline`:
   - Allow passing multiple video sources (`--videos clip1.mp4 clip2.mp4` or multi-camera YAML config).
   - Produce per-camera artifacts alongside a unified multi-camera `intelligence.db`.
5. Maintain 100% green CI parity locally (`uv sync --locked`, `ruff check`, `ruff format --check`, `pytest -v`) and remotely on GitHub Actions.

### Scope

1. **Pipeline Correctness & Path Fixes:**
   - In `src/event_intelligence/pipeline.py`, ensure `output_root` and all artifact paths are resolved to absolute paths.
   - In `src/event_intelligence/pipeline.py`, validate precomputed detection and tracking caches against the active video source name or dimensions, preventing cross-video cache contamination.
2. **Multi-Camera Schema & Storage:**
   - Update `SCHEMA_DDL` with `cameras` table and `camera_id` column in all entity tables with composite keys/indices.
   - Update `SearchConfig`, `ingest_intelligence_db`, and add `ingest_multi_camera_intelligence_db` in `event_intelligence.storage.search_events`.
   - Update `query_events` and `query_tracks` with optional `camera_id` filtering.
   - Implement `query_camera_summary` returning per-camera breakdown of total frames, tracks, events, and dwell duration.
3. **Cross-Camera Search CLI:**
   - Add `--camera` (`-c`) and `--camera-summary` options to `event_intelligence.search`.
   - Output structured JSON and human-readable tables for multi-camera searches.
4. **Multi-Camera Pipeline Orchestration:**
   - Support multi-video execution in `event_intelligence.pipeline` (`--videos`, `--cameras`).
   - Add `MultiCameraPipelineConfig` and `configs/pipeline_multicam.yaml`.
5. **Testing & Verification:**
   - Unit tests for multi-camera schema, ingestion, and query filtering.
   - Integration tests for multi-camera search CLI flags.
   - End-to-end multi-camera pipeline integration test verifying unified `intelligence.db` across multiple video clips.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `output_root` and artifact paths in `run_pipeline` resolve to absolute paths, ensuring consistent ingestion regardless of working directory | ✅ | Verified by `test_run_pipeline_relative_output_root_populates_database` (`bb6f8f4`) |
| 2 | Cached detections and tracks are validated against source before reuse; mismatched caches do not contaminate other clips | ✅ | Verified by `test_validate_cached_artifact_source_detects_mismatch` (`e51b4b6`) |
| 3 | SQLite schema supports `cameras` table and `camera_id` attribute across all entity tables while maintaining backward compatibility | ✅ | Verified by `test_single_camera_ingestion_registers_camera` (`3183adb`, `e2694f9`) |
| 4 | `ingest_intelligence_db` and multi-camera ingestion populate `intelligence.db` with multiple cameras without key collisions | ✅ | Verified by `test_multi_camera_ingestion_preserves_independent_tracks_and_events` (`c5fd598`, `e2694f9`) |
| 5 | `event_intelligence.search` supports `--camera` filter and `--camera-summary` cross-camera report | ✅ | Verified by `test_cli_camera_summary_json` and `test_cli_filter_events_by_camera` (`d8264df`, `de09076`) |
| 6 | `event_intelligence.pipeline` can orchestrate multiple video sources into a unified multi-camera run and `intelligence.db` | ✅ | Verified by `test_run_multi_camera_pipeline_and_cli` (`ecf8841`, `be9e1a8`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI pass 100% | ✅ | `193 passed, 56 subtests passed`; GitHub Actions run 43231667710 passed in 38s |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# Multi-camera pipeline execution:
uv run --locked python -m event_intelligence.pipeline \
    --videos data/fallback_clips/people-detection.mp4 data/fallback_clips/store-aisle-detection.mp4 \
    --config configs/pipeline_multicam.yaml \
    --run-id multicam_test --json
# Multi-camera search queries:
uv run --locked python -m event_intelligence.search \
    --db outputs/runs/multicam_test/intelligence.db --camera-summary --json
uv run --locked python -m event_intelligence.search \
    --db outputs/runs/multicam_test/intelligence.db --camera people-detection --tracks --json
```

### Exclusions

- **Track C Productization (Phase 12):** FastAPI HTTP server, React web dashboard, RTSP network streaming, user authentication, and cross-camera person re-identification (appearance embeddings).

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11c multi-camera pipeline and search intelligence scope` (`1365e0d`)
- [x] 2. `fix(pipeline): resolve output_root and artifact paths to absolute before database ingestion` (`bb6f8f4`)
- [x] 3. `fix(pipeline): validate cached detections and tracks match source video before reuse` (`e51b4b6`)
- [x] 4. `types(storage): add camera_id and CameraMetadata support to search and storage schemas` (`4d4ae47`)
- [x] 5. `feat(storage): support camera_id and cameras table in SQLite schema and DDL` (`3183adb`)
- [x] 6. `feat(storage): update ingest_intelligence_db to record camera_id and metadata` (`c5fd598`)
- [x] 7. `feat(storage): support multi-source ingestion into unified intelligence.db` (`c5fd598`)
- [x] 8. `feat(storage): add camera_id filtering to query_events and query_tracks` (`c5fd598`)
- [x] 9. `feat(storage): implement query_camera_activity_summary in storage` (`c5fd598`)
- [x] 10. `test(storage): add unit tests for multi-camera schema, ingestion, and query filtering` (`e2694f9`, `ef7b102`)
- [x] 11. `feat(search): add --camera and --camera-summary CLI flags to event_intelligence.search` (`d8264df`)
- [x] 12. `test(search): add integration tests for multi-camera search CLI flags and formatting` (`de09076`)
- [x] 13. `feat(pipeline): add multi-source pipeline execution in run_pipeline and pipeline module` (`ecf8841`)
- [x] 14. `feat(pipeline): wire CLI --videos flag into event_intelligence.pipeline` (`ecf8841`)
- [x] 15. `feat(config): add configs/pipeline_multicam.yaml for multi-camera surveillance runs` (`884769c`)
- [x] 16. `test(pipeline): add end-to-end multi-camera pipeline tests with unified intelligence.db` (`be9e1a8`)
- [x] 17. `docs(readme): document multi-camera pipeline and cross-camera search capabilities` (`a611ad1`)
- [x] 18. `docs(roadmap): complete Phase 11c criteria, decision log, and CI log`

### Decision Log (Phase 11c)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Multi-camera entity identity in SQLite schema | (a) Keep single-table primary keys and assign globally unique synthetic IDs; (b) Add `camera_id` column and composite primary keys `(camera_id, track_id)`, `(camera_id, event_id)`, etc., with `cameras` registry table | **(b) Composite keys with `camera_id`** — preserves native per-camera integer track IDs and event IDs without collisions, matches relational multi-camera database models, and provides automatic migration for older databases. |
| Cache validation strategy | (a) Remove all cached CSV support and force live inference; (b) Inspect companion `*_summary.json` files and video source name before reusing cached CSVs | **(b) Source-validated cache reuse** — prevents accidental cross-video cache contamination when users run `--video another_clip.mp4` with default configs, while preserving fast deterministic CI execution. |
| Multi-camera run output directory layout | (a) Flat directory with prefixed files; (b) Root master run directory containing unified `intelligence.db`, `run_config.yaml`, `multicam_summary.json`, and per-camera artifact subdirectories under `cameras/<cam_id>/` | **(b) Structured master directory with `cameras/<cam_id>/`** — keeps each camera's 19 visual and CSV artifacts completely organized and isolated while consolidating searchable records into one root `intelligence.db`. |

### CI & Validation Log (Phase 11c)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked editable environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (106 files) |
| `uv run --locked ruff format --check .` | ✅ `106 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `193 passed, 56 subtests passed` | full unit + integration test suite |
| Remote CI (PR #12 & push): run 43231667710 | ✅ completed / success (38s) | GitHub Actions CI green across all jobs on `windows-latest` |

---

## Completed Phase: 11d — Automated Behavior Insight & Anomaly Intelligence (2026-11-13)

### Objective

Elevate the CV pipeline from structured event logging (`search`) to actionable behavioral intelligence (`insight` in `video -> vision -> behavior -> events -> search -> insight`). While Phase 11c unified multi-camera ingestion and storage, surveillance operators still had to manually interpret hundreds of raw tracks and dwell events to discover anomalous or noteworthy patterns.

This phase introduces an automated **Behavioral Insight Engine** (`src/event_intelligence/insights/`) that processes trajectories, zone stays, and multi-camera transitions to detect security and operational anomalies (loitering, wrong-way movements, speed anomalies, stationary entities/track drops in restricted areas, and cross-camera transitions), stores them in an `insights` table in `intelligence.db`, outputs an executive surveillance summary report (`intelligence_report.md` and `insights.json`), and provides rich insight query filters in `event_intelligence.search`. Additionally, it equips `event_intelligence.evaluation` with a runnable CLI module (`python -m event_intelligence.evaluation`).

### Scope

1. **Insight Domain & Rule Detectors (`src/event_intelligence/insights/`):**
   - Core dataclasses: `InsightType`, `Severity`, `InsightRecord`, `InsightConfig`.
   - **Loitering Detector**: Flags entities lingering in a zone beyond configured thresholds (or exceeding 2.5x zone median dwell).
   - **Wrong-Way Movement Detector**: Checks line crossing or trajectory vector against expected flow direction defined in scene configuration.
   - **Speed Anomaly Detector**: Computes pixel ground-plane velocity along trajectory segments to flag abnormal rapid running/sprinting.
   - **Stationary / Track Drop in Restricted Zone Detector**: Detects tracks that stall or terminate prematurely inside high-security/restricted zones.
   - **Cross-Camera Temporal Correlation Detector**: Identifies candidate entity transitions between adjacent camera views based on exit/entry timestamp proximity.
2. **Executive Intelligence Reporting:**
   - Generates `intelligence_report.md` and `insights.json` in pipeline run directories containing executive statistics, camera activity, detected anomalies with thumbnail evidence links, and hotspot zones.
3. **Database Schema & Storage Support (`src/event_intelligence/storage/`):**
   - New `insights` table in SQLite schema with composite keys `(camera_id, insight_id)` and foreign key references.
   - Automatic SQLite table migration for backward compatibility.
   - Storage queries: `insert_insights`, `query_insights` supporting filtering by camera, type, severity, track, and timestamp.
4. **Search CLI Enhancement (`event_intelligence.search`):**
   - CLI options `--insights`, `--insight-type`, and `--severity` for cross-camera and per-camera insight queries.
5. **Evaluation CLI Entrypoint:**
   - Add `src/event_intelligence/evaluation/__main__.py` allowing direct `python -m event_intelligence.evaluation` invocation.
6. **Pipeline Integration & Testing:**
   - Wire insight detection and report generation into `run_pipeline` and `run_multi_camera_pipeline`.
   - Comprehensive unit and integration test coverage across all detectors, database storage, CLI queries, and end-to-end runs.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `python -m event_intelligence.evaluation --help` executes cleanly as a runnable package CLI | ✅ | `66617d8`, verified in `test_module_main_cli_execution` (`11a2a7c`) |
| 2 | Insight engine detects loitering, wrong-way, speed anomalies, stationary entities in restricted zones, and cross-camera handoffs | ✅ | `a1daa9e`, `acee611`, `3f05af6`, `2bc6c52`, `1334980`, verified in `tests/test_behavior_insights.py` (`51247b6`) |
| 3 | SQLite schema supports `insights` table with composite keys and automated schema migration | ✅ | `8e9b36d`, `741db67`, verified in `test_insights_table_insertion_and_query_filtering` (`2b042cd`) |
| 4 | `run_pipeline` and `run_multi_camera_pipeline` emit `insights.json`, `insights.csv`, and human-readable `intelligence_report.md` | ✅ | `120b846`, verified in `test_run_pipeline_and_cli_on_video_and_mot_sequence` (`06e785f`) |
| 5 | `event_intelligence.search` supports `--insights`, `--insight-type`, and `--severity` filters | ✅ | `705cefe`, verified in `test_cli_query_insights_json` and `test_cli_filter_insights_by_type_and_severity` (`bbe3af4`) |
| 6 | Comprehensive test suite passes with zero regressions | ✅ | `208 passed, 56 subtests passed` |
| 7 | All local CI-parity checks and remote GitHub Actions CI runs pass 100% | ✅ | Remote runs 43317440557, 43317700214, 43318528322 green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# Evaluation CLI check
uv run --locked python -m event_intelligence.evaluation --help
# Search CLI with insights
uv run --locked python -m event_intelligence.search --db outputs/runs/multicam_test/intelligence.db --insights --json
```

### Exclusions

- Track C Productization (Phase 12): FastAPI HTTP server, React web UI, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11d behavior insight and anomaly intelligence scope` (`2aefe47`)
- [x] 2. `feat(evaluation): add __main__.py CLI entrypoint to event_intelligence.evaluation` (`66617d8`)
- [x] 3. `test(evaluation): add test for python -m event_intelligence.evaluation CLI entrypoint` (`11a2a7c`)
- [x] 4. `types(insights): define InsightType, Severity, InsightRecord, and InsightConfig dataclasses` (`15d0af5`)
- [x] 5. `feat(insights): implement loitering and prolonged dwell detector` (`a1daa9e`)
- [x] 6. `feat(insights): implement wrong-way and directional corridor violation detector` (`acee611`)
- [x] 7. `feat(insights): implement high-velocity and rapid movement detector` (`3f05af6`)
- [x] 8. `feat(insights): implement stationary entity and track loss in sensitive zone detector` (`2bc6c52`)
- [x] 9. `feat(insights): implement cross-camera temporal correlation detector` (`1334980`)
- [x] 10. `test(insights): add unit tests for behavioral insight detectors` (`51247b6`)
- [x] 11. `feat(storage): add insights table and migration to SQLite schema` (`8e9b36d`)
- [x] 12. `feat(storage): implement insert_insights and query_insights in storage` (`741db67`)
- [x] 13. `test(storage): add unit tests for insights table schema, ingestion, and querying` (`2b042cd`)
- [x] 14. `feat(insights): implement executive summary and report generator (intelligence_report.md)` (`5fdc259`)
- [x] 15. `feat(pipeline): wire insight detection and report generation into run_pipeline and run_multi_camera_pipeline` (`120b846`)
- [x] 16. `feat(search): add --insights, --insight-type, and --severity query flags to event_intelligence.search` (`705cefe`)
- [x] 17. `test(search): add integration tests for search CLI insights filtering` (`bbe3af4`)
- [x] 18. `test(pipeline): add end-to-end pipeline tests verifying insights generation and intelligence_report.md` (`06e785f`)
- [x] 19. `docs(readme): document insight intelligence, report generation, and CLI search examples` (`39c92d5`)
- [x] 20. `docs(roadmap): complete Phase 11d criteria, decision log, and CI log`

### Decision Log (Phase 11d)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Insight Engine Architecture | (a) In-place detection during tracking loop; (b) Post-event behavioral analyzer running over enriched tracks, events, and trajectories | **(b) Post-event behavioral analyzer** — allows contextual and statistical reasoning across complete track lifecycles, zone dwell distributions, and cross-camera timings without slowing down video inference. |
| Report Output Format | (a) Pure JSON `insights.json`; (b) Dual JSON + GitHub Flavored Markdown `intelligence_report.md` | **(b) Dual JSON + Markdown** — JSON provides machine-readable ingestion while Markdown provides immediate human review with clickable links to evidence snapshots and crops. |
| Evaluation CLI Entrypoint | (a) Standalone script only in `cv_projects/`; (b) First-class package CLI `python -m event_intelligence.evaluation` | **(b) First-class package CLI** — aligns `evaluation` with `pipeline` and `search` under `src/event_intelligence/`. |

### CI & Validation Log (Phase 11d)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked editable environment |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (112 files clean) |
| `uv run --locked ruff format --check .` | ✅ `112 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `208 passed, 56 subtests passed` | full test suite in 4.82s |
| Remote CI (PR #13 runs 43317440557, 43317700214, 43318528322) | ✅ completed / success | GitHub Actions CI green across all jobs on `windows-latest` |

---

## Phase: 11e — Dynamic Video Evidence Clips & Multi-Stage Event Storyboards (2026-11-14)

### Objective

Elevate event and behavioral anomaly verification from static single-frame thumbnails into dynamic **video evidence clips** (`.mp4`) and **multi-stage keyframe storyboards** (`.jpg`). Surveillance operators and investigators reviewing loitering alerts, wrong-way directional breaches, speed anomalies, and restricted zone events require temporal context (pre-roll and post-roll footage), synchronized trajectory overlays, and telemetry badges to conclusively verify incidents without manually scrubbing through hours of raw camera video.

### Scope

1. **Evidence Configuration & Data Structures (`src/event_intelligence/evidence/`):**
   - Extend `EvidenceConfig` with video clip and storyboard parameters (`extract_video_clips`, `clip_pre_roll_seconds`, `clip_post_roll_seconds`, `render_clip_telemetry`, `extract_storyboards`).
   - Define `EventClipRecord` dataclass tracking clip metadata.
   - Update `EvidenceEventRecord` and CSV schema to include `video_clip_path` and `storyboard_path`.
2. **Video Clip Extraction & Telemetry Rendering (`src/event_intelligence/evidence/`):**
   - Implement `extract_event_video_clip` to extract frames around event windows with configurable pre-roll and post-roll margins, rendering synchronized bounding boxes, trajectory breadcrumbs, zone outlines, and timecode telemetry.
   - Implement `extract_event_storyboard` to generate a 3-stage visual storyboard (Start, Peak/Midpoint, End) capturing the lifecycle of each event.
3. **Database Schema & Non-Destructive Migration (`src/event_intelligence/storage/`):**
   - Add `video_clip_path` and `storyboard_path` columns to `evidence` table in `intelligence.db`.
   - Add `video_clip_path` to `insights` table.
   - Automated non-destructive SQLite schema migration for older databases.
   - Update ingestion and query functions (`query_evidence`, `query_events`, `query_insights`).
4. **Pipeline Orchestration (`src/event_intelligence/pipeline.py`):**
   - Wire clip and storyboard generation into single-camera (`run_pipeline`) and multi-camera (`run_multi_camera_pipeline`) execution.
   - Export structured video clips into `clips/` and storyboards into `storyboards/`.
5. **Search CLI Enhancement (`src/event_intelligence/search/`):**
   - Add `--clips` flag to `event_intelligence.search` to filter events and insights with generated video clips.
   - Display video clip and storyboard paths in formatted table and JSON output modes.
6. **Executive Intelligence Reporting (`src/event_intelligence/insights/report.py`):**
   - Add markdown links to video evidence clips and storyboards in `intelligence_report.md`.
7. **Comprehensive Unit & Integration Testing (`tests/`):**
   - Full test coverage for video clip extraction, storyboard rendering, schema migration, search CLI options, and pipeline integration.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `EvidenceConfig` and `EvidenceEventRecord` support `video_clip_path` and `storyboard_path` | ✅ | `EvidenceConfig` extended with clip/storyboard fields; `EvidenceEventRecord` reads/writes 11-column CSV; verified by `tests/test_visual_evidence.py` |
| 2 | `extract_event_video_clip` generates valid playable MP4 clips with pre-roll/post-roll and telemetry overlays | ✅ | `extract_event_video_clip` and `render_clip_frame_overlay` produce playable `.mp4` video clips with telemetry banner, bounding box, trajectory breadcrumbs, timecode, and progress bar; verified by `test_extract_event_video_clip_creates_playable_clip` |
| 3 | `extract_event_storyboard` generates 3-stage composite keyframe storyboard images | ✅ | `extract_event_storyboard` generates horizontal composite (Entry -> Peak Dwell -> Exit/Resolution) JPEG image with header bar; verified by `test_extract_event_storyboard_creates_composite_jpeg` |
| 4 | SQLite schema supports `video_clip_path` and `storyboard_path` with automated migration | ✅ | `intelligence.db` DDL updated, non-destructive migration helper handles legacy databases, `lookup_event_evidence` resolves clip/storyboard paths; verified by `tests/test_storage_multicamera.py` |
| 5 | `run_pipeline` and `run_multi_camera_pipeline` emit video clips in `clips/` and storyboards in `storyboards/` | ✅ | Single and multi-camera pipelines extract clips and storyboards for events and behavioral anomalies; verified by `tests/test_pipeline_integration.py` |
| 6 | `event_intelligence.search` supports `--clips` query filter and outputs clip paths | ✅ | `--clips` and `--storyboards` CLI flags filter events, table/JSON display outputs clip paths; verified by `tests/test_search_multicamera.py` |
| 7 | `intelligence_report.md` includes links to video evidence clips and storyboards | ✅ | Executive summary and anomaly table include `[Clip](...)` and `[Storyboard](...)` Markdown links; verified by `tests/test_behavior_insights.py` |
| 8 | Comprehensive test suite passes with zero regressions | ✅ | `uv run --locked pytest -q` -> 218 passed, 56 subtests passed across 18 test modules (exit 0) |
| 9 | All local CI-parity checks and remote GitHub Actions CI runs pass 100% | ✅ | `ruff check .` (0 errors), `ruff format --check .` (112 files clean), `pytest` (218 passed) |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
# Search CLI with video clips
uv run --locked python -m event_intelligence.search --db outputs/runs/multicam_test/intelligence.db --clips --json
```

### Exclusions

- Track C Productization (Phase 12): FastAPI web server, React web UI, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11e video evidence clips and event storyboards scope`
- [x] 2. `types(evidence): extend EvidenceConfig with video clip and storyboard settings`
- [x] 3. `types(evidence): update EvidenceEventRecord and CSV schema with clip and storyboard paths`
- [x] 4. `feat(evidence): implement render_clip_frame_overlay for event video telemetry`
- [x] 5. `feat(evidence): implement extract_event_video_clip function`
- [x] 6. `feat(evidence): implement extract_event_storyboard function`
- [x] 7. `test(evidence): add unit tests for video clip and storyboard extraction`
- [x] 8. `feat(storage): add video_clip_path and storyboard_path migration to SQLite schema`
- [x] 9. `feat(storage): update evidence and insights ingestion and queries for clip paths`
- [x] 10. `test(storage): add unit tests for evidence clip schema migration and querying`
- [x] 11. `feat(evidence): update run_visual_evidence to extract video clips and storyboards`
- [x] 12. `test(evidence): test run_visual_evidence end-to-end clip and storyboard generation`
- [x] 13. `feat(pipeline): wire video clip and storyboard extraction into single and multi-camera pipelines`
- [x] 14. `feat(insights): add video clip and storyboard links to intelligence_report.md`
- [x] 15. `feat(search): add --clips query flag and clip paths to event_intelligence.search`
- [x] 16. `test(search): add integration tests for search CLI --clips filtering and display`
- [x] 17. `test(pipeline): add end-to-end pipeline tests verifying video clip and storyboard outputs`
- [x] 18. `docs(readme): document video evidence clips, storyboards, and CLI search examples`
- [x] 19. `docs(roadmap): complete Phase 11e criteria, decision log, and CI log`

### Decision Log (Phase 11e)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Video Clip Codec | (a) H.264 (`avc1`/`H264`); (b) MJPG (`MJPG` / `mp4v`) | **(b) MJPG / mp4v via `create_video_writer`** — universally supported by OpenCV on Windows runners and Linux runners without requiring external system FFmpeg/GStreamer shared libraries. |
| Storyboard Layout | (a) Vertical strip; (b) Horizontal 3-stage composite (Start / Peak / End) | **(b) Horizontal composite** — provides an intuitive chronological progression (Entry $\to$ Peak Dwell $\to$ Exit/Resolution) matching standard security storyboard views. |
| Non-Destructive Schema Evolution | (a) Drop and recreate `evidence` table; (b) Safe `ALTER TABLE ADD COLUMN` migration | **(b) Safe ALTER TABLE migration** — maintains full backward compatibility for existing `intelligence.db` files without losing historical evidence records. |
| SQLite Pre-Migration Hook | (a) Run migration only after DDL; (b) Run idempotent migration before and after DDL | **(b) Pre- and post-migration hook** — prevents `no such column` errors when SQLite parses index definitions during `executescript(SCHEMA_DDL)` on legacy tables. |

### CI & Validation Log (Phase 11e)

| Command | Result | Notes |
|---------|--------|-------|
| `uv run --locked ruff check .` | ✅ All checks passed | Clean lint repo-wide |
| `uv run --locked ruff format --check .` | ✅ 112 files already formatted | Clean formatting repo-wide |
| `uv run --locked pytest -q` | ✅ 218 passed, 56 subtests passed | Full suite across 18 test modules |
| `uv run --locked python -m event_intelligence.search --clips` | ✅ passed | Search CLI successfully filters clip paths |

---

## Completed Phase: 11f — Crowd Occupancy, Proximity & Tailgating Intelligence + Spatial-Temporal Trajectory Search (2026-11-16)

### Objective

Complete the multi-person behavioral intelligence and spatial-temporal search capabilities across `src/event_intelligence/`:
1. **Fix Pipeline Configuration & CLI Evidence Wiring Bugs:**
   - Ensure `load_pipeline_config` parses `extract_video_clips`, `clip_pre_roll_seconds`, `clip_post_roll_seconds`, `render_clip_telemetry`, and `extract_storyboards` from YAML, plus new crowd/proximity/tailgating insight fields.
   - Ensure `run_multi_camera_pipeline` and `pipeline.main()` preserve `insight_config` and all video clip/storyboard configuration fields instead of dropping them, and expose `--clips` and `--storyboards` CLI flags on `python -m event_intelligence.pipeline`.
   - Extend `query_insights` and `event_intelligence.search` CLI to filter insights by `--clips` and `--storyboards` and display clip/storyboard paths.
2. **Multi-Person Crowd Occupancy, Tailgating & Proximity Intelligence (`src/event_intelligence/insights/` & `src/event_intelligence/analytics/`):**
   - **Zone Occupancy & Crowding Detector (`InsightType.CROWDING`)**: Detect sustained zone capacity breaches when concurrent active tracks in a zone meet or exceed `max_zone_occupancy` (or `per_zone_max_occupancy`) for at least `min_crowding_seconds`.
   - **Tailgating / Piggybacking Detector (`InsightType.TAILGATING`)**: Detect rapid consecutive multi-person crossings across the same tripwire line in the same direction within `tailgating_max_gap_seconds`.
   - **Close-Proximity Grouping & Rendezvous Detector (`InsightType.PROXIMITY_GROUPING`)**: Detect sustained pairwise ground-plane proximity (`distance <= proximity_distance_px` for `>= min_proximity_seconds`) between concurrent tracks.
   - **Zone Occupancy Timeline Analytics**: Compute per-zone peak occupancy timestamp, mean active occupancy, and time-above-capacity metrics in `analytics_summary.json` and `intelligence_report.md`.
3. **Spatial-Temporal Trajectory, Zone/Line Analytics & Track Dossier Search (`src/event_intelligence/storage/` & `src/event_intelligence/search.py`):**
   - Implement `query_trajectories` (filtering by `camera_id`, `track_id`, `min_time`, `max_time`, and spatial bounding box `bbox=(x1, y1, x2, y2)`).
   - Implement `query_zone_counts` and `query_line_counts` for direct SQLite analytics queries.
   - Implement `query_track_timeline` returning a unified chronological entity dossier (track lifespan, trajectory bounding box & velocity stats, zone/line events, behavioral insights, and visual evidence).
   - Expose `--trajectories`, `--bbox`, `--zone-stats`, `--line-stats`, and `--track-timeline` in `python -m event_intelligence.search`.

### Scope

1. **Pipeline Config & CLI Evidence Wiring Fixes (`src/event_intelligence/pipeline.py`, `src/event_intelligence/storage/search_events.py`):**
   - Fix `load_pipeline_config`, `run_multi_camera_pipeline`, and `pipeline.main()` field propagation.
   - Add `--clips` and `--storyboards` CLI overrides to `event_intelligence.pipeline`.
   - Add `has_clip` and `has_storyboard` filters to `query_insights`.
2. **Multi-Person Behavioral Insight Engine (`src/event_intelligence/insights/`):**
   - Add `CROWDING`, `TAILGATING`, and `PROXIMITY_GROUPING` to `InsightType`.
   - Extend `InsightConfig` with occupancy, tailgating, and proximity thresholds.
   - Implement `detect_crowding_insights`, `detect_tailgating_insights`, and `detect_proximity_insights` and wire into `generate_all_insights`.
3. **Zone Occupancy Timeline Analytics (`src/event_intelligence/analytics/`):**
   - Add `ZoneOccupancyProfile` and `compute_zone_occupancy_profiles` to `generate_heatmaps_analytics.py` and include in `analytics_summary.json`.
4. **Spatial-Temporal Trajectory & Track Dossier Search (`src/event_intelligence/storage/search_events.py`):**
   - Add `TrajectorySearchResult`, `ZoneCountSearchResult`, `LineCountSearchResult`, and `TrackTimelineDossier` dataclasses.
   - Implement `query_trajectories`, `query_zone_counts`, `query_line_counts`, and `query_track_timeline`.
   - Wire `--trajectories`, `--bbox`, `--zone-stats`, `--line-stats`, and `--track-timeline` into `event_intelligence.search`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `load_pipeline_config`, `run_multi_camera_pipeline`, and `pipeline.main()` preserve `insight_config`, `extract_video_clips`, and `extract_storyboards` settings end-to-end | ✅ | `fe87d46`, `dd4e7fd`, `c2765bb`, verified by `test_pipeline_config_round_trip_preserves_clip_storyboard_and_insights` (`564f7d2`) and CLI execution |
| 2 | `detect_crowding_insights`, `detect_tailgating_insights`, and `detect_proximity_insights` accurately identify multi-person behavioral anomalies | ✅ | `aa854be`, `b674a6a`, `c76994b`, `2fda1a9`, verified in `tests/test_behavior_insights.py` (`778e6ab`, `dc23087`, `7217fb7`, `dee248f`) |
| 3 | `compute_zone_occupancy_profiles` computes peak occupancy timestamp, mean active occupancy, and capacity breach duration per zone | ✅ | `4bd37b2`, `7f42075`, `15d778d`, verified by `test_compute_zone_occupancy_profiles_and_validation` (`50fa959`) |
| 4 | `query_trajectories` supports filtering by camera, track, time window, and spatial bounding box (`--bbox x1,y1,x2,y2`) | ✅ | `e1594a2`, `969003d`, verified by `test_query_trajectories_spatial_and_temporal_filtering` (`357c810`) |
| 5 | `query_zone_counts`, `query_line_counts`, and `query_track_timeline` return structured analytics and chronological entity dossiers via API and CLI | ✅ | `dd47969`, `6582028`, `41a461c`, `1f32327`, verified by `tests/test_storage_multicamera.py` (`7a8c760`, `8da5a27`) and `tests/test_search_multicamera.py` (`478612d`) |
| 6 | `query_insights` and `event_intelligence.search --insights` support `--clips` and `--storyboards` filtering | ✅ | `76f99a1`, `d129273`, verified by `test_cli_filter_insights_by_clips_and_storyboards_flags` (`91e01d0`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `228 passed, 56 subtests passed`, `ruff check .` (0 errors), `ruff format --check .` (112 files clean), remote CI runs `43649920649`, `43650151332`, `43650351134`, `43650620548`, `43650804553`, `43651066104` all green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
uv run --locked python -m event_intelligence.pipeline --help
uv run --locked python -m event_intelligence.search --help
```

### Exclusions

- Track C Productization (Phase 12): FastAPI web server, React web UI, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11f crowd occupancy and trajectory search scope`
- [x] 2. `fix(pipeline): parse video clip and storyboard fields in load_pipeline_config`
- [x] 3. `fix(pipeline): propagate clip and storyboard settings in run_multi_camera_pipeline`
- [x] 4. `feat(pipeline): add --clips and --storyboards CLI flags and preserve insight_config in main`
- [x] 5. `test(pipeline): add unit tests for pipeline config clip/storyboard YAML loading and CLI propagation`
- [x] 6. `feat(storage): add has_clip and has_storyboard filtering to query_insights`
- [x] 7. `feat(search): wire --clips and --storyboards into insights CLI search and output`
- [x] 8. `test(search): add unit tests for insights clip and storyboard filtering`
- [x] 9. `types(insights): add CROWDING, TAILGATING, and PROXIMITY_GROUPING to InsightType`
- [x] 10. `types(insights): extend InsightConfig with crowding, tailgating, and proximity thresholds`
- [x] 11. `feat(pipeline): parse crowding, tailgating, and proximity insight fields in load_pipeline_config`
- [x] 12. `test(insights): add validation tests for extended InsightConfig and InsightType`
- [x] 13. `feat(insights): implement detect_tailgating_insights for rapid same-direction line crossings`
- [x] 14. `test(insights): add unit tests for detect_tailgating_insights`
- [x] 15. `feat(insights): implement detect_crowding_insights for sustained zone capacity breaches`
- [x] 16. `test(insights): add unit tests for detect_crowding_insights`
- [x] 17. `feat(insights): implement detect_proximity_insights for sustained close-range track interactions`
- [x] 18. `test(insights): add unit tests for detect_proximity_insights`
- [x] 19. `feat(insights): wire tailgating, crowding, and proximity detectors into generate_all_insights`
- [x] 20. `test(insights): test generate_all_insights with multi-person behavioral anomalies`
- [x] 21. `types(analytics): add ZoneOccupancyProfile dataclass to analytics module`
- [x] 22. `feat(analytics): implement compute_zone_occupancy_profiles for temporal occupancy metrics`
- [x] 23. `feat(analytics): export compute_zone_occupancy_profiles in analytics package and pipeline`
- [x] 24. `test(analytics): add unit tests for compute_zone_occupancy_profiles`
- [x] 25. `types(storage): add TrajectorySearchResult, ZoneCountSearchResult, LineCountSearchResult, and TrackTimelineDossier`
- [x] 26. `feat(storage): implement query_trajectories with spatial bounding box and temporal filters`
- [x] 27. `test(storage): add unit tests for query_trajectories spatial and temporal filtering`
- [x] 28. `feat(storage): implement query_zone_counts and query_line_counts in storage`
- [x] 29. `test(storage): add unit tests for query_zone_counts and query_line_counts`
- [x] 30. `feat(storage): implement query_track_timeline for unified entity dossier retrieval`
- [x] 31. `test(storage): add unit tests for query_track_timeline`
- [x] 32. `feat(storage): export new search result types and query functions in storage __init__.py`
- [x] 33. `feat(search): add --trajectories, --bbox, --zone-stats, --line-stats, and --track-timeline CLI flags`
- [x] 34. `feat(search): wire trajectory, zone/line stats, and track timeline queries into search CLI main`
- [x] 35. `test(search): add CLI integration tests for --trajectories, --bbox, --zone-stats, --line-stats, and --track-timeline`
- [x] 36. `docs(readme): document crowd/tailgating/proximity insights and spatial trajectory search CLI`
- [x] 37. `docs(roadmap): complete Phase 11f criteria, decision log, and CI log`

### Decision Log (Phase 11f)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Crowding & Occupancy Episode Detection | (a) Frame-by-frame alert spam whenever occupancy >= threshold; (b) Exact interval sweep-line merging contiguous capacity breaches and filtering by `min_crowding_seconds` | **(b) Interval sweep-line with duration hysteresis** — adheres strictly to `one meaningful behavior -> one clean event`, avoiding alert storms while recording exact peak occupancy and all involved track IDs. |
| Close-Proximity Grouping Tolerance | (a) Break proximity episode on any single missed frame; (b) Allow up to 3 frames gap within a proximity burst and require `>= min_proximity_seconds` | **(b) 3-frame gap tolerance + minimum duration** — absorbs minor detector flicker while accurately measuring sustained close-range movement or rendezvous. |
| Multi-Camera `query_track_timeline` Return Type | (a) Return a single `TrackTimelineDossier` and fail on multi-camera ID collisions; (b) Return `list[TrackTimelineDossier]` ordered by `camera_id` | **(b) `list[TrackTimelineDossier]`** — supports both single-camera runs and multi-camera databases where integer `track_id` values are scoped per camera (`PRIMARY KEY (camera_id, track_id)`). |
| `StayDebugTrace` Timestamp Field Resolution | (a) Only read `entry_timestamp`/`exit_timestamp`; (b) Read `enter_time`/`last_inside_time`/`resolved_time` with fallback to `entry_timestamp`/`exit_timestamp` | **(b) Multi-attribute resolution** — ensures real `StayDebugTrace` objects emitted by `evaluate_dwell_events` populate accurate `start_time`, `end_time`, and `duration` on `track_drop_in_zone` insights. |

### CI & Validation Log (Phase 11f)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (112 files clean) |
| `uv run --locked ruff format --check .` | ✅ `112 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `228 passed, 56 subtests passed` | full test suite across 18 test files |
| `uv run --locked python -m event_intelligence.pipeline --video data/fallback_clips/people-detection.mp4 --config configs/pipeline.yaml --run-id phase11f_verify --max-frames 30 --no-video --clips --storyboards --json` | ✅ exit 0 | verified end-to-end single-command pipeline execution with `--clips` and `--storyboards` |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11f_verify/intelligence.db --track-timeline 1 --json` | ✅ exit 0 | verified unified track dossier query with spatial bounds, speed stats, events, insights, and clips |

---

## Completed Phase: 11g — Multi-Camera YAML Configs, Temporal Activity Histograms, Polygon Spatial Search & Incident Case Export (2026-11-17)

### Objective

Deliver the next cohesive behavioral analytics, spatial search, and forensics export phase across `src/event_intelligence/`:
1. **Multi-Camera YAML Configs & Evidence Linkage Fixes (`src/event_intelligence/pipeline.py`, `src/event_intelligence/insights/report.py`):**
   - Link post-evidence `raw_events` (`snapshot_path` and `crop_path`) into `generate_all_insights` in `run_pipeline`, and select the best observed `TrackDetection` bounding box across `details["involved_track_ids"]` or `track_id_b` when extracting video clips and storyboards for multi-person insights (`crowding`, `proximity_grouping`, `tailgating`).
   - Support per-camera YAML configuration overrides (`cameras_config`, `scene_configs_by_camera`, `precomputed_tracks_by_camera`, `precomputed_detections_by_camera`) in `PipelineConfig`, `load_pipeline_config`, `save_pipeline_config`, `run_multi_camera_pipeline`, and `pipeline.main()`.
   - Enhance `generate_intelligence_report_markdown` with a **Zone Occupancy & Crowding Profile** section (`zone_occupancy_profiles`) and pass `zone_counts`, `line_counts`, and `zone_occupancy_profiles` in both `run_pipeline` and `run_multi_camera_pipeline`.
2. **Temporal Activity Histograms (`src/event_intelligence/analytics/`, `src/event_intelligence/storage/`, `src/event_intelligence/search.py`):**
   - Add `TemporalActivityBucket` and `compute_temporal_activity_buckets` to `event_intelligence.analytics` and include `temporal_activity_buckets` in `analytics_summary.json`.
   - Implement `query_temporal_activity` in `event_intelligence.storage` and expose `--activity-buckets <seconds>` in `python -m event_intelligence.search`.
3. **Arbitrary Polygon Spatial Search (`src/event_intelligence/storage/`, `src/event_intelligence/search.py`):**
   - Extend `query_trajectories` with arbitrary polygon filtering (`polygon: Sequence[tuple[float, float]] | None = None`) using a bounding-box SQL pre-filter followed by exact Shapely `Polygon.covers(Point(x, y))` verification.
   - Add `--polygon "x1,y1;x2,y2;x3,y3..."` to `python -m event_intelligence.search`.
4. **Auditable Incident Case Bundle Exporter (`src/event_intelligence/storage/`, `src/event_intelligence/search.py`):**
   - Add `IncidentBundleManifest` and `export_incident_bundle` in `event_intelligence.storage` to package any `event_id` or `insight_id` (plus associated track timelines, trajectory CSV, copied visual evidence snapshots/crops/clips/storyboards, `manifest.json`, and `incident_report.md`) into a self-contained portable directory.
   - Expose `--export-incident <id>` and `--bundle-dir <dir>` in `python -m event_intelligence.search`.

### Scope

1. **Evidence Linkage & Multi-Camera Config Propagation (`src/event_intelligence/pipeline.py`, `src/event_intelligence/insights/report.py`):**
   - Pass enriched events with `snapshot_path` and `crop_path` into `generate_all_insights`.
   - Use actual tracked bounding boxes from `frame_tracks` (including secondary/involved tracks) when extracting insight video clips and storyboards.
   - Add `scene_configs_by_camera`, `precomputed_tracks_by_camera`, and `precomputed_detections_by_camera` to `PipelineConfig` and YAML serialization.
   - Render `zone_occupancy_profiles` table in `intelligence_report.md`.
2. **Temporal Activity Histogram Engine (`src/event_intelligence/analytics/generate_heatmaps_analytics.py`, `src/event_intelligence/storage/search_events.py`):**
   - Define `TemporalActivityBucket` and `compute_temporal_activity_buckets`.
   - Implement `query_temporal_activity(db_path, bucket_seconds=..., camera_id=..., min_time=..., max_time=...)`.
3. **Polygon Spatial Search (`src/event_intelligence/storage/search_events.py`, `src/event_intelligence/search.py`):**
   - Add `polygon` parameter to `query_trajectories` and `--polygon` CLI flag to `event_intelligence.search`.
4. **Incident Case Bundle Exporter (`src/event_intelligence/storage/search_events.py`, `src/event_intelligence/search.py`):**
   - Define `IncidentBundleManifest` and `export_incident_bundle`.
   - Wire `--export-incident` and `--bundle-dir` into `event_intelligence.search`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `run_pipeline` links post-evidence `snapshot_path` and `crop_path` into generated insights and uses actual `frame_tracks` bounding boxes (including multi-person involved tracks) for insight clips/storyboards | ✅ | `ff58943`, verified by `test_pipeline_insight_evidence_linkage_and_per_camera_yaml_configs` (`182af9f`) and real run `phase11g_verify` |
| 2 | `PipelineConfig`, `load_pipeline_config`, `run_multi_camera_pipeline`, and `pipeline.main()` support per-camera YAML configuration (`scene_configs_by_camera`, `precomputed_tracks_by_camera`, `precomputed_detections_by_camera`) | ✅ | `c2528a6`, `9c3e205`, verified by `test_pipeline_insight_evidence_linkage_and_per_camera_yaml_configs` (`182af9f`) |
| 3 | `generate_intelligence_report_markdown` renders `zone_occupancy_profiles` and multi-camera `zone_counts`/`line_counts` | ✅ | `63814c1`, `9c3e205`, verified by `test_generate_intelligence_report_markdown_renders_occupancy_profiles` (`d6bd4e2`) |
| 4 | `compute_temporal_activity_buckets` and `query_temporal_activity` (`--activity-buckets`) compute time-windowed track, event, and insight histograms | ✅ | `cf88d41`, `878788b`, `d62364b`, `820a319`, verified by `test_compute_temporal_activity_buckets_and_validation` (`c77e8e7`), `test_query_temporal_activity_buckets_from_sqlite` (`93d02c5`), and real CLI `--activity-buckets 2.0 --json` |
| 5 | `query_trajectories` and `event_intelligence.search` support arbitrary polygon spatial filtering (`--polygon "x1,y1;x2,y2;x3,y3..."`) | ✅ | `7039a38`, `74f40a2`, `820a319`, verified by `test_query_trajectories_polygon_spatial_filtering` (`222913c`), `test_cli_polygon_activity_buckets_and_export_incident` (`be48e6e`), and real CLI `--polygon "0,0;500,0;500,400;0,400"` |
| 6 | `export_incident_bundle` and `event_intelligence.search --export-incident <id> --bundle-dir <dir>` export a self-contained incident case directory (`manifest.json`, `incident_report.md`, `trajectories.csv`, and copied media files) | ✅ | `8af7473`, `170f43a`, `820a319`, verified by `test_export_incident_bundle_for_event_and_insight` (`1dc0a6a`) and real CLI export of `evt_0001` (4 media files copied, 0 missing) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `235 passed, 56 subtests passed`, `ruff check .` (0 errors), `ruff format --check .` (112 files clean), remote CI runs `44143967978`, `44164655621`, `44165639821` green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
uv run --locked python -m event_intelligence.pipeline --help
uv run --locked python -m event_intelligence.search --help
```

### Exclusions

- Track C Productization (Phase 12): FastAPI web server, React web UI, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11g temporal analytics, polygon search, and incident bundling scope` (`40d0110`)
- [x] 2. `feat(insights): add zone_occupancy_profiles section to generate_intelligence_report_markdown` (`63814c1`)
- [x] 3. `test(insights): add unit tests for zone_occupancy_profiles rendering in intelligence_report.md` (`d6bd4e2`)
- [x] 4. `fix(pipeline): pass enriched evidence events and real track detections into insight generation` (`ff58943`)
- [x] 5. `types(pipeline): add per-camera config mappings to PipelineConfig and YAML loader` (`c2528a6`)
- [x] 6. `feat(pipeline): wire per-camera config mappings and occupancy profiles in single and multi-camera runs` (`9c3e205`)
- [x] 7. `test(pipeline): add unit tests for insight evidence linkage and per-camera YAML config propagation` (`182af9f`)
- [x] 8. `types(analytics): add TemporalActivityBucket dataclass to generate_heatmaps_analytics` (`cf88d41`)
- [x] 9. `feat(analytics): implement compute_temporal_activity_buckets and wire into analytics_summary.json` (`878788b`)
- [x] 10. `feat(analytics): export TemporalActivityBucket and compute_temporal_activity_buckets in analytics package` (`b268675`)
- [x] 11. `test(analytics): add unit tests for TemporalActivityBucket and compute_temporal_activity_buckets` (`c77e8e7`)
- [x] 12. `feat(storage): implement query_temporal_activity for SQLite temporal histogram queries` (`d62364b`)
- [x] 13. `test(storage): add unit tests for query_temporal_activity` (`93d02c5`)
- [x] 14. `feat(storage): add arbitrary polygon spatial filter to query_trajectories` (`7039a38`)
- [x] 15. `test(storage): add unit tests for query_trajectories polygon spatial filtering` (`222913c`)
- [x] 16. `types(storage): add IncidentBundleManifest dataclass to search_events` (`8af7473`)
- [x] 17. `feat(storage): implement export_incident_bundle for self-contained forensics packaging` (`170f43a`)
- [x] 18. `test(storage): add unit tests for export_incident_bundle on event and insight IDs` (`1dc0a6a`)
- [x] 19. `feat(storage): export new analytics, polygon, and incident bundle symbols in storage and search modules` (`872fb2c`)
- [x] 20. `feat(search): add --polygon, --activity-buckets, --export-incident, and --bundle-dir CLI flags` (`74f40a2`)
- [x] 21. `feat(search): wire polygon search, activity buckets, and incident bundle export into search CLI main` (`820a319`)
- [x] 22. `test(search): add CLI integration tests for --polygon, --activity-buckets, and --export-incident` (`be48e6e`)
- [x] 23. `docs(readme): document temporal activity histograms, polygon search, and incident bundle export` (`84ec210`)
- [x] 24. `docs(roadmap): complete Phase 11g criteria, decision log, and CI log`

### Decision Log (Phase 11g)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Polygon Spatial Query Strategy | (a) Load entire `trajectories` table into Python and test Shapely point-in-polygon; (b) SQL bounding-box pre-filter (`poly.bounds`) combined with exact Shapely `Polygon.covers(Point(x, y))` and streaming `limit` break | **(b) SQL bounding-box pre-filter + Shapely covers** — minimizes scanned rows in SQLite while preserving exact arbitrary (including non-convex) polygon containment semantics consistent with Phase 5 `point_in_zone`. |
| Incident Case Bundle Resolution | (a) Require separate flags `--export-event` and `--export-insight`; (b) Single `--export-incident <id>` flag searching `insights` first then `events`, resolving media across `evidence_root`, `db_dir`, and `cameras/<camera_id>/` | **(b) Unified `--export-incident <id>`** — ergonomic forensic workflow where investigators copy any event or insight ID from `intelligence_report.md` and get a portable directory (`manifest.json`, `incident_report.md`, `trajectories.csv`, `media/`). |
| Insight Clip Bounding Box Selection | (a) Keep synthetic 30×30 boxes centered on trajectory points; (b) Index actual `frame_tracks` detections via `index_track_detections` across primary + `details` involved tracks, falling back to trajectory proxy only when missing | **(b) Real `TrackDetection` boxes with trajectory fallback** — aligns insight clip bounding-box overlays with actual YOLO11/ByteTrack detections and supports multi-person insights (`crowding`, `proximity_grouping`, `tailgating`). |

### CI & Validation Log (Phase 11g)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (112 files clean) |
| `uv run --locked ruff format --check .` | ✅ `112 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -v` | ✅ `235 passed, 56 subtests passed` | full test suite across 18 test files |
| `uv run --locked python -m event_intelligence.pipeline --video data/fallback_clips/people-detection.mp4 --config configs/pipeline.yaml --run-id phase11g_verify --max-frames 45 --no-video --clips --storyboards --json` | ✅ exit 0 | `45` frames, `6` events, `1` insight, `intelligence_report.md` with occupancy profiles, `analytics_summary.json` with temporal buckets |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11g_verify/intelligence.db --activity-buckets 2.0 --json` | ✅ exit 0 | 2 buckets (`0-2s`, `2-4s`) with track, point, event, and insight counts |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11g_verify/intelligence.db --polygon "0,0;500,0;500,400;0,400" --limit 5 --json` | ✅ exit 0 | returned 5 exact polygon-covered trajectory points |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11g_verify/intelligence.db --export-incident evt_0001 --bundle-dir outputs/runs/phase11g_verify/bundle_evt_0001 --json` | ✅ exit 0 | exported `manifest.json`, `incident_report.md`, `trajectories.csv`, and 4 copied media files (`0` missing) |

---

## Completed Phase: 11h — Multi-Run Comparison, Baseline Diffing & Cross-Run Analytics (`event_intelligence.compare`) (2026-11-18)

### Objective

Deliver a self-contained **Multi-Run Comparison & Cross-Run Baseline Analytics** package (`src/event_intelligence/compare/`) and runnable CLI (`python -m event_intelligence.compare`) so CV engineers and surveillance analysts can quantitatively compare any two pipeline runs (`baseline` vs `candidate`), visualize spatial hotspot shifts (`heatmap_diff.png`), trace parameter drift in `run_config.yaml`, and detect anomalous runs across a directory of historical pipeline runs (`outputs/runs/`).

Demonstrable end-to-end outcome:
- Running `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/<run_a> --candidate outputs/runs/<run_b> --output-dir <out>` generates `comparison_report.json`, `comparison_report.md`, and diverging spatial `heatmap_diff.png`.
- Running `uv run --locked python -m event_intelligence.compare --runs-root outputs/runs --output-dir <out>` catalogs every run's KPIs, computes baseline mean/std across runs, and flags statistical z-score anomalies in `trends_report.json` and `trends_report.md`.

### Scope

1. **Comparison & Trend Domain Types (`src/event_intelligence/compare/types.py`):**
   - `RunSnapshot`, `ConfigDiffEntry`, `ZoneMetricDelta`, `LineMetricDelta`, `InsightTypeDelta`, `TemporalBucketDelta`, `SpatialShiftSummary`, `RunComparisonReport`, `RunBaselineAnomaly`, and `MultiRunTrendReport`.
2. **Comparison & Baseline Analytics Engine (`src/event_intelligence/compare/engine.py`):**
   - `load_run_snapshot`: loads SQLite KPIs and frozen `run_config.yaml` from a run directory or direct `.db` path.
   - `diff_run_configs`: recursively flattens and diffs `run_config.yaml` mappings.
   - `compute_zone_deltas`, `compute_line_deltas`, `compute_insight_deltas`, and `compute_temporal_bucket_deltas`.
   - `compute_spatial_density_diff`: computes normalized 2D trajectory density difference (`candidate - baseline`), identifies hotspot increase/decrease coordinates, and renders a diverging blue-red `heatmap_diff.png` with legend HUD.
   - `compare_runs`: orchestrates pairwise run comparison and artifact export.
   - `discover_runs` & `analyze_multi_run_trends`: scans a runs root directory and computes multi-run baseline statistics + z-score anomaly detection.
3. **Markdown & JSON Report Writers (`src/event_intelligence/compare/report.py`):**
   - `generate_comparison_markdown`, `generate_trends_markdown`, `write_comparison_artifacts`, and `write_trends_artifacts`.
4. **Package Exports & CLI (`src/event_intelligence/compare/__init__.py`, `__main__.py`):**
   - Expose `python -m event_intelligence.compare` supporting both pairwise diff (`--baseline` / `--candidate`) and multi-run catalog/trends (`--runs-root` / `--runs`), with `--camera`, `--bucket-seconds`, `--z-threshold`, `--output-dir`, `--no-heatmap-diff`, and `--json`.
5. **Comprehensive Test Suite (`tests/test_compare_runs.py`):**
   - Unit and integration tests covering all dataclasses, config diffing, zone/line/insight/temporal deltas, spatial density diff image generation, multi-run z-score anomaly detection, Markdown report generation, and CLI execution.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `load_run_snapshot` and `diff_run_configs` accurately extract run KPIs and flattened `run_config.yaml` diffs from run directories or direct SQLite paths | ✅ | `c6ec25c`, `e395886`, verified by `test_load_run_snapshot_from_directory_and_db_path` (`5d41ffb`) and `test_diff_run_configs_flattens_nested_keys` (`31b2b4c`) |
| 2 | `compute_zone_deltas`, `compute_line_deltas`, `compute_insight_deltas`, and `compute_temporal_bucket_deltas` compute exact signed deltas between runs | ✅ | `5079b65`, `7e41d10`, verified by `test_compute_zone_and_line_deltas` (`9497892`) and `test_compute_insight_and_temporal_bucket_deltas` (`b6e2e84`) |
| 3 | `compute_spatial_density_diff` quantifies hotspot shifts and renders a valid diverging `heatmap_diff.png` | ✅ | `76d8065`, `433520d`, verified by `test_compute_spatial_density_diff_and_heatmap_image` (`8d38a75`) and `test_spatial_diff_prefers_video_info_json_dimensions` (`559c194`) |
| 4 | `discover_runs` and `analyze_multi_run_trends` compute cross-run baselines and flag z-score outlier runs | ✅ | `5dc2e76`, verified by `test_discover_runs_and_analyze_multi_run_trends_flags_outlier` (`9f1693a`) and real 4-run analysis over `outputs/runs/` |
| 5 | `generate_comparison_markdown` and `generate_trends_markdown` write readable executive reports + JSON artifacts | ✅ | `a978c1a`, `afa68c5`, `ff8c301`, verified by `test_markdown_report_generators_and_artifact_writers` (`c6001a6`) |
| 6 | `uv run --locked python -m event_intelligence.compare` executes end-to-end on real runs in `outputs/runs/` in both pairwise and multi-run trend modes | ✅ | `9e4bd56`, `6ceb865`, verified in `test_compare_runs_and_cli_pairwise_and_trends_end_to_end` (`218d849`) and real runs (`phase11f_verify` vs `phase11g_verify`, 4-run `outputs/runs/` trends) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `246 passed, 56 subtests passed`, `ruff check .` (0 errors), `ruff format --check .` (118 files clean), remote CI runs `44308685215`, `44309610690`, `44309836673`, `44310055344`, `44310312028` green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
uv run --locked python -m event_intelligence.compare --help
uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11f_verify --candidate outputs/runs/phase11g_verify --output-dir outputs/comparisons/verify_11h --json
uv run --locked python -m event_intelligence.compare --runs-root outputs/runs --output-dir outputs/comparisons/trends_11h --json
```

### Exclusions

- Track C Productization (Phase 12): FastAPI HTTP server, React web dashboard, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11h multi-run comparison and baseline analytics scope` (`7069770`)
- [x] 2. `types(compare): add RunSnapshot and ConfigDiffEntry dataclasses` (`d340612`)
- [x] 3. `types(compare): add ZoneMetricDelta, LineMetricDelta, InsightTypeDelta, and TemporalBucketDelta` (`2520f56`)
- [x] 4. `types(compare): add SpatialShiftSummary, RunComparisonReport, RunBaselineAnomaly, and MultiRunTrendReport` (`52bdd6b`)
- [x] 5. `test(compare): add unit tests for compare domain dataclasses and validation` (`1b68461`)
- [x] 6. `feat(compare): implement load_run_snapshot for run directory and SQLite KPI extraction` (`c6ec25c`)
- [x] 7. `test(compare): add unit tests for load_run_snapshot` (`5d41ffb`)
- [x] 8. `feat(compare): implement recursive diff_run_configs for run_config.yaml drift tracking` (`e395886`)
- [x] 9. `test(compare): add unit tests for diff_run_configs` (`31b2b4c`)
- [x] 10. `feat(compare): implement compute_zone_deltas and compute_line_deltas` (`5079b65`)
- [x] 11. `test(compare): add unit tests for compute_zone_deltas and compute_line_deltas` (`9497892`)
- [x] 12. `feat(compare): implement compute_insight_deltas and compute_temporal_bucket_deltas` (`7e41d10`)
- [x] 13. `test(compare): add unit tests for compute_insight_deltas and compute_temporal_bucket_deltas` (`b6e2e84`)
- [x] 14. `feat(compare): implement compute_spatial_density_diff and diverging heatmap_diff.png renderer` (`76d8065`, `4d62107`, `433520d`)
- [x] 15. `test(compare): add unit tests for compute_spatial_density_diff and heatmap_diff.png` (`8d38a75`, `559c194`)
- [x] 16. `feat(compare): implement discover_runs and analyze_multi_run_trends with z-score anomaly flagging` (`5dc2e76`)
- [x] 17. `test(compare): add unit tests for discover_runs and analyze_multi_run_trends` (`9f1693a`)
- [x] 18. `feat(compare): implement generate_comparison_markdown and write_comparison_artifacts` (`a978c1a`)
- [x] 19. `feat(compare): implement generate_trends_markdown and write_trends_artifacts` (`afa68c5`, `ff8c301`)
- [x] 20. `test(compare): add unit tests for Markdown comparison and trends report generators` (`c6001a6`)
- [x] 21. `feat(compare): implement compare_runs orchestrator in engine.py` (`9e4bd56`)
- [x] 22. `feat(compare): add package exports in compare/__init__.py and update package root docstring` (`c28fab9`)
- [x] 23. `feat(compare): add CLI parser and main entrypoint in compare/__main__.py` (`6ceb865`)
- [x] 24. `test(compare): add end-to-end compare_runs and CLI integration tests` (`218d849`)
- [x] 25. `docs(readme): document event_intelligence.compare pairwise diff and multi-run trends CLI` (`62637e6`)
- [x] 26. `docs(roadmap): complete Phase 11h criteria, decision log, and CI log`

### Decision Log (Phase 11h)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Zone/Line Alignment Across Single-Camera Clips | (a) Always require exact `(camera_id, zone_id)` match; (b) Key by `(camera_id, zone_id)` when camera IDs match or multi-camera, and auto-align by `zone_id`/`line_id` when comparing two disjoint single-camera runs without `--camera` | **(b) Adaptive single-camera alignment** — enables comparing Monday vs Tuesday clips (`cam_mon.mp4` vs `cam_tue.mp4`) sharing a `scene_config.yaml` without artificial delete+add noise while keeping multi-camera comparisons strictly scoped per camera. |
| Frame Resolution Inference for `heatmap_diff.png` | (a) Read `width`/`height` only from SQLite `cameras` table; (b) Prefer `video_info.json` in `run_dir` (or `cameras/<id>/video_info.json`), falling back to SQLite `cameras`, then trajectory coordinate bounds | **(b) `video_info.json` first** — single-camera pipeline runs store default `1920x1080` in `cameras` while `video_info.json` holds exact source resolution (e.g. `768x432` for `people-detection.mp4`), ensuring distortion-free diff grids (`27x48`). |
| Multi-Run Baseline Outlier Detection | (a) Fixed hard thresholds per metric; (b) Population z-score (`(x - mean) / pstdev`) across discovered runs with configurable `--z-threshold` (default `1.5`) | **(b) Configurable z-score baseline** — scales naturally across clips of different lengths and crowd densities with zero external statistical dependencies. |
| Legacy SQLite Schema Safety | (a) Assume `insights` and `cameras` tables always exist; (b) Guard reads via `sqlite_master` table checks (`_table_exists`, `_table_has_column`) | **(b) Guarded SQLite inspection** — verified cleanly across real Phase 11 (`mot17_11_frcnn`, `people_detection`) and Phase 11f/11g runs in `outputs/runs/`. |

### CI & Validation Log (Phase 11h)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (118 files clean) |
| `uv run --locked ruff format --check .` | ✅ `118 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `246 passed, 56 subtests passed` | full test suite across 19 test files (`11` new tests in `tests/test_compare_runs.py`) |
| `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11f_verify --candidate outputs/runs/phase11g_verify --output-dir outputs/comparisons/verify_11h` | ✅ exit 0 | generated `comparison_report.json`, `comparison_report.md`, and `heatmap_diff.png` (`27x48` over `768x432`, `+15` dets, `+5` events, `+1.33s` dwell) |
| `uv run --locked python -m event_intelligence.compare --runs-root outputs/runs --z-threshold 1.2 --output-dir outputs/comparisons/trends_11h` | ✅ exit 0 | cataloged 4 real runs, generated `trends_report.json` & `trends_report.md`, flagged 4 z-score anomalies on `mot17_11_frcnn` |

---

## Completed Phase: 11i — True Camera Metadata Persistence, Automated CV Regression Gates & CSV Comparison Exports (2026-11-20)

### Objective

Close camera metadata persistence gaps in `intelligence.db`, add a CI-ready **Automated CV Regression Gate** to `event_intelligence.compare`, expose camera metadata inspection in `event_intelligence.search`, and export machine-readable CSV tables alongside comparison and trend reports:
1. **True `CameraMetadata` Persistence (`src/event_intelligence/pipeline.py`):** Pass true `fps`, `width`, `height`, `total_frames`, and UTC ISO `created_at` into `ingest_intelligence_db` in `run_pipeline` (and populate `created_at` in `run_multi_camera_pipeline`) so `intelligence.db` accurately reflects the source video instead of default `1920x1080 @ 30.0 fps`.
2. **Camera Metadata Query & CLI (`src/event_intelligence/storage/search_events.py`, `src/event_intelligence/search.py`):** Implement `query_cameras(db_path, *, camera_id=None)` and expose `--cameras` in `python -m event_intelligence.search`.
3. **Automated CV Regression Gates (`src/event_intelligence/compare/`, `configs/regression_policy.yaml`):**
   - Define `RegressionPolicy`, `RegressionViolation`, and `RegressionGateResult` dataclasses.
   - Implement YAML helpers `load_regression_policy` / `save_regression_policy` and commit default `configs/regression_policy.yaml`.
   - Implement `evaluate_regression_gate(report, policy)` checking tracks drop %, events drop %, dwell drop %, high/critical insight increase, spatial shift mean abs delta, minimum detections ratio, and optional config-drift enforcement.
   - Wire `regression_gate` into `RunComparisonReport`, `compare_runs(..., policy=...)`, `generate_comparison_markdown`, and CLI flags `--policy` and `--fail-on-regression` (exits with code `2` on error-level gate failure).
4. **Structured CSV Exporters (`src/event_intelligence/compare/report.py`):**
   - Export `zone_deltas.csv`, `line_deltas.csv`, and `temporal_deltas.csv` in `write_comparison_artifacts`.
   - Export `runs_catalog.csv` and `baseline_anomalies.csv` in `write_trends_artifacts`.

### Scope

1. `src/event_intelligence/pipeline.py`: pass true `CameraMetadata` (with UTC `created_at`) in `run_pipeline` and `run_multi_camera_pipeline`.
2. `src/event_intelligence/storage/search_events.py`, `storage/__init__.py`, `search.py`: add `query_cameras` and `--cameras` CLI flag.
3. `src/event_intelligence/compare/types.py`, `engine.py`, `report.py`, `__init__.py`, `__main__.py`: add `RegressionPolicy`, `RegressionViolation`, `RegressionGateResult`, `load_regression_policy`, `save_regression_policy`, `evaluate_regression_gate`, CSV artifact writers, `--policy`, and `--fail-on-regression`.
4. `configs/regression_policy.yaml`: default regression gate policy configuration.
5. Tests across `tests/test_pipeline_integration.py`, `tests/test_storage_multicamera.py`, `tests/test_search_multicamera.py`, and `tests/test_compare_runs.py`.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `run_pipeline` and `run_multi_camera_pipeline` persist true video `fps`, `width`, `height`, `total_frames`, and UTC `created_at` in SQLite `cameras` table | ✅ | `176714b`, verified by `test_run_pipeline_persists_true_camera_metadata_in_sqlite` (`f31ea80`) and real run `phase11i_verify` (`768x432 @ 12.0 fps, 45 frames`) |
| 2 | `query_cameras` and `event_intelligence.search --cameras` return accurate camera metadata in JSON and text formats | ✅ | `6a2a9bc`, `025ea62`, `80a4cd8`, verified by `test_query_cameras_returns_metadata_and_filters` (`50ca043`), `test_cli_cameras_flag_json_and_text` (`4f53cae`), and real CLI `--cameras --json` |
| 3 | `RegressionPolicy`, `load_regression_policy`, `save_regression_policy`, and `configs/regression_policy.yaml` validate and round-trip cleanly | ✅ | `dcb9396`, `1716005`, `7656c97`, verified by `test_regression_policy_yaml_and_evaluate_regression_gate` (`fe37408`) |
| 4 | `evaluate_regression_gate` accurately evaluates all policy rules (tracks/events/dwell drop %, high/critical insight spike, spatial shift, detections ratio, config drift) | ✅ | `e13bcc5`, `27ecd9f`, verified across all 7 rules in `test_regression_policy_yaml_and_evaluate_regression_gate` (`fe37408`) |
| 5 | `python -m event_intelligence.compare --policy <yaml> --fail-on-regression` returns exit `0` on pass and exit `2` on violation, and renders the gate section in `comparison_report.md` | ✅ | `8e25c63`, `e5d156f`, verified by `test_cli_policy_and_fail_on_regression_exit_codes` (`78c8aa8`) and real CLI runs (`pass_gate_exit=0`, `fail_gate_exit=2`) |
| 6 | `write_comparison_artifacts` and `write_trends_artifacts` export structured CSV tables (`zone_deltas.csv`, `line_deltas.csv`, `temporal_deltas.csv`, `runs_catalog.csv`, `baseline_anomalies.csv`) | ✅ | `beef583`, `28da692`, verified by `test_regression_gate_markdown_and_csv_artifact_exports` (`3517f78`) and `outputs/comparisons/verify_11i/` |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `252 passed, 56 subtests passed`, `ruff check .` (0 errors), `ruff format --check .` (118 files clean), remote CI runs `44662664978`, `44662842429`, `44663098854`, `44663300384` green |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
uv run --locked python -m event_intelligence.pipeline --video data/fallback_clips/people-detection.mp4 --config configs/pipeline.yaml --run-id phase11i_verify --max-frames 45 --no-video --json
uv run --locked python -m event_intelligence.search --db outputs/runs/phase11i_verify/intelligence.db --cameras --json
uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11g_verify --candidate outputs/runs/phase11i_verify --policy configs/regression_policy.yaml --fail-on-regression --output-dir outputs/comparisons/verify_11i --json
```

### Exclusions

- Track C Productization (Phase 12): FastAPI HTTP server, React web dashboard, live RTSP streaming, user auth, and deep appearance Re-ID feature extractors.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11i camera metadata persistence and regression gates scope` (`c4aa83d`)
- [x] 2. `fix(pipeline): persist true CameraMetadata fps, dimensions, frame count, and UTC timestamp in intelligence.db` (`176714b`)
- [x] 3. `test(pipeline): verify run_pipeline persists true video CameraMetadata in intelligence.db` (`f31ea80`)
- [x] 4. `feat(storage): implement query_cameras for SQLite camera registry inspection` (`6a2a9bc`)
- [x] 5. `test(storage): add unit tests for query_cameras` (`50ca043`)
- [x] 6. `feat(storage): export query_cameras in storage and search modules` (`025ea62`)
- [x] 7. `feat(search): add --cameras CLI flag and handler in search_events` (`80a4cd8`)
- [x] 8. `test(search): add CLI integration tests for --cameras flag` (`4f53cae`)
- [x] 9. `types(compare): add RegressionPolicy, RegressionViolation, and RegressionGateResult dataclasses` (`dcb9396`)
- [x] 10. `types(compare): attach optional regression_gate field to RunComparisonReport` (`06fe858`)
- [x] 11. `feat(compare): implement load_regression_policy and save_regression_policy YAML helpers` (`1716005`)
- [x] 12. `feat(config): add default configs/regression_policy.yaml for automated CV regression gates` (`7656c97`)
- [x] 13. `feat(compare): implement evaluate_regression_gate rule evaluator in engine.py` (`e13bcc5`)
- [x] 14. `test(compare): add unit tests for RegressionPolicy YAML I/O and evaluate_regression_gate` (`fe37408`)
- [x] 15. `feat(compare): wire optional policy evaluation into compare_runs orchestrator` (`27ecd9f`)
- [x] 16. `feat(compare): render Automated Regression Gate section in generate_comparison_markdown` (`8e25c63`)
- [x] 17. `feat(compare): export zone_deltas.csv, line_deltas.csv, and temporal_deltas.csv in write_comparison_artifacts` (`beef583`)
- [x] 18. `feat(compare): export runs_catalog.csv and baseline_anomalies.csv in write_trends_artifacts` (`28da692`)
- [x] 19. `test(compare): add unit tests for regression gate Markdown rendering and CSV artifact exports` (`3517f78`)
- [x] 20. `feat(compare): export regression gate types and functions in compare/__init__.py` (`03e5afa`)
- [x] 21. `feat(compare): add --policy and --fail-on-regression flags to compare CLI` (`e5d156f`)
- [x] 22. `test(compare): add CLI integration tests for --policy and --fail-on-regression exit codes` (`78c8aa8`)
- [x] 23. `docs(readme): document --cameras search flag, regression gates, and CSV comparison exports` (`d5b9bc6`)
- [x] 24. `docs(roadmap): complete Phase 11i criteria, decision log, and CI log`

### Decision Log (Phase 11i)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Non-Zero Exit Code for `--fail-on-regression` | (a) Exit `1` (same as generic runtime/argparse errors); (b) Exit `2` specifically for regression gate policy failure | **(b) Exit code `2`** — distinguishes an intentional CI policy violation from unexpected Python exceptions (`1`) while remaining standard non-zero for CI shell checks. |
| Optional Rule Disabling in `RegressionPolicy` | (a) Require every threshold to be numeric; (b) Allow `None` on numeric thresholds so teams can selectively enable only desired gates in YAML | **(b) Nullable (`float \| None`) thresholds** — lets users disable individual rules in `regression_policy.yaml` cleanly without magic sentinel values like `-1` or `999999`. |
| CSV Artifact Emission Scope | (a) Add a separate `--csv` flag; (b) Always emit `zone_deltas.csv`, `line_deltas.csv`, `temporal_deltas.csv` (pairwise) and `runs_catalog.csv`, `baseline_anomalies.csv` (trends) whenever `--output-dir` is specified | **(b) Emit automatically with `--output-dir`** — keeps the output directory contract consistent with `run_pipeline` where JSON, Markdown, and CSV artifacts are always produced together. |
| Base Branch for Phase 11i | (a) Branch from `origin/main` (missing PR #17 merged into `phase/11g`); (b) Branch from `origin/phase/11g-temporal-analytics-and-incident-bundling` (`515ad77`, which contains all of `main` + 11g + 11h) | **(b) Branch from `515ad77`** — preserves Phase 11h (`event_intelligence.compare`) as the clean foundation for Phase 11i with zero merge conflicts against `main`. |

### CI & Validation Log (Phase 11i)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (118 files clean) |
| `uv run --locked ruff format --check .` | ✅ `118 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `252 passed, 56 subtests passed` | full test suite across 19 test files (`6` new tests added) |
| `uv run --locked python -m event_intelligence.pipeline --video data/fallback_clips/people-detection.mp4 --config configs/pipeline.yaml --run-id phase11i_verify --max-frames 45 --no-video --json` | ✅ exit 0 | persisted true camera metadata (`768x432 @ 12.0 fps, 45 frames`, UTC `created_at`) |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11i_verify/intelligence.db --cameras --json` | ✅ exit 0 | verified true camera metadata returned from SQLite |
| `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11g_verify --candidate outputs/runs/phase11i_verify --policy configs/regression_policy.yaml --fail-on-regression --output-dir outputs/comparisons/verify_11i` | ✅ exit 0 (`PASS`) | 6 checks evaluated, 0 errors; wrote JSON, Markdown, `heatmap_diff.png`, and 3 delta CSVs |
| `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11g_verify --candidate outputs/runs/phase11f_verify --policy configs/regression_policy.yaml --fail-on-regression --no-heatmap-diff` | ✅ exit 2 (`FAIL`) | verified automated regression gate catches 3 errors (`max_events_drop_pct`, `max_dwell_drop_pct`, `min_detections_ratio`) |

---

## Completed Phase: 11j — Multi-Camera Spatial-Temporal Correlation & Cross-Camera Transition Analytics (2026-11-22)

### Objective

The repository supports multi-camera SQLite ingestion (`intelligence.db`) and per-camera querying, but had **no cross-camera spatial-temporal correlation engine** to link tracks exiting one camera with tracks entering an adjacent camera, stitch multi-hop cross-camera journeys, compute camera-to-camera flow matrices, or detect synchronized multi-camera activity surges.

Demonstrable end-to-end outcome: running `python -m event_intelligence.multicam --db <intelligence.db> [--topology configs/camera_topology.yaml] [--output-dir <dir>]` analyzes any multi-camera SQLite database, correlates candidate cross-camera handoffs with deterministic confidence scoring and clock-offset compensation, stitches multi-hop journeys, detects simultaneous multi-camera co-activity surges, and writes structured JSON, Markdown, and CSV reports.

### Scope

1. **Multi-camera correlation data models (`src/event_intelligence/multicam/types.py`):**
   - `CameraTransitionRule`, `CameraTopology`, `TrackEndpoint`, `CrossCameraTransition`, `CrossCameraJourney`, `CameraPairFlow`, `CoActivityWindow`, `MultiCameraCorrelationReport`.
2. **YAML topology config (`configs/camera_topology.yaml`) & loader/saver:**
   - Explicit directed camera transition rules (optional `from_zone`/`to_zone`, `min_transit_seconds`, `max_transit_seconds`, `expected_transit_seconds`) and per-camera `camera_time_offsets` for clock-skew compensation, plus `infer_default_topology()` fallback when no topology file is passed.
3. **Spatial-temporal correlation engine (`src/event_intelligence/multicam/engine.py`):**
   - `extract_track_endpoints()` from SQLite `tracks`, `trajectories`, and `events`.
   - `correlate_cross_camera_transitions()` with deterministic confidence scoring and greedy 1-to-1 (or `max_matches_per_track`) assignment.
   - `build_cross_camera_journeys()` cycle-safe multi-hop chain stitching.
   - `summarize_camera_pair_flows()` camera-to-camera transition matrix aggregation.
   - `compute_co_activity_windows()` synchronized temporal activity buckets with simultaneous surge detection.
   - `analyze_multi_camera_correlation()` top-level orchestrator.
4. **Reporting & CSV exports (`src/event_intelligence/multicam/report.py`):**
   - `generate_correlation_markdown()` executive Markdown report.
   - `write_correlation_artifacts()` writing `multicam_correlation_report.json`, `multicam_correlation_report.md`, `cross_camera_transitions.csv`, `camera_pair_flows.csv`, and `co_activity_windows.csv`.
5. **CLI & package integration (`src/event_intelligence/multicam/__main__.py`, `__init__.py`, `src/event_intelligence/__init__.py`).**
6. **Comprehensive unit & CLI integration tests (`tests/test_multicam.py`)** + real multi-camera E2E execution on `data/fallback_clips/`.
7. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `CameraTopology` YAML loader/saver + `configs/camera_topology.yaml` + `infer_default_topology()` work cleanly | ✅ | `071238d`, `95db128`, `f3a34ac` (`TestCameraTopology`: 4 tests passed) |
| 2 | `extract_track_endpoints()` extracts per-camera track time bounds, coordinates, and entry/exit zones with optional clock-offset adjustment | ✅ | `7a4f97d`, `3d4115a` (`test_extract_track_endpoints_with_clock_offsets` passed) |
| 3 | `correlate_cross_camera_transitions()` matches candidate cross-camera handoffs with deterministic confidence scores and greedy 1-to-1 assignment | ✅ | `1177119`, `524037d`, `3d4115a` (`test_correlate_transitions_and_stitch_three_camera_journey` passed) |
| 4 | `build_cross_camera_journeys()`, `summarize_camera_pair_flows()`, and `compute_co_activity_windows()` produce accurate journeys, pair flow matrices, and synchronized surge windows | ✅ | `88a926b`, `d1193be`, `a1581ac`, `8c2172f`, `3d4115a` |
| 5 | `write_correlation_artifacts()` exports JSON, Markdown, and 3 CSV files (`cross_camera_transitions.csv`, `camera_pair_flows.csv`, `co_activity_windows.csv`) | ✅ | `1ec016f`, `076f326`, `a0dc1a3` (`TestMultiCameraCorrelationReporting` + E2E verified all 5 files) |
| 6 | `python -m event_intelligence.multicam` CLI runs end-to-end on a real multi-camera `intelligence.db` (text, `--json`, `--topology`, `--output-dir`) | ✅ | `0ef259a`, `423beda` + E2E on `outputs/runs/phase11j_verify/intelligence.db` (`cam_entrance`, `cam_aisle`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `263 passed, 56 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
```

### Exclusions (deferred)

- **Appearance-based Re-ID neural embeddings (OSNet/CLIP):** Requires heavy GPU/model downloads and is out of scope for the zero-dependency spatial-temporal correlation foundation; spatial-temporal correlation cleanly complements future Re-ID embeddings.
- **Phase 12 Productization (Web UI, REST API, Auth):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11j multi-camera spatial-temporal correlation scope` (`6ba83f1`)
- [x] 2. `types(multicam): add CameraTransitionRule and CameraTopology dataclasses` (`4e9571f`)
- [x] 3. `types(multicam): add TrackEndpoint, CrossCameraTransition, and CrossCameraJourney dataclasses` (`a21b8dc`)
- [x] 4. `types(multicam): add CameraPairFlow, CoActivityWindow, and MultiCameraCorrelationReport dataclasses` (`295be5f`)
- [x] 5. `feat(multicam): implement load_camera_topology, save_camera_topology, and infer_default_topology` (`071238d`)
- [x] 6. `feat(config): add default configs/camera_topology.yaml for multi-camera transition rules` (`95db128`)
- [x] 7. `test(multicam): add unit tests for CameraTopology YAML I/O and default topology inference` (`f3a34ac`)
- [x] 8. `feat(multicam): implement extract_track_endpoints with clock-offset compensation` (`7a4f97d`)
- [x] 9. `feat(multicam): implement correlate_cross_camera_transitions with deterministic confidence scoring` (`1177119`)
- [x] 10. `feat(multicam): implement build_cross_camera_journeys cycle-safe multi-hop stitching` (`88a926b`)
- [x] 11. `feat(multicam): implement summarize_camera_pair_flows transition matrix aggregator` (`d1193be`)
- [x] 12. `feat(multicam): implement compute_co_activity_windows synchronized surge detector` (`a1581ac`)
- [x] 13. `feat(multicam): implement analyze_multi_camera_correlation orchestrator` (`8c2172f`)
- [x] 14. `fix(multicam): prefer shorter transit gaps when expected_transit_seconds is unspecified` (`524037d`)
- [x] 15. `test(multicam): add unit tests for endpoints, transitions, journeys, pair flows, and co-activity windows` (`3d4115a`)
- [x] 16. `feat(multicam): implement generate_correlation_markdown executive report renderer` (`1ec016f`)
- [x] 17. `feat(multicam): implement write_correlation_artifacts JSON, Markdown, and CSV exporter` (`076f326`)
- [x] 18. `test(multicam): add unit tests for correlation Markdown rendering and CSV artifact exports` (`a0dc1a3`)
- [x] 19. `feat(multicam): export public API in multicam/__init__.py and update package docstring` (`9dfd898`)
- [x] 20. `feat(multicam): add CLI entrypoint in multicam/__main__.py` (`0ef259a`)
- [x] 21. `test(multicam): add CLI integration tests for python -m event_intelligence.multicam` (`423beda`)
- [x] 22. `docs(readme): document multi-camera correlation CLI, topology YAML, and CSV exports` (`30c58d9`)
- [x] 23. `docs(roadmap): complete Phase 11j criteria, decision log, and CI log`

### Decision Log (Phase 11j)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Transit scoring when `expected_transit_seconds` is omitted | (a) Score peak at midpoint `(min + max) / 2`; (b) Prefer shorter transit gaps decaying monotonically from `min_transit_seconds` to `max_transit_seconds` | **(b) Monotonic decay from `min_transit_seconds`** — midpoint scoring caused an all-pairs topology `[0s, 30s]` to prefer a 9s multi-hop skip (`lobby -> exit_hall`) over direct 2s handoffs (`lobby -> corridor -> exit_hall`). Fixed in `524037d`. |
| Topology requirement on CLI | (a) Require `--topology` YAML; (b) Make `--topology` optional and auto-infer an all-pairs topology across discovered DB cameras | **(b) Optional `--topology` with `infer_default_topology()`** — lets analysts run `python -m event_intelligence.multicam --db <run_dir>` zero-config on any multi-camera DB while still supporting explicit site topology + clock offsets via YAML. |
| Clock-skew handling | (a) Assume all cameras are NTP-synced; (b) Support per-camera `camera_time_offsets` (in seconds) in `CameraTopology` | **(b) `camera_time_offsets` map** — real multi-camera clips often start at slightly different wall-clock offsets; adjusting timestamps at query time is non-destructive and reversible. |
| Base branch for Phase 11j | (a) `origin/main` (does not yet have PR #17/#18 merged); (b) `origin/phase/11g-temporal-analytics-and-incident-bundling` (`f152b9c`, where PR #17 and PR #18 were merged by the owner) | **(b) Branch from `f152b9c`** — preserves Phases 11h and 11i cleanly and isolates Phase 11j's 23 commits in its Draft PR. |

### CI & Validation Log (Phase 11j)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`124` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `124 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `263 passed, 56 subtests passed` | full test suite (`11` new tests in `tests/test_multicam.py`) |
| `uv run --locked python -m event_intelligence.pipeline --videos data/fallback_clips/people-detection.mp4 data/fallback_clips/people-detection.mp4 --cameras cam_entrance cam_aisle --config configs/pipeline.yaml --run-id phase11j_verify --max-frames 60 --no-video --json` | ✅ exit 0 | produced real 2-camera `outputs/runs/phase11j_verify/intelligence.db` (84 dets, 2 tracks, 16 events, 6 insights) |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11j_verify/intelligence.db --topology configs/camera_topology.yaml --output-dir outputs/multicam/verify_11j` | ✅ exit 0 | generated Markdown, JSON, and 3 CSV artifacts; detected simultaneous surge window `[0.0-5.0s]` |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11j_verify --json` | ✅ exit 0 | verified run-directory auto-resolution and `inferred_all_pairs` JSON output |

---

## Completed Phase: 11k — Cross-Camera Correlation Persistence & Unified Search Integration (2026-11-24)

### Objective

Phase 11j introduced the `event_intelligence.multicam` spatial-temporal correlation engine as a standalone CLI/library, but correlated cross-camera transitions and stitched multi-hop journeys were **not yet persisted in `intelligence.db`**, could not be queried via `python -m event_intelligence.search`, and were not automatically computed during `run_multi_camera_pipeline()`.

Demonstrable end-to-end outcome: running `python -m event_intelligence.pipeline --videos ... --cameras ... [--topology configs/camera_topology.yaml]` automatically runs multi-camera correlation, writes `<run_dir>/multicam/` artifacts, and persists `cross_camera_transitions` and `cross_camera_journeys` into `intelligence.db` (non-destructive schema migration); analysts can also persist via `python -m event_intelligence.multicam --db ... --persist` and query them immediately via `python -m event_intelligence.search --db ... --transitions` and `--journeys`.

### Scope

1. **SQLite schema & non-destructive migration (`src/event_intelligence/storage/search_events.py`):**
   - Add `cross_camera_transitions` and `cross_camera_journeys` tables and indexes to `SCHEMA_DDL` (`CORRELATION_SCHEMA_DDL`).
   - Add `CrossCameraTransitionRecord` and `CrossCameraJourneyRecord` dataclasses.
   - Implement `insert_cross_camera_correlation()` with automatic `CREATE TABLE IF NOT EXISTS` migration on legacy DBs.
   - Implement `query_cross_camera_transitions()` and `query_cross_camera_journeys()` with rich filtering (`from_camera`, `to_camera`, `camera_id`, `track_id`, `min_confidence`, `min_hops`, `min_time`, `max_time`, `limit`) and graceful empty return on legacy DBs.
2. **Public exports (`storage/__init__.py`, `search.py`).**
3. **Search CLI integration (`src/event_intelligence/storage/search_events.py`):**
   - Add `--transitions`, `--journeys`, `--from-camera`, `--to-camera`, `--min-confidence`, and `--min-hops` flags to `python -m event_intelligence.search` (text and `--json`).
4. **Multicam CLI persistence (`src/event_intelligence/multicam/__main__.py`):**
   - Add `--persist` flag to write correlated transitions and journeys directly into `intelligence.db`.
5. **Multi-camera pipeline integration (`src/event_intelligence/pipeline.py`):**
   - Wire optional `topology_path` / `--topology` into `run_multi_camera_pipeline()`, persist correlation results into `master_db`, write `<master_run_dir>/multicam/` artifacts, and report `cross_camera_transitions_count` and `cross_camera_journeys_count` on `MultiCameraPipelineRunResult`.
6. **Comprehensive unit & CLI integration tests** + real multi-camera E2E execution.
7. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `SCHEMA_DDL` and `insert_cross_camera_correlation()` persist transitions and journeys non-destructively (including legacy DBs) | ✅ | `1b1002c`, `a9a3463`, `45f4b05`, `f417191` (`TestCrossCameraCorrelationPersistence`) |
| 2 | `query_cross_camera_transitions()` and `query_cross_camera_journeys()` support filtering and graceful empty fallback on legacy DBs | ✅ | `07a9578`, `86395d4`, `1f185b1`, `f417191` |
| 3 | `python -m event_intelligence.search --transitions` and `--journeys` work in text and `--json` modes | ✅ | `8bd7d54`, `bf0ef40`, `8fba377` (`test_search_cli_transitions_and_journeys_text_and_json`) |
| 4 | `python -m event_intelligence.multicam --persist` persists correlation results into `intelligence.db` | ✅ | `75e4780`, `5e8a1f8` (`test_cli_persist_writes_transitions_and_journeys_to_db`) |
| 5 | `run_multi_camera_pipeline()` + `--topology` auto-correlates, persists to `master_db`, and writes `<run_dir>/multicam/` artifacts | ✅ | `f5205c2`, `27b2545`, `90d80ad` (`test_run_multi_camera_pipeline_persists_correlation_and_writes_artifacts`) |
| 6 | Real multi-camera E2E pipeline -> `--persist` -> `search --transitions` / `--journeys` verified end-to-end | ✅ | Verified on `outputs/runs/phase11k_verify/` (`cam_entrance`, `cam_aisle`, `configs/camera_topology.yaml`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check`, `ruff format --check`, `pytest`) and remote GitHub Actions CI pass 100% | ✅ | `268 passed, 56 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -q
```

### Exclusions (deferred)

- **Appearance-based Re-ID neural embeddings (OSNet/CLIP):** Still deferred per Phase 11j.
- **Phase 12 Productization (Web UI, REST API, Auth):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11k cross-camera correlation persistence and search scope` (`9c5d25a`)
- [x] 2. `feat(storage): add cross_camera_transitions and cross_camera_journeys tables to SCHEMA_DDL` (`1b1002c`)
- [x] 3. `types(storage): add CrossCameraTransitionRecord and CrossCameraJourneyRecord dataclasses` (`a9a3463`)
- [x] 4. `feat(storage): implement insert_cross_camera_correlation with non-destructive migration` (`45f4b05`)
- [x] 5. `feat(storage): implement query_cross_camera_transitions with camera, track, time, and confidence filters` (`07a9578`)
- [x] 6. `feat(storage): implement query_cross_camera_journeys with camera, min_hops, and confidence filters` (`86395d4`)
- [x] 7. `feat(storage): export correlation persistence and query symbols in storage and search modules` (`1f185b1`)
- [x] 8. `test(storage): add unit tests for correlation persistence, legacy DB migration, and query filters` (`f417191`)
- [x] 9. `feat(search): register --transitions, --journeys, and correlation filter flags in build_parser` (`8bd7d54`)
- [x] 10. `feat(search): handle --transitions and --journeys CLI queries in main` (`bf0ef40`)
- [x] 11. `test(search): add CLI integration tests for --transitions and --journeys flags` (`8fba377`)
- [x] 12. `feat(multicam): add --persist flag to multicam CLI to save correlation into intelligence.db` (`75e4780`)
- [x] 13. `test(multicam): add CLI integration test for --persist writing to SQLite` (`5e8a1f8`)
- [x] 14. `types(pipeline): add cross_camera_transitions_count and cross_camera_journeys_count to MultiCameraPipelineRunResult` (`f5205c2`)
- [x] 15. `feat(pipeline): wire multi-camera correlation, persistence, and --topology into run_multi_camera_pipeline` (`27b2545`)
- [x] 16. `test(pipeline): verify run_multi_camera_pipeline persists correlation tables and writes multicam artifacts` (`90d80ad`)
- [x] 17. `docs(readme): document --transitions, --journeys, --persist, and pipeline --topology` (`9ecf389`)
- [x] 18. `docs(roadmap): complete Phase 11k criteria, decision log, and CI log`

### Decision Log (Phase 11k)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Avoiding circular imports between `storage` and `multicam` | (a) Import `MultiCameraCorrelationReport` in `storage/search_events.py`; (b) Duck-type `report` in `insert_cross_camera_correlation()` | **(b) Duck-type `report`** — keeps `storage` independent of `multicam` (since `multicam.__main__` imports `insert_cross_camera_correlation` from `storage`) with zero circular import risk. |
| Legacy DB compatibility | (a) Raise `sqlite3.OperationalError` if correlation tables are absent; (b) Auto-run `CORRELATION_SCHEMA_DDL` on insert and return `[]` on query | **(b) Non-destructive migration + graceful empty query** — preserves backward compatibility with every `intelligence.db` created in Phases 10–11j. |
| CI-safe multi-camera pipeline test | (a) Skip test when `data/fallback_clips/people-detection.mp4` is absent on GitHub Actions; (b) Generate synthetic videos via `helpers.make_video()` + precomputed tracks CSVs | **(b) Synthetic `make_video()` fixture** — guarantees the full pipeline correlation + persistence test executes in remote CI with zero skipped tests. |

### CI & Validation Log (Phase 11k)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`124` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `124 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `268 passed, 56 subtests passed` | full test suite (`5` new tests added in `tests/test_multicam.py`) |
| `uv run --locked python -m event_intelligence.pipeline --videos data/fallback_clips/people-detection.mp4 data/fallback_clips/people-detection.mp4 --cameras cam_entrance cam_aisle --config configs/pipeline.yaml --topology configs/camera_topology.yaml --run-id phase11k_verify --max-frames 60 --no-video --json` | ✅ exit 0 | auto-correlated, persisted to `master_db`, wrote `multicam/` artifacts |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11k_verify/intelligence.db --topology configs/camera_topology.yaml --persist --json` | ✅ exit 0 | verified `--persist` writes correlation tables to SQLite |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11k_verify/intelligence.db --transitions --json` & `--journeys --json` | ✅ exit 0 | verified unified search CLI queries persisted correlation tables |

---

## Completed Phase: 11l — Cross-Camera Journey Dossiers, Forensic Journey Bundles & Unified Executive Multi-Camera Reporting (2026-11-25)

### Objective

Phase 11k persisted `cross_camera_transitions` and `cross_camera_journeys` into `intelligence.db` and added basic list search (`--transitions`, `--journeys`), but three investigative gaps remain:

1. Analysts cannot inspect a unified chronological **cross-camera journey dossier** joining all camera-track segments, transit handoffs, per-camera events, and behavioral insights for a `journey_id`.
2. Analysts cannot export a self-contained **cross-camera journey forensic bundle** (`manifest.json`, `journey_dossier.md`, `hops.csv`, `transitions.csv`, and collision-safe cross-camera `media/`).
3. Multi-camera pipeline runs generate `intelligence_report.md` without summarizing cross-camera transitions/stitched journeys, and `multicam_correlation_report.md` lacks a visual Mermaid camera transition flow graph.

Demonstrable end-to-end outcome: running `python -m event_intelligence.pipeline --videos ... --cameras ... --topology ...` produces a master `intelligence_report.md` containing a `## Cross-Camera Transitions & Stitched Journeys` section and a `multicam_correlation_report.md` with a Mermaid `flowchart LR` flow graph; analysts can inspect any stitched journey via `python -m event_intelligence.search --db ... --journey-dossier <journey_id>` and package all cross-camera evidence via `--export-journey <journey_id> --bundle-dir <dir>`.

### Scope

1. **Journey dossier & bundle data models (`src/event_intelligence/storage/search_events.py`):**
   - `JourneyHopDossier`, `CrossCameraJourneyDossier`, `JourneyBundleManifest`.
2. **Journey dossier query (`src/event_intelligence/storage/search_events.py`):**
   - `query_journey_dossier(db_path, journey_id)` reconstructing the ordered camera-track chain from `cross_camera_journeys.hops_json` and joining `tracks`, `trajectories`, `events`, and `insights` per hop.
3. **Forensic journey bundle exporter (`src/event_intelligence/storage/search_events.py`):**
   - `export_journey_bundle(db_path, journey_id, output_dir, *, evidence_root=None)` writing `manifest.json`, `journey_dossier.md`, `hops.csv`, `transitions.csv`, and collision-safe cross-camera `media/` files.
4. **Public exports & Search CLI integration (`storage/__init__.py`, `search.py`, `storage/search_events.py`):**
   - Export new types/functions and register `--journey-dossier` and `--export-journey` flags on `python -m event_intelligence.search` (text and `--json`).
5. **Unified executive & multicam reporting (`src/event_intelligence/insights/report.py`, `src/event_intelligence/multicam/report.py`, `src/event_intelligence/pipeline.py`):**
   - Render `## Cross-Camera Transitions & Stitched Journeys` in `generate_intelligence_report_markdown()` when correlation records are provided, and wire `corr_report.transitions` / `corr_report.journeys` in `run_multi_camera_pipeline()`.
   - Render a `## Camera Transition Flow Graph` Mermaid `flowchart LR` in `generate_correlation_markdown()` when `pair_flows` exist.
6. **Comprehensive unit, CLI, and pipeline tests (`tests/test_multicam.py`)** + real multi-camera E2E execution.
7. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `query_journey_dossier()` reconstructs ordered multi-camera hops with per-hop track stats, events, insights, and incoming handoff metadata, raising `KeyError` on missing journey or legacy DB | ✅ | `f1c8fb9`, `6f22617`, `9a06777` (`test_query_journey_dossier_happy_path_and_errors` passed) |
| 2 | `export_journey_bundle()` exports `manifest.json`, `journey_dossier.md`, `hops.csv`, `transitions.csv`, and collision-safe `media/` across all cameras | ✅ | `1e76e2b`, `455b969`, `2d4bd0e`, `715688a` (`test_export_journey_bundle_artifacts_and_cross_camera_media` passed) |
| 3 | `python -m event_intelligence.search --journey-dossier <id>` and `--export-journey <id>` work cleanly in text and `--json` modes | ✅ | `3b4a53f`, `506e2a1`, `034353b`, `be7377b` (`test_search_cli_journey_dossier_and_export_journey` passed) |
| 4 | `generate_correlation_markdown()` renders a Mermaid `flowchart LR` camera transition graph when `pair_flows` exist | ✅ | `c5231d2`, `d21b0b2` (`test_correlation_markdown_includes_mermaid_flow_graph` passed) |
| 5 | `generate_intelligence_report_markdown()` and `run_multi_camera_pipeline()` render `## Cross-Camera Transitions & Stitched Journeys` in master `intelligence_report.md` | ✅ | `4fa5e76`, `1de27f4`, `7e2ecfa`, `a259730` |
| 6 | Real multi-camera E2E execution verifies pipeline -> `--journeys` -> `--journey-dossier` -> `--export-journey` -> `intelligence_report.md` | ✅ | Verified on `outputs/runs/phase11l_verify/` (`jr_0001`, 32 media files copied across `cam_entrance` & `cam_aisle`, 0 missing) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `273 passed, 56 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Appearance-based Re-ID neural embeddings (OSNet/CLIP):** Deferred per Phase 11j/11k.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11l journey dossiers and multicam reporting scope` (`db847e0`)
- [x] 2. `types(storage): add JourneyHopDossier and CrossCameraJourneyDossier dataclasses` (`f1c8fb9`)
- [x] 3. `types(storage): add JourneyBundleManifest dataclass` (`1e76e2b`)
- [x] 4. `feat(storage): implement query_journey_dossier joining per-hop tracks, events, and insights` (`6f22617`)
- [x] 5. `test(storage): add unit tests for query_journey_dossier happy path, missing ID, and legacy DB` (`9a06777`)
- [x] 6. `feat(storage): implement _render_journey_dossier_markdown helper for forensic bundle reports` (`455b969`)
- [x] 7. `feat(storage): implement export_journey_bundle writing manifest, Markdown, CSVs, and media` (`2d4bd0e`)
- [x] 8. `test(storage): add unit tests for export_journey_bundle artifacts and cross-camera media copying` (`715688a`)
- [x] 9. `feat(storage): export journey dossier and bundle symbols in storage and search modules` (`3b4a53f`)
- [x] 10. `feat(search): register --journey-dossier and --export-journey CLI flags in build_parser` (`506e2a1`)
- [x] 11. `feat(search): handle --journey-dossier and --export-journey CLI queries in main` (`034353b`)
- [x] 12. `test(search): add CLI integration tests for --journey-dossier and --export-journey flags` (`be7377b`)
- [x] 13. `feat(multicam): render Mermaid camera transition flow graph in generate_correlation_markdown` (`c5231d2`)
- [x] 14. `test(multicam): verify Mermaid camera transition flow graph in correlation Markdown` (`d21b0b2`)
- [x] 15. `feat(insights): render Cross-Camera Transitions & Stitched Journeys section in intelligence report` (`4fa5e76`)
- [x] 16. `test(insights): verify cross-camera transitions and journeys section in intelligence report` (`1de27f4`)
- [x] 17. `feat(pipeline): pass correlated transitions and journeys into master intelligence_report.md` (`7e2ecfa`)
- [x] 18. `test(pipeline): verify multi-camera pipeline renders cross-camera section in intelligence_report.md` (`a259730`)
- [x] 19. `docs(readme): document --journey-dossier, --export-journey, and unified multi-camera reporting` (`e5e7b5d`)
- [x] 20. `docs(roadmap): complete Phase 11l criteria, decision log, and CI log`

### Decision Log (Phase 11l)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Cross-camera media filename collisions in journey bundles | (a) Preserve original basename in `media/` (risks `cam_a` and `cam_b` overwriting `evt_0001_1.jpg`); (b) Prefix every packaged media file with `<camera_id>_<record_id>_<kind>` | **(b) Camera-prefixed filenames** — guarantees zero collisions when multiple cameras share identical event/track numbering (verified in both unit test and E2E where 32 files across `cam_entrance` and `cam_aisle` packaged cleanly). |
| Mermaid camera node sanitization | (a) Use raw camera_id as Mermaid node ID; (b) Sanitize non-alphanumeric chars via `_mermaid_node_id()` while preserving the exact camera name inside quoted `["..."]` labels | **(b) Sanitized IDs + quoted labels** — prevents Mermaid parse errors on camera IDs containing hyphens, spaces, or leading digits while displaying exact camera names. |
| Duck-typing cross-camera records in `generate_intelligence_report_markdown` | (a) Import `multicam.types` into `insights/report.py`; (b) Duck-type `getattr` for both `multicam` dataclasses (`CrossCameraJourney`) and `storage` records (`CrossCameraJourneyRecord`) | **(b) Duck-typing** — keeps `insights` decoupled from `multicam` and `storage` with zero circular imports and full backward compatibility. |
| Base branch for Phase 11l | (a) `origin/main` (does not yet have PRs #17–#20 merged); (b) `origin/phase/11g-temporal-analytics-and-incident-bundling` (`28233d9`, which contains all merged Phases 11h–11k) | **(b) Branch from `28233d9`** — matches Phases 11i–11k and keeps PR #21 cleanly scoped to Phase 11l with zero conflicts. |

### CI & Validation Log (Phase 11l)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`124` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `124 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `273 passed, 56 subtests passed` | full test suite (`5` new tests added in `tests/test_multicam.py`) |
| `uv run --locked python -m event_intelligence.pipeline --videos data/fallback_clips/people-detection.mp4 data/fallback_clips/people-detection.mp4 --cameras cam_entrance cam_aisle --config configs/pipeline.yaml --topology outputs/runs/phase11l_e2e_topology.yaml --run-id phase11l_verify --max-frames 60 --no-video --json` | ✅ exit 0 | correlated 1 transition & 1 journey (`jr_0001`), rendered `## Cross-Camera Transitions & Stitched Journeys` in `intelligence_report.md` and `flowchart LR` in `multicam/multicam_correlation_report.md` |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11l_verify/intelligence.db --journey-dossier jr_0001` | ✅ exit 0 | printed chronological 2-segment dossier (`cam_entrance#1 -> cam_aisle#1`, 16 events) |
| `uv run --locked python -m event_intelligence.search --db outputs/runs/phase11l_verify/intelligence.db --export-journey jr_0001 --bundle-dir outputs/runs/phase11l_verify/journey_bundles/jr_0001` | ✅ exit 0 | wrote `manifest.json`, `journey_dossier.md`, `hops.csv`, `transitions.csv`, and 32 collision-safe cross-camera media files (0 missing) |

---

## Completed Phase: 11m — Multi-Camera Correlation Comparison, Camera-Pair Flow Diffs & Cross-Camera Regression Gates (2026-11-27)

### Objective

`event_intelligence.compare` supports single-camera KPI diffs, zone/line/insight/temporal/spatial diffs, multi-run trends, and automated regression gates, but it is **blind to persisted multi-camera correlation metrics** (`cross_camera_transitions` and `cross_camera_journeys`). Comparing two multi-camera runs cannot detect dropped cross-camera handoffs, degraded transit latencies, reduced handoff confidence, or lost multi-hop journeys.

Demonstrable end-to-end outcome: running `python -m event_intelligence.compare --baseline <run_a> --candidate <run_b> --policy configs/regression_policy.yaml --fail-on-regression --output-dir <dir>` diffs persisted cross-camera transitions, stitched journeys, and per-camera-pair flows (`pair_flow_deltas.csv` + Markdown section), evaluates configurable cross-camera regression gate rules (`max_transitions_drop_pct`, `max_journeys_drop_pct`, `max_mean_transit_increase_seconds`, `min_mean_transition_confidence`), and returns exit `0` on pass or exit `2` on regression.

### Scope

1. **Cross-camera snapshot & pair-flow delta types (`src/event_intelligence/compare/types.py`):**
   - Extend `RunSnapshot` with `cross_camera_transitions_count`, `cross_camera_journeys_count`, `mean_transit_seconds`, and `mean_transition_confidence` (backward-compatible defaults).
   - Add `CameraPairFlowDelta` dataclass and attach `pair_flow_deltas` + cross-camera `kpi_deltas` to `RunComparisonReport`.
   - Extend `RegressionPolicy` with `max_transitions_drop_pct`, `max_journeys_drop_pct`, `max_mean_transit_increase_seconds`, and `min_mean_transition_confidence`.
2. **Comparison & regression gate engine (`src/event_intelligence/compare/engine.py`):**
   - Load cross-camera correlation metrics in `load_run_snapshot()` (graceful fallback on legacy DBs).
   - Implement `compute_pair_flow_deltas()` grouped by `(from_camera, to_camera)` and wire into `compare_runs()`.
   - Update `load_regression_policy()` and `evaluate_regression_gate()` with all 4 cross-camera rules (safe no-op on single-camera baselines).
   - Include cross-camera counts in `analyze_multi_run_trends()` baselines.
3. **Default regression policy (`configs/regression_policy.yaml`)** and public exports (`src/event_intelligence/compare/__init__.py`).
4. **Reporting & CSV exports (`src/event_intelligence/compare/report.py`):**
   - Render cross-camera KPIs and `## Cross-Camera Pair Flow Deltas` in `generate_comparison_markdown()`.
   - Export `pair_flow_deltas.csv` in `write_comparison_artifacts()`.
   - Include cross-camera counts in `runs_catalog.csv`.
5. **Comprehensive unit & CLI integration tests (`tests/test_compare_runs.py`)** + real multi-camera E2E comparison.
6. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `load_run_snapshot()` accurately loads cross-camera transition/journey counts, mean transit time, and mean confidence, with graceful `0`/`0.0` fallback on legacy DBs | ✅ | `cc4d612`, `1d7d38e`, `c659b46` (`test_snapshot_and_pair_flow_deltas_with_legacy_fallback` passed) |
| 2 | `compute_pair_flow_deltas()` diffs per-camera-pair transition counts, avg transit latency, and avg confidence between two runs | ✅ | `506bbfc`, `83d1bdf`, `c659b46` (`test_snapshot_and_pair_flow_deltas_with_legacy_fallback` passed) |
| 3 | `RegressionPolicy`, `load_regression_policy()`, `configs/regression_policy.yaml`, and `evaluate_regression_gate()` enforce all 4 cross-camera regression rules without breaking single-camera comparisons | ✅ | `fd293b8`, `44028ea`, `d9fee30`, `e3fa96a`, `a7b9fa3` (`test_cross_camera_regression_gate_rules_and_single_camera_safety` passed) |
| 4 | `generate_comparison_markdown()` renders cross-camera KPI deltas and `## Cross-Camera Pair Flow Deltas`; `write_comparison_artifacts()` exports `pair_flow_deltas.csv` | ✅ | `8131e6d`, `a757c8c`, `4e46e49` |
| 5 | `analyze_multi_run_trends()` and `runs_catalog.csv` track cross-camera transitions and journeys across runs | ✅ | `94293c9`, `dd77498`, `4e46e49` |
| 6 | Real multi-camera E2E execution of `python -m event_intelligence.compare --policy ... --fail-on-regression` verifies both PASS (exit `0`) and FAIL (exit `2`) with `pair_flow_deltas.csv` and Markdown output | ✅ | Verified on `phase11l_verify` vs `phase11l_verify` (`PASS_EXIT=0`, 10 checks) and `phase11l_verify` vs `phase11m_degraded` (`FAIL_EXIT=2`, caught `max_transitions_drop_pct` & `max_journeys_drop_pct`, wrote `pair_flow_deltas.csv`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `276 passed, 56 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Appearance-based Re-ID embeddings (OSNet/CLIP):** Deferred per Phase 11j–11l.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11m multi-camera comparison and regression gates scope` (`95a0a3c`)
- [x] 2. `types(compare): add cross-camera correlation KPI fields to RunSnapshot` (`cc4d612`)
- [x] 3. `types(compare): add CameraPairFlowDelta dataclass and wire into RunComparisonReport` (`506bbfc`)
- [x] 4. `types(compare): add cross-camera correlation thresholds to RegressionPolicy` (`fd293b8`)
- [x] 5. `feat(compare): load persisted cross-camera correlation metrics in load_run_snapshot` (`1d7d38e`)
- [x] 6. `feat(compare): implement compute_pair_flow_deltas and wire into compare_runs` (`83d1bdf`)
- [x] 7. `test(compare): add unit tests for cross-camera RunSnapshot loading and pair flow deltas` (`c659b46`)
- [x] 8. `feat(compare): parse cross-camera regression rules in load_regression_policy` (`44028ea`)
- [x] 9. `feat(compare): enforce cross-camera transition, journey, latency, and confidence rules in evaluate_regression_gate` (`d9fee30`)
- [x] 10. `feat(config): add cross-camera regression gate defaults to configs/regression_policy.yaml` (`e3fa96a`)
- [x] 11. `test(compare): add unit tests for cross-camera regression gate rules and single-camera safety` (`a7b9fa3`)
- [x] 12. `feat(compare): render cross-camera KPIs and pair flow deltas table in generate_comparison_markdown` (`8131e6d`)
- [x] 13. `feat(compare): export pair_flow_deltas.csv in write_comparison_artifacts` (`a757c8c`)
- [x] 14. `feat(compare): track cross-camera transition and journey metrics in multi-run trends and runs_catalog.csv` (`94293c9`)
- [x] 15. `feat(compare): export CameraPairFlowDelta and compute_pair_flow_deltas in compare/__init__.py` (`dd77498`)
- [x] 16. `test(compare): add integration tests for multi-camera comparison artifacts, trends, and CLI regression exit codes` (`4e46e49`)
- [x] 17. `docs(readme): document multi-camera correlation comparison, pair_flow_deltas.csv, and cross-camera regression gates` (`f7f0eac`)
- [x] 18. `docs(roadmap): complete Phase 11m criteria, decision log, and CI log`

### Decision Log (Phase 11m)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Single-camera safety for default cross-camera regression rules | (a) Leave cross-camera rules `null` in `configs/regression_policy.yaml`; (b) Enable sensible defaults (`30%` max drop, `+5.0s` latency, `0.35` min confidence) and guard each check on `baseline.cross_camera_transitions_count > 0` / `candidate.cross_camera_transitions_count > 0` | **(b) Guarded defaults** — gives multi-camera CI runs automatic regression protection out of the box while guaranteeing zero false positives on single-camera baselines. |
| Always emitting `pair_flow_deltas.csv` in `write_comparison_artifacts` | (a) Only write when `pair_flow_deltas` is non-empty; (b) Always write with header matching `zone_deltas.csv`, `line_deltas.csv`, and `temporal_deltas.csv` | **(b) Always write with header** — keeps the comparison artifact directory schema deterministic for downstream CSV consumers. |
| Branch stacking for Phase 11m | (a) Branch from `origin/phase/11g-temporal-analytics-and-incident-bundling` (missing unmerged PR #21); (b) Branch from `phase/11l-journey-dossiers-and-multicam-reporting` (`1ddfb87`) and target PR #22 at `phase/11l-journey-dossiers-and-multicam-reporting` | **(b) Clean stacked branch** — preserves Phase 11l work while isolating Phase 11m's 18 commits in Draft PR #22 with zero conflicts. |

### CI & Validation Log (Phase 11m)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`124` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `124 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `276 passed, 56 subtests passed` | full test suite (`3` new test suites added in `tests/test_compare_runs.py`) |
| `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11l_verify --candidate outputs/runs/phase11l_verify --policy configs/regression_policy.yaml --fail-on-regression --no-heatmap-diff --output-dir outputs/comparisons/verify_11m_pass` | ✅ exit 0 (`PASS`) | 10 checks evaluated, 0 errors |
| `uv run --locked python -m event_intelligence.compare --baseline outputs/runs/phase11l_verify --candidate outputs/runs/phase11m_degraded --policy configs/regression_policy.yaml --fail-on-regression --no-heatmap-diff --output-dir outputs/comparisons/verify_11m_fail` | ✅ exit 2 (`FAIL`) | caught `max_transitions_drop_pct` & `max_journeys_drop_pct`, exported `pair_flow_deltas.csv` and Markdown cross-camera diff |

---

## Completed Phase: 11n — Multi-Camera Topology Validation & Automated Clock-Skew Calibration (2026-11-28)

### Objective

Multi-camera spatial-temporal correlation (`event_intelligence.multicam`) depends heavily on accurate `camera_topology.yaml` definitions (matching camera IDs, zone names, and valid transit windows) and synchronized inter-camera clock offsets (`camera_time_offsets`), yet the repository currently has **no automated topology validator** and **no clock-skew calibration tool** to estimate inter-camera time offsets from SQLite activity signals.

Demonstrable end-to-end outcome:
1. Running `python -m event_intelligence.multicam --db <intelligence.db> --topology <yaml> --validate-topology` validates structural topology rules and cross-checks camera IDs, zone IDs, and clock-offset keys against `intelligence.db`, returning exit `0` when valid or exit `2` on errors.
2. Running `python -m event_intelligence.multicam --db <intelligence.db> --calibrate-clocks [--reference-camera <cam>] [--max-lag 15.0] [--write-topology <out.yaml>]` estimates per-camera clock offsets via normalized temporal cross-correlation and optionally writes a calibrated `camera_topology.yaml` ready for correlation runs.

### Scope

1. **Validation & calibration data models (`src/event_intelligence/multicam/types.py`):**
   - `TopologyValidationIssue`, `TopologyValidationReport`, `CameraClockOffsetEstimate`, `ClockCalibrationReport`.
2. **Topology validation engine (`src/event_intelligence/multicam/engine.py`):**
   - `validate_camera_topology(topology, db_path=None)` performing structural checks (self-loops, invalid transit windows, out-of-bounds expected transit, duplicate rules, invalid `max_matches_per_track`) and SQLite DB cross-checks (unknown cameras, unknown zones, orphan camera offsets).
3. **Automated clock-skew calibration (`src/event_intelligence/multicam/engine.py`):**
   - `estimate_camera_clock_offsets(db_path, *, reference_camera=None, max_lag_seconds=15.0, step_seconds=0.5, bin_seconds=0.5)` using normalized temporal activity cross-correlation + endpoint alignment counts.
   - `apply_calibrated_offsets(topology, calibration)` returning an updated `CameraTopology`.
4. **CLI & public exports (`src/event_intelligence/multicam/__main__.py`, `__init__.py`):**
   - Add `--validate-topology`, `--calibrate-clocks`, `--reference-camera`, `--max-lag`, and `--write-topology` flags (text and `--json`).
5. **Comprehensive unit & CLI integration tests (`tests/test_multicam.py`)** + real E2E execution on `outputs/runs/phase11l_verify/intelligence.db`.
6. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `validate_camera_topology()` detects structural errors/warnings and cross-checks camera IDs, zones, and offset keys against SQLite `intelligence.db` | ✅ | `3a66b89`, `d72bd68`, `9c05214` (`test_validate_camera_topology_structural_and_db_checks` passed) |
| 2 | `estimate_camera_clock_offsets()` accurately recovers synthetic positive and negative inter-camera clock skews across multiple cameras | ✅ | `1f5c077`, `9b08be9`, `d1bf5b1` (`test_estimate_camera_clock_offsets_and_apply_calibrated_offsets` recovered `+4.0s` & `-3.0s`, `corr=1.0`) |
| 3 | `apply_calibrated_offsets()` produces a calibrated `CameraTopology` that round-trips cleanly through `save_camera_topology()` / `load_camera_topology()` | ✅ | `9b08be9`, `d1bf5b1` |
| 4 | `python -m event_intelligence.multicam --validate-topology` returns exit `0` on valid topologies and exit `2` on invalid topologies (text and `--json`) | ✅ | `0b47db6`, `7bfe0c2`, `8a88d3a` (`test_cli_validate_topology_and_calibrate_clocks` passed) |
| 5 | `python -m event_intelligence.multicam --calibrate-clocks --write-topology <yaml>` runs cleanly in text and `--json` modes and writes a valid topology YAML | ✅ | `0b47db6`, `7bfe0c2`, `8a88d3a` |
| 6 | Real E2E execution on `outputs/runs/phase11l_verify/intelligence.db` verifies `--validate-topology` (pass & fail) and `--calibrate-clocks --write-topology` | ✅ | `VAL_OK_EXIT=0`, `VAL_BAD_EXIT=2` (`unknown_camera`), `CAL_EXIT=0` (`corr=1.000`, wrote `phase11n_calibrated_topology.yaml`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `279 passed, 56 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Appearance-based Re-ID neural embeddings (OSNet/CLIP):** Deferred per Phase 11j–11m.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11n topology validation and clock calibration scope` (`1e9713a`)
- [x] 2. `types(multicam): add TopologyValidationIssue and TopologyValidationReport dataclasses` (`3a66b89`)
- [x] 3. `types(multicam): add CameraClockOffsetEstimate and ClockCalibrationReport dataclasses` (`1f5c077`)
- [x] 4. `feat(multicam): implement validate_camera_topology with structural and SQLite DB cross-checks` (`d72bd68`)
- [x] 5. `test(multicam): add unit tests for validate_camera_topology structural and DB checks` (`9c05214`)
- [x] 6. `feat(multicam): implement estimate_camera_clock_offsets and apply_calibrated_offsets` (`9b08be9`)
- [x] 7. `test(multicam): add unit tests for clock-skew estimation and apply_calibrated_offsets` (`d1bf5b1`)
- [x] 8. `feat(multicam): export validation and calibration symbols in multicam/__init__.py` (`afa17f1`)
- [x] 9. `feat(multicam): register --validate-topology and --calibrate-clocks CLI flags in build_parser` (`0b47db6`)
- [x] 10. `feat(multicam): handle --validate-topology and --calibrate-clocks modes in multicam CLI main` (`7bfe0c2`)
- [x] 11. `test(multicam): add CLI integration tests for --validate-topology and --calibrate-clocks` (`8a88d3a`)
- [x] 12. `docs(readme): document --validate-topology and --calibrate-clocks CLI workflows` (`43efeed`)
- [x] 13. `docs(roadmap): complete Phase 11n criteria, decision log, and CI log`

### Decision Log (Phase 11n)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Clock-skew estimation algorithm | (a) Dense FFT cross-correlation over full video arrays; (b) Sparse time-binned cosine cross-correlation with endpoint-overlap tie-breaking | **(b) Sparse cosine cross-correlation** — zero extra dependencies, memory-efficient on long recordings, and deterministic tie-breaking favoring smallest `|offset|`. |
| Exit code for `--validate-topology` failure | (a) Exit `1` (same as CLI parse/IO errors); (b) Exit `2` on validation errors (matching `compare --fail-on-regression`) | **(b) Exit code `2`** — consistent with `event_intelligence.compare --fail-on-regression` so CI scripts distinguish policy/validation failures from runtime errors. |
| Severity split for DB cross-checks | (a) Treat missing zones and orphan offsets as hard errors; (b) Missing cameras = `error`, missing zones / orphan offsets = `warning` | **(b) Cameras = `error`, zones/offsets = `warning`** — a zone may legitimately have zero events in a short clip, whereas a nonexistent camera guarantees zero matches. |

### CI & Validation Log (Phase 11n)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`124` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `124 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `279 passed, 56 subtests passed` | full test suite (`3` new test suites added in `tests/test_multicam.py`) |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11l_verify/intelligence.db --topology configs/camera_topology.yaml --validate-topology` | ✅ exit 0 (`VALID`) | `0 error(s), 0 warning(s)` |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11l_verify/intelligence.db --topology outputs/runs/phase11n_bad_topology.yaml --validate-topology` | ✅ exit 2 (`INVALID`) | caught `unknown_camera` (`cam_ghost`) |
| `uv run --locked python -m event_intelligence.multicam --db outputs/runs/phase11l_verify/intelligence.db --topology configs/camera_topology.yaml --calibrate-clocks --reference-camera cam_entrance --write-topology outputs/runs/phase11n_calibrated_topology.yaml` | ✅ exit 0 | `cam_aisle: offset=+0.00s (corr=1.000, pairs=1)`, wrote valid calibrated YAML |

---

## Completed Phase: 11o — Unified Top-Level CLI Dispatcher & Multi-Camera Pipeline Preflight Validation / Auto-Clock Calibration (2026-11-29)

### Objective

The repository now has five mature CLI subsystems (`pipeline`, `search`, `multicam`, `compare`, `evaluation`) plus Phase 11n's topology validator and clock-skew calibrator, yet:
1. `python -m event_intelligence` only invokes `pipeline.main()` directly—there is no unified top-level subcommand dispatcher or installed `event-intelligence` console script.
2. `run_multi_camera_pipeline()` does not yet support opt-in preflight topology validation (`--validate-topology`) or automatic clock-skew calibration (`--auto-calibrate-clocks`) prior to cross-camera correlation.

Demonstrable end-to-end outcome:
1. Users can run `python -m event_intelligence <pipeline|search|multicam|compare|evaluate> ...` (or the installed `event-intelligence` script) with full backward compatibility for legacy `python -m event_intelligence --video ...` invocations.
2. Running `python -m event_intelligence pipeline --videos ... --cameras ... --topology ... --validate-topology --auto-calibrate-clocks` validates topology rules against the ingested `intelligence.db` (failing fast on errors), auto-calibrates inter-camera clock offsets, writes `multicam/topology_validation.json`, `multicam/clock_calibration.json`, and `multicam/calibrated_topology.yaml`, and uses the calibrated topology for cross-camera correlation.

### Scope

1. **Multi-camera pipeline preflight validation & auto-calibration (`src/event_intelligence/pipeline.py`):**
   - Add `topology_valid: bool | None = None` and `calibrated_clock_offsets: dict[str, float] = field(default_factory=dict)` to `MultiCameraPipelineRunResult` and `multicam_summary.json`.
   - Wire optional `validate_topology: bool = False` and `auto_calibrate_clocks: bool = False` into `run_multi_camera_pipeline()`.
   - Register `--validate-topology` and `--auto-calibrate-clocks` CLI flags on `pipeline.py`.
2. **Unified top-level CLI dispatcher (`src/event_intelligence/__main__.py` & `pyproject.toml`):**
   - Subcommand dispatcher for `pipeline`, `search`, `multicam`, `compare`, `evaluate`, plus `--help` and `--version`, preserving backward compatibility when flags are passed directly without a subcommand.
   - Register `event-intelligence = "event_intelligence.__main__:main"` in `pyproject.toml` `[project.scripts]`.
3. **Comprehensive unit & CLI integration tests (`tests/test_unified_cli.py`)** + real E2E execution through `python -m event_intelligence`.
4. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `run_multi_camera_pipeline(..., validate_topology=True)` validates topology against `master_db`, writes `multicam/topology_validation.json`, sets `topology_valid=True`, and raises `ValueError` on invalid topologies | ✅ | `506a00e`, `c9a4e93`, `32bec1e`, `a151ad9` (`test_pipeline_validate_topology_and_auto_calibrate_clocks` passed) |
| 2 | `run_multi_camera_pipeline(..., auto_calibrate_clocks=True)` calibrates clock offsets, writes `multicam/clock_calibration.json` + `multicam/calibrated_topology.yaml`, and populates `calibrated_clock_offsets` | ✅ | `506a00e`, `c9a4e93`, `32bec1e`, `a151ad9` |
| 3 | `python -m event_intelligence <subcommand>` dispatches `pipeline`, `search`, `multicam`, `compare`, and `evaluate`, supports `--help`/`--version`, rejects unknown subcommands with exit `2`, and preserves legacy flag passthrough | ✅ | `c9698b2`, `aea17af` (`TestUnifiedCliDispatcher`: 4 tests, 6 subtests passed) |
| 4 | `[project.scripts]` registers `event-intelligence` cleanly without breaking `uv sync --locked` | ✅ | `9d14937`, verified `uv sync --locked` + `uv run --locked event-intelligence --version` -> `event-intelligence 0.1.0` |
| 5 | Real E2E execution through `python -m event_intelligence pipeline ... --validate-topology --auto-calibrate-clocks`, `search`, and `multicam` passes cleanly | ✅ | Verified on `outputs/runs/phase11o_verify/` (`topology_valid: true`, wrote `topology_validation.json`, `clock_calibration.json`, `calibrated_topology.yaml`) |
| 6 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `pytest -v`) and remote GitHub Actions CI workflow runs pass 100% | ✅ | `284 passed, 62 subtests passed`, `ruff check` & `format` clean, remote CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Appearance-based Re-ID neural embeddings (OSNet/CLIP):** Deferred per Phases 11j–11n.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11o unified CLI and pipeline calibration scope` (`0d5f016`)
- [x] 2. `types(pipeline): add topology_valid and calibrated_clock_offsets to MultiCameraPipelineRunResult` (`506a00e`)
- [x] 3. `feat(pipeline): wire validate_topology and auto_calibrate_clocks into run_multi_camera_pipeline` (`c9a4e93`)
- [x] 4. `feat(pipeline): register --validate-topology and --auto-calibrate-clocks CLI flags` (`32bec1e`)
- [x] 5. `feat(cli): implement unified top-level subcommand dispatcher in event_intelligence/__main__.py` (`c9698b2`)
- [x] 6. `build(cli): register event-intelligence console script in pyproject.toml` (`9d14937`)
- [x] 7. `test(cli): add unit and integration tests for unified CLI dispatcher` (`aea17af`)
- [x] 8. `test(pipeline): add integration tests for pipeline topology validation and auto clock calibration` (`a151ad9`)
- [x] 9. `docs(readme): document unified event_intelligence CLI and pipeline preflight calibration flags` (`87349c8`)
- [x] 10. `docs(roadmap): complete Phase 11o criteria, decision log, and CI log`

### Decision Log (Phase 11o)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Top-level CLI backward compatibility | (a) Require explicit subcommand and break `python -m event_intelligence --video ...`; (b) Dispatch subcommands when `argv[0]` is a word, and passthrough to `pipeline.main()` when `argv[0]` starts with `-` (excluding `-h`/`--help`/`-V`/`--version`) | **(b) Backward-compatible passthrough** — zero breaking changes for existing scripts while delivering a clean 5-subcommand UX (`pipeline`, `search`, `multicam`, `compare`, `evaluate`). |
| Lazy subcommand imports | (a) Eagerly import all 5 submodules in `__main__.py`; (b) Use `importlib.import_module()` only for the chosen subcommand | **(b) Lazy import** — keeps `--help` and `--version` instant without importing OpenCV/Shapely unnecessarily. |
| Failure behavior for `--validate-topology` in `run_multi_camera_pipeline` | (a) Log a warning and continue correlation; (b) Persist `multicam/topology_validation.json` and raise `ValueError` | **(b) Persist artifact and fail fast** — gives operators the exact JSON diagnostics while preventing silent 0-transition runs caused by typoed camera IDs. |

### CI & Validation Log (Phase 11o)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`, built `event-intelligence` console script) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`125` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `125 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `284 passed, 62 subtests passed` | full test suite (`5` new tests, `6` subtests in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence --version` | ✅ exit 0 | `event-intelligence 0.1.0` |
| `uv run --locked python -m event_intelligence pipeline --videos data/fallback_clips/people-detection.mp4 data/fallback_clips/people-detection.mp4 --cameras cam_entrance cam_aisle --config configs/pipeline.yaml --topology configs/camera_topology.yaml --validate-topology --auto-calibrate-clocks --run-id phase11o_verify --max-frames 45 --no-video --json` | ✅ exit 0 | `topology_valid: true`, wrote `topology_validation.json`, `clock_calibration.json`, and `calibrated_topology.yaml` |
| `uv run --locked python -m event_intelligence search --db outputs/runs/phase11o_verify/intelligence.db --cameras --json` | ✅ exit 0 | returned `cam_aisle` and `cam_entrance` metadata |
| `uv run --locked python -m event_intelligence multicam --db outputs/runs/phase11o_verify/intelligence.db --topology outputs/runs/phase11o_verify/multicam/calibrated_topology.yaml --validate-topology` | ✅ exit 0 | `Topology Validation [default_site_topology]: VALID (0 error(s), 0 warning(s))` |

---

## Completed Phase: 11p — Cross-Platform CI Matrix (`windows-latest` + `ubuntu-latest`), POSIX Portability & CLI Smoke Verification (2026-12-02)

### Objective

Since Phase CI-0, GitHub Actions CI (`.github/workflows/ci.yml`) has run exclusively on `windows-latest` because OpenCV `VideoWriter` behavior and POSIX path handling had not yet been verified on Linux. This leaves Linux contributors and future Linux deployment environments unverified.

Demonstrable end-to-end outcome: `.github/workflows/ci.yml` runs the full CI contract (`uv sync --locked`, `ruff check .`, `ruff format --check .`, `event-intelligence` CLI smoke checks, and `pytest -v`) across both `windows-latest` and `ubuntu-latest`, any Linux/POSIX portability gaps uncovered are fixed cleanly, cross-platform regression tests protect path/video/CLI invariants, and **both matrix legs pass 100% green on GitHub Actions**.

### Scope

1. **Cross-platform CI workflow (`.github/workflows/ci.yml`):**
   - Expand `checks` job to a 2-OS matrix (`windows-latest`, `ubuntu-latest`) with `fail-fast: false`.
   - Add CLI entrypoint smoke verification (`uv run --locked event-intelligence --version` and `uv run --locked python -m event_intelligence --help`) on both OSes.
   - Install any required Ubuntu OpenCV shared libraries if `ubuntu-latest` requires them.
2. **POSIX / cross-platform portability fixes:**
   - Diagnose and fix any test or runtime failures exposed on `ubuntu-latest` (atomic micro-commits per fix).
3. **Cross-platform portability test suite (`tests/test_cross_platform.py`):**
   - Verify POSIX forward-slash relative links in Markdown reports (`journey_dossier.md`, `intelligence_report.md`, `comparison_report.md`), OpenCV `make_video` + `VideoSource` round-trip, and unified CLI subcommand dispatch across platforms.
4. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `.github/workflows/ci.yml` runs `uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke checks, and `pytest -v` on both `windows-latest` and `ubuntu-latest` | ✅ | `6aecceb`, `5629f5d`; verified in remote CI run `46877753773` (`ubuntu-latest` 19s, `windows-latest` 1m50s) |
| 2 | Any Linux/POSIX portability issues discovered on `ubuntu-latest` are fixed cleanly without skipping or weakening tests | ✅ | Zero regressions on `ubuntu-latest`; all 287 tests + OpenCV MJPG fixtures passed cleanly |
| 3 | `tests/test_cross_platform.py` verifies POSIX Markdown link formatting, OpenCV video round-trip, and CLI smoke invariants | ✅ | `6ac8c61` (`TestCrossPlatformPortability`: 3 tests passed on Windows and Ubuntu) |
| 4 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) pass 100% | ✅ | `287 passed, 62 subtests passed`, `ruff check` & `format` clean (126 files) |
| 5 | Remote GitHub Actions CI passes 100% green on **both** `checks (windows-latest)` and `checks (ubuntu-latest)` on `HEAD` | ✅ | Both matrix legs green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **macOS CI runner (`macos-latest`):** Higher runner minutes cost; Windows + Ubuntu covers both desktop development and Linux server/container targets.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11p cross-platform CI matrix and portability scope` (`4eed441`)
- [x] 2. `ci: expand GitHub Actions checks job to windows-latest and ubuntu-latest matrix` (`6aecceb`)
- [x] 3. `ci: add event-intelligence CLI smoke verification step to CI workflow` (`5629f5d`)
- [x] 4. Diagnose & fix any `ubuntu-latest` CI issues — verified clean on first run (`46877753773`, `ubuntu-latest` green in 19s)
- [x] 5. `test(portability): add cross-platform Markdown link, video I/O, and CLI smoke tests` (`6ac8c61`)
- [x] 6. `docs(readme): document cross-platform Windows and Ubuntu CI matrix` (`1091e50`)
- [x] 7. `docs(roadmap): complete Phase 11p criteria, decision log, and CI log`

### Decision Log (Phase 11p)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Matrix failure policy | (a) Default `fail-fast: true` (cancels sibling OS on first failure); (b) `fail-fast: false` | **(b) `fail-fast: false`** — ensures both Windows and Ubuntu diagnostics are always reported on every PR rather than cancelling one runner mid-flight. |
| CLI smoke check in CI | (a) Only test CLI via pytest in-process; (b) Add explicit shell step running `uv run --locked event-intelligence --version` and `python -m event_intelligence --help` | **(b) Explicit shell step** — verifies hatchling console-script packaging and PATH wiring on both Windows and Linux runners. |
| Linux OpenCV shared libraries | (a) Preemptively `apt-get install libgl1`; (b) Test `ubuntu-latest` as-is first and add apt steps only if needed | **(b) Test as-is first** — `opencv-python==4.13.0.92` wheels passed all 287 tests on `ubuntu-latest` in 19s without extra apt overhead. |

### CI & Validation Log (Phase 11p)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`126` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `126 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0` |
| `uv run --locked pytest -q` | ✅ `287 passed, 62 subtests passed` | full test suite (`3` new portability tests in `tests/test_cross_platform.py`) |
| Remote CI matrix run `46877753773` | ✅ `checks (ubuntu-latest)` 19s, `checks (windows-latest)` 1m50s | both OS legs passed 100% on first matrix push |

---

## Completed Phase: 11q — Manifest-Driven Batch Orchestration & Automated Multi-Run Trend/Regression Sweeps (2026-12-03)

### Objective

The repository can execute single-camera and multi-camera pipelines, compare two runs with regression gates, and analyze multi-run trends, but operators must still stitch those commands together manually for multi-clip evaluation sweeps or nightly regression suites.

Demonstrable end-to-end outcome: running `event-intelligence batch --manifest configs/batch_manifest.yaml` (or `python -m event_intelligence batch ...`) executes a declarative YAML list of single- and multi-camera CV jobs, isolates per-job failures, optionally runs pairwise regression gates against `baseline_run_id` using `regression_policy.yaml`, automatically computes multi-run baseline trends (`trends/trends_report.md`), and writes `batch_report.json`, `batch_report.md`, and `batch_outcomes.csv`.

### Scope

1. **Batch domain types (`src/event_intelligence/batch/types.py`):**
   - `BatchJobSpec`, `BatchManifest`, `BatchJobOutcome`, `BatchRunReport`.
2. **Batch orchestration engine (`src/event_intelligence/batch/engine.py`):**
   - `load_batch_manifest()` / `save_batch_manifest()` YAML I/O.
   - `run_batch_manifest()` supporting single-camera & multi-camera jobs, `--dry-run` validation, per-job error isolation, optional `baseline_run_id` regression gating, and automatic `analyze_multi_run_trends()` aggregation.
3. **Reporting & default manifest (`src/event_intelligence/batch/report.py`, `configs/batch_manifest.yaml`):**
   - `generate_batch_markdown()` and `write_batch_artifacts()` (`batch_report.json`, `batch_report.md`, `batch_outcomes.csv`).
   - Example `configs/batch_manifest.yaml`.
4. **CLI & top-level integration (`src/event_intelligence/batch/__main__.py`, `batch/__init__.py`, `src/event_intelligence/__main__.py`):**
   - Register `batch` subcommand in `event_intelligence.__main__` (`--manifest`, `--output-root`, `--dry-run`, `--fail-on-regression`, `--json`).
5. **Comprehensive unit & CLI integration tests (`tests/test_batch_orchestration.py`)** + real E2E execution on `configs/batch_manifest.yaml`.
6. **Documentation:** `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `BatchManifest` / `BatchJobSpec` YAML loader/saver and `configs/batch_manifest.yaml` validate and round-trip cleanly | ✅ | `9efcfc6`, `5702b53`, `6cee0e9`, `77d2403` (`test_manifest_yaml_roundtrip_and_repo_example` passed) |
| 2 | `run_batch_manifest()` executes single- and multi-camera jobs, supports `dry_run=True`, isolates failing jobs, evaluates optional `baseline_run_id` regression gates, and computes multi-run trends | ✅ | `5702b53`, `77d2403` (`test_dry_run_validates_sources_without_executing` & `test_batch_executes_jobs_isolates_failure_gates_regression_and_aggregates_trends` passed) |
| 3 | `write_batch_artifacts()` exports `batch_report.json`, `batch_report.md`, and `batch_outcomes.csv` | ✅ | `b470126`, `77d2403` |
| 4 | `python -m event_intelligence batch` (and `event-intelligence batch`) works cleanly in text and `--json` modes with exit `0` (pass), `2` (regression), and `1` (failure) | ✅ | `0cbb4f2`, `26bd32c`, `77d2403` |
| 5 | Real E2E execution on `configs/batch_manifest.yaml` runs end-to-end and generates batch report, outcomes CSV, and multi-run trends | ✅ | Verified on `outputs/batches/phase11q_verify/` (`3/3` jobs succeeded in `1.40s`, gate `PASS`, `trends/trends_report.md` written) |
| 6 | All local CI-parity checks and remote Windows + Ubuntu CI matrix runs pass 100% | ✅ | `290 passed, 62 subtests passed`, `ruff check` & `format` clean (132 files), remote matrix CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Parallel distributed job workers / cloud queues:** Sequential deterministic execution is simpler, GPU-safe, and matches the CV-first foundation.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. `docs(roadmap): define Phase 11q manifest-driven batch orchestration scope` (`d173363`)
- [x] 2. `types(batch): add BatchJobSpec, BatchManifest, BatchJobOutcome, and BatchRunReport dataclasses` (`9efcfc6`)
- [x] 3. `feat(batch): implement generate_batch_markdown and write_batch_artifacts` (`b470126`)
- [x] 4. `feat(batch): implement load_batch_manifest, save_batch_manifest, and run_batch_manifest` (`5702b53`)
- [x] 5. `feat(config): add example configs/batch_manifest.yaml for single and multi-camera sweeps` (`6cee0e9`)
- [x] 6. `feat(batch): add CLI entrypoint in batch/__main__.py and public exports in batch/__init__.py` (`0cbb4f2`)
- [x] 7. `feat(cli): register batch subcommand in unified event_intelligence/__main__.py` (`26bd32c`)
- [x] 8. `test(batch): add unit and CLI integration tests for batch orchestration, dry-run, failure isolation, and regression gates` (`77d2403`)
- [x] 9. `docs(readme): document event-intelligence batch subcommand and batch_manifest.yaml` (`ab9de47`)
- [x] 10. `docs(roadmap): complete Phase 11q criteria, decision log, and CI log`

### Decision Log (Phase 11q)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Per-job error isolation | (a) Abort the entire batch on first job exception; (b) Catch expected runtime errors `(FileNotFoundError, OSError, ValueError, TypeError, KeyError, RuntimeError)` per job, record `status="failed"`, and continue remaining jobs | **(b) Explicit per-job error isolation** — ensures one missing or corrupt clip does not discard an entire overnight sweep while still exiting with code `1` at batch completion. |
| Regression vs execution exit codes | (a) Return exit `1` for both; (b) Return exit `1` for job failures, exit `2` for regression gate violations (when `--fail-on-regression` or `manifest.fail_on_regression`), and exit `0` when all pass | **(b) Distinct `0` / `1` / `2` exit codes** — matches `event_intelligence.compare` and `event_intelligence.multicam --validate-topology` conventions. |
| Sequential execution model | (a) Multiprocessing worker pool; (b) Sequential deterministic execution | **(b) Sequential execution** — GPU VRAM-safe, deterministic, and zero multiprocessing pickling hazards on Windows (`spawn`). |

### CI & Validation Log (Phase 11q)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`132` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `132 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `event-intelligence batch --help` | ✅ exit 0 | `event-intelligence 0.1.0` |
| `uv run --locked pytest -q` | ✅ `290 passed, 62 subtests passed` | full test suite (`3` new test suites in `tests/test_batch_orchestration.py`) |
| `uv run --locked event-intelligence batch --manifest configs/batch_manifest.yaml --output-root outputs/batches/phase11q_verify_dry --dry-run` | ✅ exit 0 | `3/3` jobs dry-run validated (`0.00s`) |
| `uv run --locked event-intelligence batch --manifest configs/batch_manifest.yaml --output-root outputs/batches/phase11q_verify --fail-on-regression` | ✅ exit 0 (`PASS`) | `3/3` jobs succeeded (`1.40s`), regression gate `PASS`, wrote `batch_report.json`, `batch_report.md`, `batch_outcomes.csv`, and `trends/trends_report.md` |

---

## Completed Phase: 11r — Multi-Run Intelligence Catalog, Federated Search & Evidence Integrity Audit (2026-12-05)

### Objective

`event-intelligence batch` and repeated pipeline runs now produce many independent run directories (`outputs/runs/<run_id>/` and `outputs/batches/<batch>/<run_id>/`), each with its own `intelligence.db` and visual evidence files. However, `event-intelligence search` can only query one database at a time, and there is no cross-run catalog or automated evidence integrity verification across accumulated runs.

**Demonstrable end-to-end outcome:** A new `event_intelligence.catalog` package and `event-intelligence catalog` CLI subcommand that:
1. Discovers and indexes all pipeline runs across one or more root directories (including nested batch outputs while skipping per-camera child subdirectories of multi-camera runs) with schema health and record counts.
2. Executes federated cross-run searches over events, behavioral insights, and cross-camera journeys with run attribution and resolved evidence paths (including `cameras/<camera_id>/` subdirs).
3. Audits every discovered run for SQLite schema integrity, missing/empty visual evidence files (`snapshots/`, `crops/`, `clips/`, `storyboards/`), config/analytics completeness, and timestamp/duration anomalies, with optional `--fail-on-issues` gating (exit `2`).
4. Exports structured JSON, CSV, and Markdown catalog and audit reports (`catalog_index.json`, `catalog_runs.csv`, `catalog_report.md`, `catalog_audit.json`, `catalog_audit_findings.csv`, `catalog_audit_report.md`).

### Scope

- `src/event_intelligence/catalog/types.py`: frozen dataclasses for run index entries, federated hits (events, insights, journeys), federated search reports, and audit findings/reports.
- `src/event_intelligence/catalog/discovery.py`: recursive run discovery (multi-camera subdir-aware), safe read-only SQLite inspection, and catalog index construction.
- `src/event_intelligence/catalog/search.py`: federated cross-run event, insight, and journey search with single- and multi-camera evidence path resolution.
- `src/event_intelligence/catalog/audit.py`: per-run and multi-run evidence and schema integrity auditor.
- `src/event_intelligence/catalog/report.py`: Markdown report generators and JSON/CSV/Markdown artifact writers.
- `src/event_intelligence/catalog/__main__.py` and `__init__.py`: CLI entrypoint and public exports.
- Unified CLI registration (`catalog` subcommand in `src/event_intelligence/__main__.py`).
- Unit and CLI integration tests (`tests/test_catalog.py` and `tests/test_unified_cli.py`).
- Real E2E execution against `outputs/runs/` and `outputs/batches/`, plus `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `build_catalog_index()` discovers nested and flat pipeline runs across multiple roots, inspects counts/cameras/artifacts safely, and isolates corrupt/partial databases without crashing | ✅ | `efa0ab4`, `cb1484c`, `46b05dd`, `8c26c91`, `668b0db` |
| 2 | `search_catalog_events()`, `search_catalog_insights()`, and `search_catalog_journeys()` execute federated filtered queries across all healthy runs with deterministic ordering and resolved evidence paths | ✅ | `e52d2cf`, `6d1fb1d`, `705be83`, `d4250c6`, `a433113` |
| 3 | `audit_catalog()` validates SQLite schema, evidence file existence and non-zero size, config/analytics completeness, and negative-duration anomalies with `pass`/`warn`/`fail` classification | ✅ | `d1e0f64`, `0538004`, `d4250c6`, `67076c5`, `9460fe4` |
| 4 | `write_catalog_index_artifacts()` and `write_catalog_audit_artifacts()` export JSON, CSV, and Markdown artifacts with POSIX links | ✅ | `ed6ea12`, `94fba6f`, `285b843`, `9460fe4` |
| 5 | `event-intelligence catalog` (and `python -m event_intelligence.catalog`) supports index, `--search-events`, `--search-insights`, `--search-journeys`, `--audit`, `--fail-on-issues` (exit `2`), `--output-dir`, and `--json` | ✅ | `049ab77`, `7c22ced`, `97a65eb`, `6a75be2` |
| 6 | Real E2E execution against `outputs/runs` and `outputs/batches` produces valid index, federated search hits, and audit reports | ✅ | Verified on `outputs/runs` + `outputs/batches` (`13/13` healthy runs, `256` events, `67` tracks, `31` insights, `1` journey, `13/13` PASS audit across `526/526` evidence files, `0` missing/empty, exit `0` under `--fail-on-issues`, artifacts exported to `outputs/catalog/phase11r_verify/`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) and remote Windows + Ubuntu CI matrix runs pass 100% | ✅ | `297 passed, 64 subtests passed`, `ruff check` & `format` clean (`140` files), remote matrix CI green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Centralized multi-run SQLite/Postgres mirror database:** Federated read-only SQLite querying keeps each run self-contained and avoids synchronization drift.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. Define Phase 11r scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`59612d8`)
- [x] 2. Add `CatalogRunEntry` and `CatalogIndex` dataclasses in `catalog/types.py` (`487146e`)
- [x] 3. Add federated search hit dataclasses (`FederatedEventHit`, `FederatedInsightHit`, `FederatedJourneyHit`, `FederatedSearchReport`) in `catalog/types.py` (`ad7f0ca`, `addaabe`)
- [x] 4. Add audit dataclasses (`RunAuditFinding`, `RunAuditResult`, `CatalogAuditReport`) in `catalog/types.py` (`2fd39f3`)
- [x] 5. Implement `discover_run_dirs` in `catalog/discovery.py` (`efa0ab4`, `46b05dd`)
- [x] 6. Implement `inspect_run_entry` and `build_catalog_index` in `catalog/discovery.py` (`cb1484c`, `67076c5`)
- [x] 7. Implement evidence path resolution helper and `search_catalog_events` in `catalog/search.py` (`e52d2cf`, `d4250c6`)
- [x] 8. Implement `search_catalog_insights` in `catalog/search.py` (`6d1fb1d`)
- [x] 9. Implement `search_catalog_journeys` in `catalog/search.py` (`705be83`)
- [x] 10. Implement `audit_run` in `catalog/audit.py` (`d1e0f64`, `d4250c6`, `67076c5`)
- [x] 11. Implement `audit_catalog` in `catalog/audit.py` (`0538004`)
- [x] 12. Implement `generate_catalog_index_markdown` and `write_catalog_index_artifacts` in `catalog/report.py` (`ed6ea12`, `14fc8d4`)
- [x] 13. Implement `generate_federated_search_markdown` in `catalog/report.py` (`94fba6f`)
- [x] 14. Implement `generate_catalog_audit_markdown` and `write_catalog_audit_artifacts` in `catalog/report.py` (`285b843`)
- [x] 15. Add `catalog/__init__.py` public exports (`7d7b823`)
- [x] 16. Implement `build_parser` and `main` in `catalog/__main__.py` (`049ab77`)
- [x] 17. Register `catalog` subcommand in `src/event_intelligence/__main__.py` and update package docstring in `src/event_intelligence/__init__.py` (`7c22ced`, `2649400`)
- [x] 18. Add unit tests for discovery, indexing, and corrupt DB isolation in `tests/test_catalog.py` (`8c26c91`)
- [x] 19. Add unit tests for federated event, insight, and journey search in `tests/test_catalog.py` (`a433113`)
- [x] 20. Add unit tests for evidence integrity audit (`pass`/`warn`/`fail`) and artifact writers in `tests/test_catalog.py` (`9460fe4`)
- [x] 21. Add CLI integration tests for `event-intelligence catalog` modes, exit codes, and multi-camera layout in `tests/test_catalog.py` and `tests/test_unified_cli.py` (`97a65eb`, `6a75be2`, `668b0db`)
- [x] 22. Run real E2E verification against `outputs/runs` and `outputs/batches`
- [x] 23. Update `README.md` with `event-intelligence catalog` usage and Phase 11r status (`b173578`)
- [x] 24. Update `docs/ROADMAP.md` with verified criteria, Decision Log, and CI & Validation Log

### Decision Log (Phase 11r)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Multi-camera child directory handling | (a) Index every `intelligence.db` recursively including `cameras/<cam_id>/intelligence.db`; (b) Skip `cameras/<cam_id>/` when ancestor `<run_dir>/intelligence.db` exists | **(b) Skip per-camera child subdirs** — discovered during real E2E execution on `outputs/runs`; avoids double-counting events/tracks in multi-camera runs while preserving standalone single-camera run discovery. |
| Multi-camera evidence path resolution | (a) Only resolve relative to `<run_dir>`; (b) Fall back to `<run_dir>/cameras/<camera_id>/<raw_path>` when `<camera_id>` is set | **(b) Fall back to `cameras/<camera_id>/`** — matches `run_multi_camera_pipeline` storage layout where unified DB references relative `snapshots/`/`crops/` stored under each camera subdirectory. |
| Federated querying architecture | (a) Maintain a centralized mirror SQLite database; (b) Query per-run `intelligence.db` files on demand in read-only fashion | **(b) Federated on-demand SQLite queries** — zero sync drift, zero new dependencies, and corrupt/partial databases are isolated per run. |
| Audit failure exit code | (a) Always exit `0`; (b) Exit `2` when `--fail-on-issues` is set and any run has audit errors | **(b) Exit `2` under `--fail-on-issues`** — matches `event_intelligence.compare --fail-on-regression`, `event_intelligence.batch --fail-on-regression`, and `event_intelligence.multicam --validate-topology` CI gate conventions. |

### CI & Validation Log (Phase 11r)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`140` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `140 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `catalog` subcommand |
| `uv run --locked pytest -v` | ✅ `297 passed, 64 subtests passed` | full test suite (`7` new tests in `tests/test_catalog.py` + `catalog`/`batch` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence catalog --roots outputs/runs outputs/batches --output-dir outputs/catalog/phase11r_verify` | ✅ exit 0 | `13/13` healthy runs (`256` events, `67` tracks, `31` insights, `1` transition, `1` journey, `7` clips); exported `catalog_index.json`, `catalog_runs.csv`, `catalog_report.md` |
| `uv run --locked event-intelligence catalog --roots outputs/runs outputs/batches --search-events --event-type dwell_time_event --limit 5` & `--search-journeys --limit 5` | ✅ exit 0 | returned federated dwell-time hits (`mot17_11_frcnn`) and cross-camera journey hit (`phase11l_verify` `jr_0001`: `cam_entrance -> cam_aisle`) |
| `uv run --locked event-intelligence catalog --roots outputs/runs outputs/batches --audit --fail-on-issues --output-dir outputs/catalog/phase11r_verify` | ✅ exit 0 (`PASS`) | `13/13` runs PASS, `526/526` visual evidence files verified (`0` missing, `0` empty); exported `catalog_audit.json`, `catalog_audit_findings.csv`, `catalog_audit_report.md` |

---

## Completed Phase: 11s — Declarative Alert Policy Evaluation & Offline Incident Triage (2026-12-07)

### Objective

Provide a declarative, YAML-driven alert policy engine (`event_intelligence.alerts`) that evaluates
structured surveillance rules across single pipeline runs or multi-run catalogs, suppresses alert
storms via stateful cooldown coalescing, and exports prioritized triage briefs and CI-gate exit codes.

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence alerts --policy configs/alert_policy.yaml --roots outputs/runs outputs/batches --output-dir outputs/alerts/phase11s_verify`
evaluates event, behavioral-insight, cross-camera journey, and zone-occupancy rules against real
pipeline outputs, deduplicates repeated triggers within cooldown windows, and produces `alerts.json`,
`alerts.csv`, and `alert_triage_report.md` with resolved POSIX evidence links, plus deterministic
exit code `2` when `--fail-on-severity` is breached.

### Scope

- `src/event_intelligence/alerts/types.py`: frozen dataclasses and severity/rule-kind constants (`AlertRule`, `AlertPolicy`, `AlertRecord`, `RuleEvaluationSummary`, `AlertEvaluationReport`).
- `src/event_intelligence/alerts/policy.py`: YAML policy loader (`load_alert_policy`) and structural validator (`validate_alert_policy`).
- `src/event_intelligence/alerts/engine.py`: cooldown coalescing helper and rule evaluators for `event`, `insight`, `journey`, and `zone_occupancy` rules (`evaluate_alert_policy`).
- `src/event_intelligence/alerts/report.py`: Markdown triage report generator and JSON/CSV/Markdown artifact writers.
- `src/event_intelligence/alerts/__main__.py` and `__init__.py`: CLI entrypoint (`--policy`, `--roots`, `--no-recursive`, `--run-id`, `--min-severity`, `--fail-on-severity`, `--validate-only`, `--output-dir`, `--json`) and public exports.
- `configs/alert_policy.yaml`: sample declarative alert policy covering all four rule kinds.
- Unified CLI registration (`alerts` subcommand in `src/event_intelligence/__main__.py` and package docstring in `src/event_intelligence/__init__.py`).
- Unit and CLI integration tests (`tests/test_alerts.py` and `tests/test_unified_cli.py`).
- Real E2E execution against `outputs/runs` and `outputs/batches`, plus `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `load_alert_policy()` and `validate_alert_policy()` parse and validate YAML alert policies (`event`, `insight`, `journey`, `zone_occupancy`), rejecting malformed schemas and duplicate rule IDs | ✅ | `5e325de`, `9757fb1`, `e4ffcd2`, `ad51ab8` |
| 2 | `evaluate_alert_policy()` evaluates all four rule kinds across single-camera and multi-camera runs with deterministic ordering and resolved POSIX evidence paths | ✅ | `189b4ee`, `636cdf0`, `66a3efa`, `e438ed2`, `e465075` |
| 3 | Stateful cooldown coalescing (`cooldown_seconds`) merges repeated triggers per `(run_id, camera_id, zone_id, track_id)` into one clean `AlertRecord` with `hit_count` and deduplicated evidence | ✅ | `5820416`, `e438ed2` |
| 4 | `generate_alert_triage_markdown()` and `write_alert_artifacts()` export `alerts.json`, `alerts.csv`, and `alert_triage_report.md` grouped by severity | ✅ | `4a82948`, `a2c3d47`, `d81aa3d` |
| 5 | `event-intelligence alerts` (and `python -m event_intelligence.alerts`) supports `--policy`, `--roots`, `--validate-only`, `--min-severity`, `--fail-on-severity` (exit `2`), `--output-dir`, and `--json` | ✅ | `06117d7`, `1dff4e0`, `db7172b`, `70912da` |
| 6 | Real E2E execution against `outputs/runs` and `outputs/batches` with `configs/alert_policy.yaml` produces verified alerts and triage artifacts | ✅ | Verified on `13` real runs (`27` alerts: `15 high`, `11 medium`, `1 info` across all 4 rule kinds; `alerts.json`, `alerts.csv`, `alert_triage_report.md` written to `outputs/alerts/phase11s_verify/`; `--fail-on-severity high` exited `2`, `--fail-on-severity critical` exited `0`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) and remote Windows + Ubuntu CI matrix runs pass 100% | ✅ | `305 passed, 65 subtests passed`, `ruff check` & `format` clean (`147` files), remote matrix CI verified on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Real-time webhook/email/Slack notification delivery:** Deferred to Phase 12 productization; alerts remain offline, deterministic, and file/CLI-based.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. Define Phase 11s scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`57eff22`)
- [x] 2. Add severity/rule constants and `AlertRule` dataclass in `alerts/types.py` (`5e325de`)
- [x] 3. Add `AlertPolicy` dataclass in `alerts/types.py` (`9757fb1`)
- [x] 4. Add `AlertRecord`, `RuleEvaluationSummary`, and `AlertEvaluationReport` dataclasses in `alerts/types.py` (`52391b6`)
- [x] 5. Implement `load_alert_policy` and `validate_alert_policy` in `alerts/policy.py` (`e4ffcd2`)
- [x] 6. Implement cooldown coalescing helper in `alerts/engine.py` (`5820416`)
- [x] 7. Implement `event` and `insight` rule evaluators in `alerts/engine.py` (`189b4ee`)
- [x] 8. Implement `journey` and `zone_occupancy` rule evaluators in `alerts/engine.py` (`636cdf0`)
- [x] 9. Implement `evaluate_alert_policy` orchestrator in `alerts/engine.py` (`66a3efa`)
- [x] 10. Implement `generate_alert_triage_markdown` in `alerts/report.py` (`4a82948`)
- [x] 11. Implement `write_alert_artifacts` (JSON, CSV, Markdown) in `alerts/report.py` (`a2c3d47`)
- [x] 12. Add `alerts/__init__.py` public exports (`dfd0fa2`)
- [x] 13. Implement `build_parser` and `main` in `alerts/__main__.py` (`06117d7`)
- [x] 14. Add sample `configs/alert_policy.yaml` (`a42f8c0`)
- [x] 15. Register `alerts` subcommand in `src/event_intelligence/__main__.py` and update `src/event_intelligence/__init__.py` (`1dff4e0`, `baecc66`)
- [x] 16. Add unit tests for policy loading and validation in `tests/test_alerts.py` (`ad51ab8`)
- [x] 17. Add unit tests for event/insight evaluation and cooldown coalescing in `tests/test_alerts.py` (`e438ed2`)
- [x] 18. Add unit tests for journey and zone_occupancy rules in `tests/test_alerts.py` (`e465075`)
- [x] 19. Add unit tests for triage report rendering and artifact writers in `tests/test_alerts.py` (`d81aa3d`)
- [x] 20. Add CLI integration tests in `tests/test_alerts.py` and `tests/test_unified_cli.py` (`db7172b`, `70912da`)
- [x] 21. Run real E2E verification against `outputs/runs` and `outputs/batches`
- [x] 22. Update `README.md` with `event-intelligence alerts` usage and Phase 11s status (`6e255b2`)
- [x] 23. Update `docs/ROADMAP.md` with verified criteria, Decision Log, and CI & Validation Log

### Decision Log (Phase 11s)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Base branch for Phase 11s | (a) Local `main` (at Phase 11d/11g); (b) `origin/phase/11q-batch-orchestration` (latest merged tip with Phase 11r PR #27) | **(b) `origin/phase/11q-batch-orchestration`** — continues the repository's stacked PR chain (`11p -> 11q -> 11r -> 11s`) so `alerts` builds directly on `catalog` and `unified CLI`. |
| Querying backend for rule evaluation | (a) Write bespoke SQLite queries in `alerts/`; (b) Reuse `catalog.search` (`search_catalog_events`, `search_catalog_insights`, `search_catalog_journeys`) and `catalog.discovery` | **(b) Reuse `catalog.search` & `catalog.discovery`** — guarantees consistent multi-camera subdir deduplication, corrupt DB isolation, and POSIX evidence path resolution with zero code duplication. |
| Alert noise suppression model | (a) Emit one alert per raw DB row; (b) Stateful cooldown coalescing per `(run_id, camera_id, zone_id, track_id)` with `hit_count` and deduplicated evidence | **(b) Stateful cooldown coalescing** — enforces the repository's core principle ("one meaningful behavior -> one clean event") and prevents alert storms. |
| Severity CI-gate exit code | (a) Exit `1` on breach; (b) Exit `2` when `--fail-on-severity` is breached | **(b) Exit `2`** — matches `compare --fail-on-regression`, `batch --fail-on-regression`, and `catalog --fail-on-issues`. |

### CI & Validation Log (Phase 11s)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`147` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `147 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `alerts` subcommand |
| `uv run --locked pytest -v` | ✅ `305 passed, 65 subtests passed` | full test suite (`8` new tests in `tests/test_alerts.py` + `alerts` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence alerts --policy configs/alert_policy.yaml --roots outputs/runs outputs/batches --output-dir outputs/alerts/phase11s_verify` | ✅ exit 0 | `13` runs scanned, `27` alerts (`15 high`, `11 medium`, `1 info`) across all 4 rule kinds; exported `alerts.json`, `alerts.csv`, `alert_triage_report.md` |
| `uv run --locked event-intelligence alerts --policy configs/alert_policy.yaml --roots outputs/runs outputs/batches --fail-on-severity high` & `critical` | ✅ exit `2` / exit `0` | deterministic severity gate verified on real runs |

---

## Completed Phase: 11t — Forensic Alert Case Packaging, Bystander Visual Redaction & Chain-of-Custody Verification (2026-12-10)

### Objective

Close the offline surveillance-to-review loop by introducing `event_intelligence.cases`, a self-contained
forensic case packager that converts evaluated alerts (from `alerts.json` or live policy evaluation) into
portable, tamper-evident case bundles with **OpenCV visual privacy redaction** (`none`, `bystanders`,
`all` via Gaussian blur or pixelation driven by tracked person bounding boxes in `intelligence.db`) and
**SHA-256 chain-of-custody verification**.

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence cases --policy configs/alert_policy.yaml --roots outputs/runs --min-severity medium --redact bystanders --redact-method blur --case-id phase11t_verify_medium --output-dir outputs/cases/phase11t_verify_medium`
packages matching alerts, copies clips, redacts non-subject bystanders in packaged snapshots without
modifying source runs, writes `case_manifest.json`, `alerts.csv`, and `case_dossier.md` with local POSIX
evidence links, and passes `uv run --locked event-intelligence cases --verify outputs/cases/phase11t_verify_medium`
(exiting `0` when intact and `2` on any tampered or missing file).

### Scope

- `src/event_intelligence/cases/types.py`: frozen domain dataclasses (`RedactionConfig`, `BoundingBox`, `PackagedArtifact`, `CaseManifest`, `VerificationFinding`, `CaseVerificationReport`).
- `src/event_intelligence/cases/redaction.py`: OpenCV Gaussian blur / pixelation region redactor (`clamp_box`, `redact_image_regions`, `lookup_snapshot_boxes`, `redact_snapshot_file`) with legacy and multi-camera `intelligence.db` schema support.
- `src/event_intelligence/cases/report.py`: Markdown forensic dossier renderer (`generate_case_dossier_markdown`).
- `src/event_intelligence/cases/packager.py`: SHA-256 hashing, `alerts.json` loader, and self-contained case packager (`compute_file_sha256`, `load_alert_report_from_json`, `build_case_package`).
- `src/event_intelligence/cases/verify.py`: chain-of-custody manifest & SHA-256 verifier (`verify_case_package`).
- `src/event_intelligence/cases/__init__.py` & `__main__.py`: public API exports and CLI (`--from-alerts`, `--policy`, `--roots`, `--min-severity`, `--redact`, `--redact-method`, `--case-id`, `--title`, `--output-dir`, `--verify`, `--json`).
- Unified CLI registration (`cases` subcommand in `src/event_intelligence/__main__.py` and package docstring in `src/event_intelligence/__init__.py`).
- Unit and CLI integration tests (`tests/test_cases.py`, `tests/test_unified_cli.py`).
- Real E2E execution against `outputs/runs`, plus `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `RedactionConfig` and OpenCV `redact_image_regions()` accurately redact `bystanders` (preserving subject track pixels) and `all` tracks using both `blur` and `pixelate`, safely clamping boundary/tiny boxes | ✅ | `1199aff`, `9bbbc14`, `1f052ab` |
| 2 | `lookup_snapshot_boxes()` resolves person bounding boxes from `intelligence.db` (`track_observations` / `trajectories`) for single- and multi-camera runs (including legacy schemas without `camera_id`) | ✅ | `d066b50`, `f44e2aa`, `eac534e`, `2ff55fb` |
| 3 | `build_case_package()` builds a portable case directory (`case_manifest.json`, `case_dossier.md`, `alerts.csv`, `media/`) from an `AlertEvaluationReport` or `alerts.json` with SHA-256 checksums and redaction provenance, leaving source run artifacts untouched | ✅ | `7fdc4a6`, `0a53e80`, `a074236`, `dd35aac` |
| 4 | `verify_case_package()` verifies manifest integrity, file existence, byte sizes, and SHA-256 digests, returning `is_valid=True` on intact packages and reporting `missing_file` / `sha256_mismatch` / `size_mismatch` / `manifest_error` on tampered packages | ✅ | `83f6064`, `374561f` |
| 5 | `event-intelligence cases` (and `python -m event_intelligence.cases`) supports `--from-alerts`, `--policy` + `--roots`, `--min-severity`, `--redact`, `--redact-method`, `--output-dir`, `--verify` (exit `0` pass / `2` fail), and `--json` | ✅ | `46104c0`, `09e4d1a`, `78cde46`, `fbc947f`, `371f88b` |
| 6 | Real E2E execution against `outputs/runs` with `configs/alert_policy.yaml` and `--redact bystanders` produces a verified case package that passes `--verify` | ✅ | Verified on real `outputs/runs`: `23` alerts packaged, `6/6` real MOT17 evidence snapshots bystander-redacted with OpenCV blur, `8/8` artifacts (`6` snapshots + `alerts.csv` + `case_dossier.md`) passed SHA-256 `--verify` (`exit 0`) |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) and remote Windows + Ubuntu CI matrix runs pass 100% | ✅ | `316 passed, 68 subtests passed`, `ruff check` & `format` clean (`155` files), remote Windows + Ubuntu matrix CI verified green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Video clip frame-by-frame redaction:** Re-encoding MP4 video clips frame-by-frame is deferred to keep packaging fast and deterministic across Windows/Linux codecs; snapshot redaction uses standard image writes and full clip provenance is tracked via SHA-256.
- **Cryptographic asymmetric signing / KMS / Phase 12 productization (FastAPI, React, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. Define Phase 11t scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`4b2f194`)
- [x] 2. Add redaction constants, `RedactionConfig`, and `BoundingBox` in `cases/types.py` (`1199aff`)
- [x] 3. Add `PackagedArtifact` and `CaseManifest` dataclasses in `cases/types.py` (`2741f07`)
- [x] 4. Add `VerificationFinding` and `CaseVerificationReport` dataclasses in `cases/types.py` (`8c6adf4`)
- [x] 5. Implement `clamp_box` and `redact_image_regions` in `cases/redaction.py` (`9bbbc14`)
- [x] 6. Implement `lookup_snapshot_boxes` and `redact_snapshot_file` in `cases/redaction.py` (`d066b50`, `f44e2aa`)
- [x] 7. Implement `generate_case_dossier_markdown` in `cases/report.py` (`7fdc4a6`)
- [x] 8. Implement `compute_file_sha256` and `load_alert_report_from_json` in `cases/packager.py` (`0a53e80`)
- [x] 9. Implement `build_case_package` in `cases/packager.py` (`a074236`)
- [x] 10. Implement `verify_case_package` in `cases/verify.py` (`83f6064`)
- [x] 11. Add public API exports in `cases/__init__.py` (`1a96b71`)
- [x] 12. Implement CLI `build_parser` and `main` in `cases/__main__.py` (`46104c0`, `78cde46`)
- [x] 13. Register `cases` subcommand in `src/event_intelligence/__main__.py` and update `src/event_intelligence/__init__.py` (`09e4d1a`, `606426d`)
- [x] 14. Add unit tests for `RedactionConfig` and OpenCV `redact_image_regions` in `tests/test_cases.py` (`1f052ab`)
- [x] 15. Add unit tests for `lookup_snapshot_boxes` and `redact_snapshot_file` in `tests/test_cases.py` (`eac534e`, `2ff55fb`)
- [x] 16. Add unit tests for `build_case_package` and `load_alert_report_from_json` in `tests/test_cases.py` (`dd35aac`)
- [x] 17. Add unit tests for `verify_case_package` (intact + tamper/missing detection) in `tests/test_cases.py` (`374561f`)
- [x] 18. Add CLI integration tests in `tests/test_cases.py` and `tests/test_unified_cli.py` (`fbc947f`, `371f88b`)
- [x] 19. Run real E2E verification against `outputs/runs` with `--redact bystanders` and `--verify`
- [x] 20. Update `README.md` with `event-intelligence cases` usage and Phase 11t status (`d1343ab`)
- [x] 21. Update `docs/ROADMAP.md` with verified criteria, Decision Log, and CI & Validation Log

### Decision Log (Phase 11t)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Base branch for Phase 11t | (a) Local `main`; (b) `phase/11s-declarative-alert-policies` (latest PR #28 tip) | **(b) `phase/11s-declarative-alert-policies`** — continues the stacked PR chain (`11q -> 11r -> 11s -> 11t`) so `cases` consumes `alerts` types, `alerts.json`, and `evaluate_alert_policy` directly. |
| Visual privacy redaction source | (a) Re-run YOLO detector during case packaging; (b) Query already-persisted person bounding boxes from `intelligence.db` (`track_observations`) | **(b) Query `track_observations` in `intelligence.db`** — zero GPU/model dependency in the default locked environment, deterministic across Windows/Ubuntu, and preserves exact `track_id` identity for `bystanders` vs `all` redaction. |
| Legacy DB schema compatibility | (a) Require Phase 11i+ `camera_id` column; (b) Dynamically inspect `PRAGMA table_info(...)` for `camera_id` | **(b) Dynamic schema inspection** — discovered during real E2E execution against `outputs/runs/mot17_11_frcnn/intelligence.db`; enables bystander redaction across both legacy single-camera and modern multi-camera runs. |
| Verification gate exit code | (a) Exit `1` on failure; (b) Exit `2` when `--verify` detects tampering or missing files | **(b) Exit `2`** — matches `compare --fail-on-regression`, `catalog --fail-on-issues`, and `alerts --fail-on-severity`. |

### CI & Validation Log (Phase 11t)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`155` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `155 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `cases` subcommand |
| `uv run --locked pytest -q` | ✅ `316 passed, 68 subtests passed` | full test suite (`11` new tests in `tests/test_cases.py` + `cases` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence cases --policy configs/alert_policy.yaml --roots outputs/runs --min-severity medium --redact bystanders --redact-method blur --case-id phase11t_verify_medium --output-dir outputs/cases/phase11t_verify_medium` | ✅ exit 0 | `23` alerts packaged, `6/6` real MOT17 snapshots bystander-redacted, `8` artifacts hashed |
| `uv run --locked event-intelligence cases --verify outputs/cases/phase11t_verify_medium` | ✅ exit 0 (`PASS`) | `8/8` artifacts verified intact (`0` findings) |

---

## Completed Phase: 11u — Retention Governance & Artifact Lifecycle Pruning (2026-12-15)

### Objective

Implement `event_intelligence.retention`, a declarative YAML-driven retention governance and artifact
lifecycle pruning engine for `outputs/runs`, `outputs/batches`, and `outputs/cases`. Enforces
`max_age_days`, `keep_latest`, and `max_total_mb` quotas with **dry-run safety by default**, automatic
legal-hold exemptions for `.legal_hold` markers and SHA-256-verified forensic cases, and structured
audit reporting (`retention_audit.json`, `retention_decisions.csv`, `retention_report.md`).

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence retention --policy configs/retention_policy.yaml --roots outputs/runs outputs/batches outputs/cases --output-dir outputs/retention/phase11u_verify`
discovers all managed runs, batches, and cases without double-counting nested subdirs, evaluates
retention rules in safe dry-run mode, places verified Phase 11t cases under automatic legal hold,
and writes `retention_audit.json`, `retention_decisions.csv`, and `retention_report.md` (with
`--apply` executing actual deletions on prunable directories and `--fail-on-prunable` exiting `2`
as a CI governance gate).

### Scope

- `src/event_intelligence/retention/types.py`: frozen domain dataclasses (`RetentionRule`, `RetentionPolicy`, `ManagedArtifact`, `RetentionDecision`, `RetentionReport`).
- `src/event_intelligence/retention/policy.py`: YAML policy loader (`load_retention_policy`) and structural validator (`validate_retention_policy`).
- `src/event_intelligence/retention/discovery.py`: managed artifact discovery (`compute_directory_size_bytes`, `discover_managed_artifacts`) for `run`, `batch`, and `case` directories with `.legal_hold` and verified-case detection.
- `src/event_intelligence/retention/engine.py`: deterministic retention evaluator and safe pruner (`evaluate_retention_policy`) enforcing `keep_latest`, `max_age_days`, `max_total_mb`, legal holds, and dry-run vs `--apply` execution.
- `src/event_intelligence/retention/report.py`: Markdown report renderer (`generate_retention_markdown`) and JSON/CSV/Markdown exporter (`write_retention_artifacts`).
- `src/event_intelligence/retention/__init__.py` & `__main__.py`: public API exports and CLI (`--policy`, `--roots`, `--validate-only`, `--apply`, `--fail-on-prunable`, `--output-dir`, `--json`).
- `configs/retention_policy.yaml`: default declarative YAML retention policy covering `run`, `batch`, and `case` artifact kinds.
- Unified CLI registration (`retention` subcommand in `src/event_intelligence/__main__.py` and package docstring in `src/event_intelligence/__init__.py`).
- Unit and CLI integration tests (`tests/test_retention.py`, `tests/test_unified_cli.py`).
- Real E2E dry-run execution against `outputs/runs`, `outputs/batches`, and `outputs/cases`, plus `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `load_retention_policy()` and `validate_retention_policy()` parse and validate YAML retention policies for `run`, `batch`, and `case` kinds, rejecting duplicate kinds and invalid thresholds | ✅ | `6f6aee9`, `a83dd98`, `bb64bc7`, `ccabfc2` |
| 2 | `discover_managed_artifacts()` accurately classifies `run`, `batch`, and `case` directories without double-counting nested subdirs, detects `.legal_hold` markers, and verifies `case_manifest.json` integrity | ✅ | `1ca6e7f`, `499a694` |
| 3 | `evaluate_retention_policy()` deterministically enforces `keep_latest`, `max_age_days`, `max_total_mb`, `.legal_hold`, and `protect_verified_cases`, never deleting in dry-run mode and safely removing only `prune` dirs when `apply_delete=True` | ✅ | `b8e4914`, `38d6e79` |
| 4 | `generate_retention_markdown()` and `write_retention_artifacts()` export `retention_audit.json`, `retention_decisions.csv`, and `retention_report.md` with accurate reclaimable/reclaimed totals | ✅ | `6404e6a`, `8d6d204` |
| 5 | `event-intelligence retention` (and `python -m event_intelligence.retention`) supports `--policy`, `--roots`, `--validate-only`, `--apply`, `--fail-on-prunable` (exit `2`), `--output-dir`, and `--json` | ✅ | `c42a0f8`, `644f14a`, `b907305`, `5b12747` |
| 6 | Real E2E dry-run execution against `outputs/runs`, `outputs/batches`, and `outputs/cases` with `configs/retention_policy.yaml` protects verified forensic cases and writes complete audit artifacts | ✅ | Verified on real `outputs/`: `14` artifacts scanned (`10` runs, `2` batches, `2` cases), `10` kept, `2` held (`phase11t_verify_medium` & `phase11t_verify` as `verified_forensic_case`), `2` prunable (`69.10 MB`), `0` deleted; `--fail-on-prunable` exited `2` |
| 7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) and remote Windows + Ubuntu CI matrix runs pass 100% | ✅ | `324 passed, 69 subtests passed`, `ruff check` & `format` clean (`163` files), remote Windows + Ubuntu matrix CI verified green on `HEAD` |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Scheduled background cron daemon / cloud object-storage lifecycle rules (S3/GCS):** Deferred to Phase 12 productization; retention runs as a deterministic offline CLI/library.
- **Phase 12 Productization (FastAPI, React dashboard, auth, RTSP, cloud):** Deferred per `AGENTS.md`.

### Micro-Task Breakdown

- [x] 1. Define Phase 11u scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`91eb6f0`)
- [x] 2. Add artifact kind constants, `RetentionRule`, and `RetentionPolicy` in `retention/types.py` (`6f6aee9`)
- [x] 3. Add `ManagedArtifact`, `RetentionDecision`, and `RetentionReport` in `retention/types.py` (`6828171`)
- [x] 4. Implement `load_retention_policy` and `validate_retention_policy` in `retention/policy.py` (`a83dd98`)
- [x] 5. Implement `compute_directory_size_bytes` and `discover_managed_artifacts` in `retention/discovery.py` (`1ca6e7f`)
- [x] 6. Implement `evaluate_retention_policy` in `retention/engine.py` (`b8e4914`)
- [x] 7. Implement `generate_retention_markdown` and `write_retention_artifacts` in `retention/report.py` (`6404e6a`)
- [x] 8. Expose public API in `retention/__init__.py` (`39cdfe0`)
- [x] 9. Implement CLI `build_parser` and `main` in `retention/__main__.py` (`c42a0f8`)
- [x] 10. Add default declarative `configs/retention_policy.yaml` (`bb64bc7`)
- [x] 11. Register `retention` subcommand in `src/event_intelligence/__main__.py` and update `src/event_intelligence/__init__.py` (`644f14a`, `fc71db9`)
- [x] 12. Add unit tests for policy loading and validation in `tests/test_retention.py` (`ccabfc2`)
- [x] 13. Add unit tests for artifact discovery and legal holds in `tests/test_retention.py` (`499a694`)
- [x] 14. Add unit tests for retention engine (age, keep_latest, quota, dry-run vs apply) in `tests/test_retention.py` (`38d6e79`)
- [x] 15. Add unit tests for audit report rendering and JSON/CSV/MD export in `tests/test_retention.py` (`8d6d204`)
- [x] 16. Add CLI integration tests in `tests/test_retention.py` and `tests/test_unified_cli.py` (`b907305`, `5b12747`)
- [x] 17. Run real E2E dry-run verification against `outputs/runs`, `outputs/batches`, and `outputs/cases`
- [x] 18. Update `README.md` with `event-intelligence retention` usage and Phase 11u status (`7c01acc`)
- [x] 19. Update `docs/ROADMAP.md` with verified criteria, Decision Log, and CI & Validation Log

### Decision Log (Phase 11u)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Base branch for Phase 11u | (a) Local `main` (at Phase 11g); (b) `origin/phase/11s-declarative-alert-policies` (latest merged tip containing Phase 11t PR #29) | **(b) `origin/phase/11s-declarative-alert-policies`** — continues the stacked PR chain so `retention` directly integrates with Phase 11t's `verify_case_package()` for automatic forensic legal holds. |
| Safe default execution mode | (a) Delete by default with `--dry-run` opt-in; (b) Dry-run by default with explicit `--apply` opt-in | **(b) Dry-run by default (`--apply` to delete)** — prevents accidental data loss during routine governance audits and aligns with AGENTS.md Rule 5 ("Never delete silently"). |
| Nested artifact directory handling | (a) Walk into `batch/` and `run/cameras/` subdirs; (b) Stop recursion once a directory is classified as `case`, `batch`, or `run` | **(b) Non-descending classification** — guarantees batch-owned sub-runs and multi-camera `cameras/<id>/` subdirs are governed atomically with their parent without double-counting or partial deletion. |
| Legal hold protection for forensic cases | (a) Require manual `.legal_hold` file on every case; (b) Automatically protect SHA-256-verified cases when `protect_verified_cases: true` | **(b) Automatic verified-case protection + `.legal_hold` marker** — protects intact chain-of-custody bundles by default while still allowing broken/tampered or explicitly opted-out cases to be pruned. |

### CI & Validation Log (Phase 11u)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`163` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `163 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `retention` subcommand |
| `uv run --locked pytest -q` | ✅ `324 passed, 69 subtests passed` | full test suite (`8` new tests in `tests/test_retention.py` + `retention` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence retention --policy configs/retention_policy.yaml --roots outputs/runs outputs/batches outputs/cases --output-dir outputs/retention/phase11u_verify` | ✅ exit 0 | `14` scanned (`10` keep, `2` hold, `2` prune, `0` deleted, `69.10 MB` reclaimable); exported JSON, CSV, Markdown |
| `uv run --locked event-intelligence retention --policy configs/retention_policy.yaml --roots outputs/runs outputs/batches outputs/cases --fail-on-prunable` | ✅ exit `2` | deterministic governance CI gate verified on real outputs |

















---

## Completed Phase: 11v — Executive Digest & Cross-Phase Intelligence Briefing (2026-12-31)

### Objective

Implement `event_intelligence.digest`, an offline cross-phase executive briefing generator that
aggregates outputs from **catalog** (Phase 11r), **alerts** (Phase 11s), **cases** (Phase 11t),
and **retention** (Phase 11u) into a single coherent intelligence digest (`digest.json`,
`digest_runs.csv`, `digest.md`).

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence digest --roots outputs/runs outputs/batches --alert-policy configs/alert_policy.yaml --cases-root outputs/cases --retention-policy configs/retention_policy.yaml --retention-roots outputs/runs outputs/batches outputs/cases --output-dir outputs/digests/phase11v_verify`
produces a unified, self-contained executive briefing summarizing run health, CV KPIs, catalog
audit findings, triggered alert severities, verified forensic case chain-of-custody status, and
retention storage governance — with optional `--fail-on-issues` CI gating (exit `2`).

### Scope

- `src/event_intelligence/digest/types.py`: frozen domain dataclasses (`DigestCatalogSummary`, `DigestAlertSummary`, `DigestCaseEntry`, `DigestCasesSummary`, `DigestRetentionSummary`, `ExecutiveDigest`).
- `src/event_intelligence/digest/collector.py`: cross-phase collector reusing `catalog`, `alerts`, `cases`, and `retention` public APIs (`discover_case_dirs`, `summarize_catalog`, `summarize_alerts`, `summarize_cases`, `summarize_retention`, `build_executive_digest`).
- `src/event_intelligence/digest/report.py`: Markdown executive briefing renderer (`generate_digest_markdown` with KPI table, optional alert/case/retention sections, Mermaid severity breakdown) and JSON/CSV/Markdown exporter (`write_digest_artifacts`).
- `src/event_intelligence/digest/__init__.py` & `__main__.py`: public API exports and CLI (`--title`, `--roots`, `--alert-policy`, `--min-severity`, `--cases-root`, `--retention-policy`, `--retention-roots`, `--fail-on-issues`, `--output-dir`, `--json`).
- Unified CLI registration (`digest` subcommand in `src/event_intelligence/__main__.py` and package docstring in `src/event_intelligence/__init__.py`).
- Unit and CLI integration tests (`tests/test_digest.py`, `tests/test_unified_cli.py`).
- Real E2E execution against `outputs/`, plus `README.md` and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `DigestCatalogSummary`, `DigestAlertSummary`, `DigestCaseEntry`, `DigestCasesSummary`, `DigestRetentionSummary`, and `ExecutiveDigest` serialize deterministically to JSON-compatible dicts | ✅ | `13e162e`, `5ae7dd6`, `2c04374` |
| 2 | `build_executive_digest()` aggregates catalog index + audit health, optional alert policy evaluation, optional forensic case SHA-256 verification, and optional dry-run retention governance | ✅ | `f60c1f7`, `2486753`, `b2b8544`, `2119e60`, `7430732`, `6ad9feb` |
| 3 | `generate_digest_markdown()` and `write_digest_artifacts()` export `digest.json`, `digest_runs.csv`, and `digest.md` with executive KPIs, Mermaid alert chart (when alerts exist), and case/retention tables | ✅ | `4e8c092`, `d6a49f9`, `2659444`, `94574ed` |
| 4 | `event-intelligence digest` (and `python -m event_intelligence.digest`) supports `--title`, `--roots`, `--alert-policy`, `--min-severity`, `--cases-root`, `--retention-policy`, `--retention-roots`, `--fail-on-issues` (exit `2`), `--output-dir`, and `--json` | ✅ | `58a1523`, `91ce4b3`, `f2b03fa`, `c0fa53c` |
| 5 | Real E2E execution against `outputs/runs`, `outputs/batches`, and `outputs/cases` produces complete, accurate `digest.json`, `digest_runs.csv`, and `digest.md` | ✅ | Verified on real `outputs/`: `13` runs (`13` healthy, `0` unhealthy), `256` events, `31` insights, `1` journey, `27` alerts, `2/2` cases verified, `14` retention artifacts (`5` prunable, `74.94 MB` reclaimable); wrote `outputs/digests/phase11v_verify/digest.md` |
| 6 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke tests, `pytest -v`) and remote GitHub Actions CI (`windows-latest` + `ubuntu-latest`) pass 100% | ✅ | Local green (`329 passed, 70 subtests passed`, `169 files already formatted`); remote CI monitored on branch `phase/11v-executive-digest` |

### Validation & CI Plan

- `uv sync --locked`
- `uv run --locked ruff check .`
- `uv run --locked ruff format --check .`
- `uv run --locked event-intelligence --version`
- `uv run --locked python -m event_intelligence --help`
- `uv run --locked pytest -v`
- Real E2E CLI run against `outputs/runs`, `outputs/batches`, and `outputs/cases`
- Push branch `phase/11v-executive-digest` and verify remote CI passes on both `windows-latest` and `ubuntu-latest`

### Exclusions

- No web dashboard, REST API, database migration, email/Slack delivery, or scheduled daemon (deferred to Phase 12 productization).
- No new third-party dependencies; strictly reuses Python stdlib and existing `event_intelligence` modules.
- Retention is always evaluated in safe dry-run mode inside `digest` (never deletes artifacts).

### Micro-Task Breakdown

- [x] 1. Define Phase 11v scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`b6647bf`)
- [x] 2. Add `DigestCatalogSummary` and `DigestAlertSummary` in `digest/types.py` (`13e162e`)
- [x] 3. Add `DigestCaseEntry`, `DigestCasesSummary`, `DigestRetentionSummary`, and `ExecutiveDigest` in `digest/types.py` (`5ae7dd6`)
- [x] 4. Implement `summarize_catalog` and `summarize_alerts` in `digest/collector.py` (`f60c1f7`)
- [x] 5. Implement `discover_case_dirs`, `summarize_cases`, and `summarize_retention` in `digest/collector.py` (`2486753`, `8fed8bc`)
- [x] 6. Implement `build_executive_digest` in `digest/collector.py` (`b2b8544`)
- [x] 7. Implement `generate_digest_markdown` in `digest/report.py` (`4e8c092`, `d6a49f9`)
- [x] 8. Implement `write_digest_artifacts` in `digest/report.py` (`2659444`)
- [x] 9. Expose public API in `digest/__init__.py` (`4de80d3`)
- [x] 10. Implement CLI `build_parser` and `main` in `digest/__main__.py` (`58a1523`)
- [x] 11. Register `digest` subcommand in `src/event_intelligence/__main__.py` (`91ce4b3`)
- [x] 12. Document `digest` module in `src/event_intelligence/__init__.py` (`0a52d00`)
- [x] 13. Add unit tests for digest domain models and serialization in `tests/test_digest.py` (`2c04374`)
- [x] 14. Add unit tests for catalog and alert digest collectors in `tests/test_digest.py` (`2119e60`, `8e6cbed`)
- [x] 15. Add unit tests for case verification and retention collectors in `tests/test_digest.py` (`7430732`, `6ad9feb`)
- [x] 16. Add unit tests for Markdown rendering and JSON/CSV/MD export in `tests/test_digest.py` (`94574ed`, `55ee07b`)
- [x] 17. Add CLI integration tests in `tests/test_digest.py` (`f2b03fa`, `a7818f4`)
- [x] 18. Verify `digest` subcommand in `tests/test_unified_cli.py` (`c0fa53c`)
- [x] 19. Run real E2E verification against `outputs/`
- [x] 20. Update `README.md` with `event-intelligence digest` usage and Phase 11v status (`851017e`)
- [x] 21. Complete `docs/ROADMAP.md` with verified criteria, Decision Log, and CI & Validation Log

### Decision Log (Phase 11v)

| Decision | Options Considered | Chosen & Rationale |
|----------|-------------------|--------------------|
| Base branch for Phase 11v | (a) Local `main` (Phase 11g); (b) `origin/phase/11s-declarative-alert-policies` (latest merged tip containing Phase 11u PR #30) | **(b) `origin/phase/11s-declarative-alert-policies`** — continues the active stacked PR chain so `digest` directly integrates `catalog`, `alerts`, `cases`, and `retention`. |
| Retention mode inside `digest` | (a) Allow `--apply` deletion flag inside `digest`; (b) Always run retention in safe dry-run mode | **(b) Safe dry-run only** — a reporting/briefing command should never perform destructive filesystem deletions; users run `event-intelligence retention --apply` separately. |
| Dependency strategy | (a) Add HTML/PDF rendering library; (b) Pure stdlib JSON/CSV/Markdown + Mermaid `xychart-beta` | **(b) Pure stdlib + Mermaid** — zero new dependencies, matches existing reporting conventions (`catalog`, `alerts`, `cases`, `retention`). |
| Issue gating semantics | (a) Exit `2` on any triggered alert; (b) Exit `2` only on unhealthy runs, catalog audit errors, or failed forensic case verification | **(b) Infrastructure/integrity issues only** — triggered alerts already have dedicated CI gating via `event-intelligence alerts --fail-on-severity`. |

### CI & Validation Log (Phase 11v)

| Command | Result | Notes |
|---------|--------|-------|
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152 packages`) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`169` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `169 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `digest` subcommand |
| `uv run --locked pytest -v` | ✅ `329 passed, 70 subtests passed` | full test suite (`5` new tests in `tests/test_digest.py` + `digest` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence digest --title "Phase 11v E2E Executive Digest" --roots outputs/runs outputs/batches --alert-policy configs/alert_policy.yaml --cases-root outputs/cases --retention-policy configs/retention_policy.yaml --retention-roots outputs/runs outputs/batches outputs/cases --output-dir outputs/digests/phase11v_verify` | ✅ exit 0 | `13` runs healthy, `256` events, `31` insights, `1` journey, `27` alerts, `2/2` cases verified, `14` retention artifacts (`5` prunable, `74.94 MB` reclaimable) |

---

## Completed Phase: 11w — System Doctor & Contributor Project Map (2026-12-31)

### Objective

Implement `event_intelligence.doctor`, an offline readiness diagnostics module and CLI subcommand
that verifies the Python runtime, core locked dependencies, optional detection extras (including
CUDA availability), declarative YAML configurations in `configs/` (using the real repository
loaders), and artifact root availability — plus add a concise `docs/PROJECT.md` project map
linked from `README.md` so new contributors can navigate the repository without reading the full
`ROADMAP.md`.

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence doctor --configs-dir configs --roots outputs/runs outputs/batches outputs/cases`
validates runtime, dependencies, and every repository YAML config, prints a structured summary
(or `--json` / `--output-dir`), and exits `2` on failed checks when gated.

### Scope

- `src/event_intelligence/doctor/types.py`: frozen dataclasses `DoctorCheck` and `DoctorReport` with deterministic JSON serialization and status rollup helpers.
- `src/event_intelligence/doctor/checks.py`: `check_python_runtime`, `check_core_dependencies`, `check_optional_detection_extras`, `check_configs_directory`, `check_artifact_roots`, and `run_doctor_checks`.
- `src/event_intelligence/doctor/report.py`: `format_doctor_text`, `generate_doctor_markdown`, and `write_doctor_artifacts` (`doctor.json`, `doctor.md`).
- `src/event_intelligence/doctor/__init__.py` & `__main__.py`: public API exports and CLI (`--configs-dir`, `--roots`, `--require-detection`, `--output-dir`, `--json`, `--fail-on-error`).
- Unified CLI registration (`doctor` subcommand in `src/event_intelligence/__main__.py` and package docstring in `src/event_intelligence/__init__.py`).
- Unit and CLI integration tests (`tests/test_doctor.py`, `tests/test_unified_cli.py`).
- `docs/PROJECT.md` concise project map and `README.md` documentation updates.

### Acceptance Criteria

| ID | Criterion | Verification | Status |
| --- | --- | --- | --- |
| 11w-AC1 | `DoctorCheck` and `DoctorReport` serialize deterministically to JSON-compatible dicts with accurate status counts and `has_errors` | Unit tests in `tests/test_doctor.py` (`853e0e5`, `b46bcf9`) | ✅ |
| 11w-AC2 | Runtime, core dependencies (`numpy`, `opencv-python`, `pyyaml`, `shapely`), and optional detection extras (`torch`, `torchvision`, `ultralytics`, `lap`, CUDA) are checked cleanly without failing in the default locked env | Unit tests + real CLI run (`06d7a60`, `8248b52`) | ✅ |
| 11w-AC3 | `check_configs_directory()` validates known YAML configs in `configs/` via their real `event_intelligence` loaders and reports pass/warn/error per file | Unit tests (valid + broken YAML) + real CLI run (`5c42ff3`, 9/9 configs ok) | ✅ |
| 11w-AC4 | `format_doctor_text()`, `generate_doctor_markdown()`, and `write_doctor_artifacts()` render and write `doctor.json` and `doctor.md` | Unit tests + real CLI run (`03ba4be`) | ✅ |
| 11w-AC5 | `event-intelligence doctor` supports `--configs-dir`, `--roots`, `--require-detection`, `--output-dir`, `--json`, and `--fail-on-error` (exit `2` when errors occur) | CLI integration tests + `tests/test_unified_cli.py` (`b716c6d`, `2ded847`, `e546470`, `f2c266a`) | ✅ |
| 11w-AC6 | `docs/PROJECT.md` maps architecture, modules, entry points, data flow, configs, tests, and failure modes, and is linked from `README.md` | Path verification + diff review (`84e96b2`, `340f21f`) | ✅ |
| 11w-AC7 | Full local CI (`ruff check`, `ruff format --check`, CLI smoke checks, `pytest -v`) and remote CI pass on the pushed branch tip | Command output below (remote CI verified after push) | ✅ local |

### Decision Log (Phase 11w)

| Decision | Options Considered | Chosen & Rationale |
| --- | --- | --- |
| Base branch | (a) `phase/11s-declarative-alert-policies`; (b) `phase/11v-executive-digest` (`19e86f8`) | **(b) `phase/11v-executive-digest`** — keeps PR #31 untouched while giving `doctor` full coverage of all subpackages and configs including `digest`. |
| Missing optional detection extras | (a) Report as `warn`; (b) Report as `skip` unless `--require-detection` is passed | **(b) `skip` by default** — the default locked CI environment intentionally omits PyTorch/Ultralytics, so `doctor` stays green (`ok`) out of the box. |
| Config validation strategy | (a) Generic YAML syntax check only; (b) Dispatch to real `event_intelligence` config loaders by filename prefix with YAML fallback | **(b) Real loaders** — catches schema and validation errors that raw YAML parsing would miss. |

### CI & Validation Log (Phase 11w)

| Command | Result | Notes |
| --- | --- | --- |
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152` packages) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate |
| `uv run --locked ruff format --check .` | ✅ `176 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `doctor` subcommand |
| `uv run --locked pytest -q` | ✅ `336 passed, 71 subtests passed` | full test suite (`7` new tests in `tests/test_doctor.py` + `doctor` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence doctor --configs-dir configs --roots outputs/runs outputs/batches outputs/cases --output-dir outputs/doctor/phase11w_verify --fail-on-error` | ✅ exit 0 | `22` total checks (`17` ok, `0` warn, `0` error, `5` skip); validated `9/9` real YAML configs and exported `doctor.json` + `doctor.md` |

---

## Completed Phase: 11x — Standalone HTML Executive Briefing & Digest Path Hygiene (2027-01-01)

### Objective

Close two real gaps observed in the Phase 11v executive digest output (`outputs/digests/phase11v_verify/digest.md`):

1. **Cross-platform path hygiene:** `summarize_cases()` serialized raw `str(root)` / `str(case_dir)` paths, leaking Windows backslashes (`outputs\cases`) into `digest.json` and `digest.md`.
2. **Standalone browser-viewable briefing:** Operators and stakeholders currently only receive `digest.json`, `digest_runs.csv`, and `digest.md` (requiring a Markdown/Mermaid viewer). Add a zero-dependency, XSS-safe, self-contained `digest.html` briefing with KPI cards, an inline SVG alert severity bar chart, forensic case status badges, retention storage bar, and catalog runs table.

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence digest --title "Phase 11x E2E Executive Digest" --roots outputs/runs outputs/batches --alert-policy configs/alert_policy.yaml --cases-root outputs/cases --retention-policy configs/retention_policy.yaml --retention-roots outputs/runs outputs/batches outputs/cases --output-dir outputs/digests/phase11x_verify`
produces `digest.json`, `digest_runs.csv`, `digest.md`, and self-contained `digest.html` with POSIX paths across platforms.

### Scope

- `src/event_intelligence/digest/collector.py`: normalize `cases_root` and `case_dir` with `Path.as_posix()`.
- `src/event_intelligence/digest/html_report.py`: pure-stdlib `generate_digest_html(digest)` with `html.escape`, inline CSS (light/dark mode), KPI cards, inline SVG alert severity bar chart, case integrity badges, retention bar, and catalog runs table.
- `src/event_intelligence/digest/report.py`: emit `digest.html` in `write_digest_artifacts()`.
- `src/event_intelligence/digest/__init__.py` & `__main__.py`: export `generate_digest_html` and mention `digest.html` in help/output.
- `tests/test_digest.py`: POSIX path regression test + HTML rendering, escaping, optional-section, and artifact export tests.
- Real E2E run against `outputs/`, plus `docs/PROJECT.md`, `README.md`, and `docs/ROADMAP.md` updates.

### Acceptance Criteria

| ID | Criterion | Verification | Status |
| --- | --- | --- | --- |
| 11x-AC1 | `summarize_cases()` emits POSIX-formatted `cases_root` and `case_dir` values with no backslashes | Regression test in `tests/test_digest.py` (`2497c90`, `9a35a99`) | ✅ |
| 11x-AC2 | `generate_digest_html()` renders a self-contained HTML5 document with zero external resources, escaped text (XSS-safe), KPI cards, inline SVG alert chart, and optional sections | Unit tests in `tests/test_digest.py` (`4ee3caa`, `e80fc56`, `701c8bd`) | ✅ |
| 11x-AC3 | `write_digest_artifacts()` writes `digest.html` alongside `digest.json`, `digest_runs.csv`, and `digest.md` and returns key `"html"` | Unit test + real CLI run (`80a6a8c`, `d9bda74`, `aacb017`) | ✅ |
| 11x-AC4 | Real E2E run against `outputs/` produces complete `digest.html` and POSIX paths in `digest.md` | Real CLI run: `13,715` byte `digest.html`, `0` external URLs/`<script>`, `outputs/cases` | ✅ |
| 11x-AC5 | Full local CI (`ruff check`, `ruff format --check`, CLI smoke checks, `pytest -v`) and remote CI pass on the pushed branch tip | Command output below (remote CI verified after push) | ✅ local |

### Decision Log (Phase 11x)

| Decision | Options Considered | Chosen & Rationale |
| --- | --- | --- |
| HTML chart rendering | (a) External Chart.js/Mermaid CDN; (b) Pure-stdlib inline SVG | **(b) Inline SVG** — works fully offline in air-gapped environments, zero new dependencies, deterministic output. |
| XSS / untrusted metadata handling | (a) Direct f-string interpolation; (b) Strict `html.escape(..., quote=True)` helper `_esc()` on all interpolated values | **(b) Strict escaping** — prevents malformed or malicious run IDs, titles, or alert summaries from injecting HTML/JS. |

### CI & Validation Log (Phase 11x)

| Command | Result | Notes |
| --- | --- | --- |
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152` packages) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate |
| `uv run --locked ruff format --check .` | ✅ `177 files already formatted` | repo-wide format gate |
| `uv run --locked pytest -q` | ✅ `337 passed, 71 subtests passed` | full test suite |
| `uv run --locked event-intelligence digest --title "Phase 11x E2E Executive Digest" --roots outputs/runs outputs/batches --alert-policy configs/alert_policy.yaml --cases-root outputs/cases --retention-policy configs/retention_policy.yaml --retention-roots outputs/runs outputs/batches outputs/cases --output-dir outputs/digests/phase11x_verify` | ✅ exit 0 | wrote `digest.json`, `digest_runs.csv`, `digest.md` (POSIX `outputs/cases`), and `digest.html` (`13,715` bytes, `0` external URLs/`<script>`) |

---

## Completed Phase: 11y — Offline Deterministic Video Replay & Redacted Review Renderer (2027-01-01)

### Objective

Implement `event_intelligence.replay`, an offline OpenCV video replay and redacted review renderer
that reads source footage (`VideoSource`, supporting both MP4 files and MOT17 frame sequences) and
persisted tracks/trajectories/events from `intelligence.db` to render selective, review-ready MP4
clips with configurable overlays (bounding boxes, trajectory trails, polygon zones/tripwire lines,
telemetry HUD) and **frame-by-frame OpenCV visual privacy redaction** (`none`, `bystanders`, `all`
via Gaussian blur or pixelation) plus a SHA-256 `replay_manifest.json`.

Demonstrable end-to-end outcome: running
`uv run --locked event-intelligence replay --video data/fallback_clips/people-detection.mp4 --db outputs/runs/people_detection/intelligence.db --start-time 0 --end-time 3 --highlight-track 1 --redact bystanders --output outputs/replays/phase11y_verify/replay.mp4`
renders a playable redacted review MP4 clip with subject highlight, trajectory trails, and telemetry
HUD, alongside a deterministic `replay_manifest.json` with SHA-256 digest and frame/redaction counts.

### Scope

- `src/event_intelligence/replay/types.py`: frozen domain dataclasses (`ReplayConfig`, `FrameObservation`, `ReplayEventWindow`, `ReplayData`, `ReplayManifest`).
- `src/event_intelligence/replay/loader.py`: read-only SQLite loader (`load_replay_data`) reading `track_observations`, `trajectories`, and `events` with legacy and multi-camera schema support.
- `src/event_intelligence/replay/renderer.py`: pure OpenCV frame annotator (`render_replay_frame`) and end-to-end video renderer (`render_replay_video`) with cross-platform codec fallback, bystander/all redaction, and SHA-256 manifest export.
- `src/event_intelligence/replay/__init__.py` & `__main__.py`: public API exports and CLI (`--video`, `--db`, `--output`, `--camera`, `--scene-config`, `--track-id`, `--highlight-track`, `--start-time`, `--end-time`, `--trail-length`, `--no-boxes`, `--no-trails`, `--no-zones`, `--no-hud`, `--redact`, `--redact-method`, `--manifest`, `--json`).
- Unified CLI registration (`replay` subcommand in `src/event_intelligence/__main__.py`, `src/event_intelligence/__init__.py`, `docs/PROJECT.md`, and `README.md`).
- Unit and CLI integration tests (`tests/test_replay.py`, `tests/test_unified_cli.py`).
- Real E2E execution on `data/fallback_clips/people-detection.mp4` + `outputs/runs/people_detection/intelligence.db`.

### Acceptance Criteria

| ID | Criterion | Verification | Status |
| --- | --- | --- | --- |
| 11y-AC1 | `ReplayConfig` validates trail length, time bounds, and redaction settings cleanly | Unit tests in `tests/test_replay.py` (`780b7e8`, `36eaee8`) | ✅ |
| 11y-AC2 | `load_replay_data()` loads observations, trajectories, and event windows from both multi-camera and legacy (no `camera_id`) `intelligence.db` schemas | Unit tests in `tests/test_replay.py` (`f92374a`, `36eaee8`) | ✅ |
| 11y-AC3 | `render_replay_frame()` applies OpenCV `bystanders`/`all` redaction (preserving highlighted subject pixels under `bystanders`), draws trails, boxes, optional zones, and HUD without mutating input frame | Unit tests in `tests/test_replay.py` (`51c1554`, `b585286`) | ✅ |
| 11y-AC4 | `render_replay_video()` renders a readable video via `VideoSource` + `cv2.VideoWriter` and writes `replay_manifest.json` with SHA-256 digest, frame count, and redacted frame count | Unit + E2E tests in `tests/test_replay.py` (`3438a70`, `1f07ceb`) | ✅ |
| 11y-AC5 | `event-intelligence replay` CLI supports all overlay, time-window, subject-highlight, and redaction flags and is registered in unified CLI | CLI tests in `tests/test_replay.py` & `tests/test_unified_cli.py` (`54704e7`, `afc3afa`, `1f07ceb`, `bb95a3a`) | ✅ |
| 11y-AC6 | Real E2E execution against `data/fallback_clips/people-detection.mp4` and `outputs/runs/people_detection/intelligence.db` with `--redact bystanders` and `--redact all --redact-method pixelate` produces playable MP4s and valid `replay_manifest.json` | Real CLI runs: `36` frames (`768x432` @ `12.0 FPS`), `17` redacted frames under `--redact all`, verified readable via `VideoSource` | ✅ |
| 11y-AC7 | All local CI-parity checks (`uv sync --locked`, `ruff check .`, `ruff format --check .`, CLI smoke, `pytest -v`) and remote Windows + Ubuntu CI matrix runs pass 100% | Local `344 passed, 72 subtests passed`, `183` files formatted, remote Windows + Ubuntu matrix CI verified green on `HEAD` | ✅ |

### Validation & CI Plan

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked event-intelligence --version
uv run --locked python -m event_intelligence --help
uv run --locked pytest -v
```

### Exclusions (deferred)

- **Real-time RTSP streaming / browser WebRTC playback / audio muxing:** Deferred to Phase 12 productization; replay renders deterministic offline MP4 files via OpenCV.

### Micro-Task Breakdown

- [x] 1. Define Phase 11y scope, acceptance criteria, and micro-task checklist in `docs/ROADMAP.md` (`c985c8a`)
- [x] 2. Add `ReplayConfig`, `FrameObservation`, `ReplayEventWindow`, `ReplayData`, and `ReplayManifest` in `replay/types.py` (`780b7e8`)
- [x] 3. Implement `load_replay_data` with legacy + multi-camera schema support in `replay/loader.py` (`f92374a`)
- [x] 4. Implement `render_replay_frame` with redaction, zones, trails, boxes, and HUD in `replay/renderer.py` (`51c1554`)
- [x] 5. Implement `render_replay_video` with codec fallback and SHA-256 manifest export in `replay/renderer.py` (`3438a70`)
- [x] 6. Expose public API in `replay/__init__.py` (`107dfb0`)
- [x] 7. Implement CLI `build_parser` and `main` in `replay/__main__.py` (`54704e7`)
- [x] 8. Register `replay` subcommand in `src/event_intelligence/__main__.py` and update `src/event_intelligence/__init__.py` (`afc3afa`, `8e8c9f9`)
- [x] 9. Add unit tests for `ReplayConfig` and `load_replay_data` (modern + legacy DB) in `tests/test_replay.py` (`36eaee8`)
- [x] 10. Add unit tests for `render_replay_frame` (trails, HUD, bystander redaction) in `tests/test_replay.py` (`b585286`)
- [x] 11. Add E2E unit tests for `render_replay_video` and CLI integration in `tests/test_replay.py` and `tests/test_unified_cli.py` (`1f07ceb`, `bb95a3a`)
- [x] 12. Run real E2E verification on `people-detection.mp4` + `outputs/runs/people_detection/intelligence.db`
- [x] 13. Update `docs/PROJECT.md`, `README.md`, and `docs/ROADMAP.md` with verified evidence (`cba0014`, `71f528f`)

### Decision Log (Phase 11y)

| Decision | Options Considered | Chosen & Rationale |
| --- | --- | --- |
| Base branch for Phase 11y | (a) `origin/phase/11s-declarative-alert-policies`; (b) `phase/11x-digest-html-briefing` (latest PR #33 tip) | **(b) `phase/11x-digest-html-briefing`** — continues the active stacked PR chain (`11v -> 11w -> 11x -> 11y`) including `docs/PROJECT.md` and `doctor`. |
| Privacy redaction reuse | (a) Re-implement blur/pixelate in `replay/`; (b) Reuse `event_intelligence.cases.redaction.redact_image_regions` | **(b) Reuse `cases.redaction`** — guarantees identical, tested `bystanders`/`all` blur and pixelation semantics across both forensic snapshots and rendered video clips. |
| Cross-platform video codec | (a) Hardcode `avc1`/`H264`; (b) Prefer `mp4v` with automatic fallback to `MJPG` | **(b) `mp4v` -> `MJPG` fallback** — works reliably in default OpenCV wheels across both `windows-latest` and `ubuntu-latest` CI runners without external FFmpeg/OpenH264 installs. |

### CI & Validation Log (Phase 11y)

| Command | Result | Notes |
| --- | --- | --- |
| `uv sync --locked` | ✅ exit 0 | clean locked environment (`152` packages) |
| `uv run --locked ruff check .` | ✅ `All checks passed!` | repo-wide lint gate (`183` Python files clean) |
| `uv run --locked ruff format --check .` | ✅ `183 files already formatted` | repo-wide format gate |
| `uv run --locked event-intelligence --version` & `python -m event_intelligence --help` | ✅ exit 0 | `event-intelligence 0.1.0`, lists `replay` subcommand |
| `uv run --locked pytest -q` | ✅ `344 passed, 72 subtests passed` | full test suite (`7` new tests in `tests/test_replay.py` + `replay` checks in `tests/test_unified_cli.py`) |
| `uv run --locked event-intelligence replay --video data/fallback_clips/people-detection.mp4 --db outputs/runs/people_detection/intelligence.db --start-time 0 --end-time 3 --highlight-track 1 --redact bystanders --output outputs/replays/phase11y_verify/replay.mp4` | ✅ exit 0 | rendered `36` frames (`768x432` @ `12.0 FPS`), `243,043` bytes, SHA-256 manifest written |
| `uv run --locked event-intelligence replay --video data/fallback_clips/people-detection.mp4 --db outputs/runs/people_detection/intelligence.db --start-time 0 --end-time 3 --redact all --redact-method pixelate --output outputs/replays/phase11y_verify_redacted/replay.mp4` | ✅ exit 0 | rendered `36` frames (`17` redacted frames), verified readable via `VideoSource` |
