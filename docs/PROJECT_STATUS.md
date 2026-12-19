# Project Status

This document records the verified state of `crime-data-model` following initial repository inspection and GitHub initialization.

---

## 1. What Already Exists

### Python Scripts
| File | Status | Purpose |
| :--- | :--- | :--- |
| `scripts/extract_frames.py` | Implemented | Extracts 10 evenly spaced frames from `videos/Assault018_x264.mp4`, validates against blank/corrupted EOF frames, writes `frames/frame_manifest.csv`. |
| `scripts/generate_contact_sheet.py` | Implemented | Builds a 2×5 contact sheet (`frames/contact_sheet.jpg`) and computes consecutive-frame MAD, MSE, PSNR, and changed-pixel percentage. |
| `scripts/find_action.py` | Implemented | Produces `frames/coarse_scan.jpg` (0.25s step), `frames/action_scan_01.jpg` (0.10s step, 0.20s–4.30s), `frames/action_scan_manifest.csv`, and `frames/action_preview.mp4`. |
| `scripts/extract_interaction_frames.py` | Implemented | Extracts all 37 consecutive frames (1.500s–2.700s, frames 45–81) into `frames/interaction_frames/`, writes `manifest.csv`, generates 1.25× contact sheets, and writes an 8 FPS `slow_motion_preview.mp4`. |
| `scripts/inspect_frames.py` | Implemented | Interactive OpenCV viewer supporting manifests (`manifest.csv`, `frame_manifest.csv`, `action_scan_manifest.csv`) or raw `.jpg` directories. |
| `extract_intermediate.py` & `scripts/extract_intermediate.py` | Implemented (Duplicate) | Extracts frames 54–80 into `intermediate_frames/`. Both copies are identical (1,825 bytes); `scripts/intermediate_frames/` is an empty directory. |

### Annotation Pilot (`annotation_pilot/`)
- `annotation_pilot/ANNOTATION_GUIDE.md`: Defines the strict pixel-observable rule, stable entity IDs (`person_1`, `person_2`, `vehicle_van`, `sidewalk_1`), controlled vocabulary, edge-case rules, uncertainty/confidence scoring, and Roboflow manual workflow.
- `annotation_pilot/images/`: 5 staged pilot keyframes (`frame_054_t1.800s.jpg`, `frame_062_t2.067s.jpg`, `frame_066_t2.200s.jpg`, `frame_072_t2.400s.jpg`, `frame_080_t2.667s.jpg`).
- `annotation_pilot/pilot_objects_template.csv`: Object schema; contains 4 `ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH` rows for `pilot_f01`, blank placeholders for `pilot_f02`–`pilot_f05`.
- `annotation_pilot/pilot_relationships_template.csv`: Relationship triplet schema; contains 4 `ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH` rows for `pilot_f01`, blank placeholders for `pilot_f02`–`pilot_f05`.
- `annotation_pilot/pilot_temporal_actions_template.csv`: Temporal action schema; contains 8 `ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH` intervals (`act_001`–`act_008`) spanning frames 45–81.

### Schema, Vocabulary & Validation Package (`src/crime_scene_graph/`)
- `src/crime_scene_graph/schema.py`: Generic `ObjectRecord`, `RelationshipRecord`, `TemporalActionRecord`, `BoundingBox`, `Provenance`, `ReviewStatus`, `OcclusionLevel`, and `Visibility` definitions supporting arbitrary categories/predicates/actions and extensible metadata.
- `src/crime_scene_graph/vocabulary.py`: Configurable, independently versioned `VocabularyProfile` (`generic` open-world profile and `pilot_v1` strict pilot profile preserving `ANNOTATION_GUIDE.md`).
- `src/crime_scene_graph/validation.py` & `src/crime_scene_graph/cli.py`: Structural, bounding-box, temporal, cross-table entity reference, duplicate ID, provenance/review-status ground-truth protection, illustrative-row detection, and profile-aware vocabulary validation.
- `tests/test_schema_and_validation.py`: 11 unit tests covering generic and strict pilot validation, error cases, empty files, and read-only pilot template checks.

### Local Data & Environment Findings (Excluded from Git)
- `videos/Assault018_x264.mp4` (~1.06 MB, 320×240, 30 FPS, ~12s).
- `frames/` and `intermediate_frames/` (plus `intermediate_frames/frame_076_t2.533s.zip`).
- Project environment: `.venv/` (excluded from Git) created with Python `3.10.11` (`C:\Users\Himani Bhammar\AppData\Local\Programs\Python\Python310\python.exe`).
- Verified packages in `.venv`: `torch==2.11.0+cu128`, `torchvision==0.26.0+cu128`, `opencv-python==5.1.0.95`, `numpy==2.2.6`.
- Host GPU verified in `.venv`: `NVIDIA GeForce RTX 5060 Laptop GPU` (7.96 GiB total VRAM, Driver `592.19`, PyTorch CUDA runtime `12.8`, `torch.cuda.is_available() == True`).
- Note: `ultralytics` and detection/tracking frameworks are intentionally not installed yet (deferred to Stage 2).

---

## 2. What Has Been Inspected & Can Be Reused

- **Reusable without modification**:
  - `scripts/extract_frames.py`
  - `scripts/generate_contact_sheet.py`
  - `scripts/find_action.py`
  - `scripts/extract_interaction_frames.py`
  - `scripts/inspect_frames.py`
  - `annotation_pilot/ANNOTATION_GUIDE.md` and all three `pilot_*_template.csv` schemas.
- **Known minor technical debt (preserved for now)**:
  - `extract_intermediate.py` exists identically at both repo root and `scripts/extract_intermediate.py`.
  - `scripts/intermediate_frames/` is an unused empty directory.
  - Existing scripts hardcode `Assault018_x264.mp4` and pilot timestamps rather than accepting CLI arguments.
  - `requirements.txt` currently lists only `opencv-python>=4.8.0`.

---

## 3. What Remains Unimplemented

1. Ground-truth completion of the 5-frame pilot CSVs (`pilot_f01`–`pilot_f05`).
2. Automated object detection (e.g., YOLO) and cross-frame tracking (e.g., ByteTrack) for stable `entity_id` assignment.
4. Automated attribute/posture estimation and uncertainty/confidence scoring.
5. Automated Subject–Predicate–Object scene graph generation and temporal action interval detection.
6. Schema validation, annotated frame/video visualization, and unified CSV/JSON/Excel export pipeline.

---

## 4. Recommended Development Stages

1. **Stage 1 — Environment & Schema Validation**: Set up a project `.venv` with CUDA PyTorch + `ultralytics`, and build a schema/vocabulary validator for the pilot CSVs.
2. **Stage 2 — Automated Detection & Tracking**: Run object detection + multi-object tracking on `Assault018_x264.mp4` (starting with the 37-frame interaction window) to populate candidate `objects` CSV rows with stable `entity_id`s.
3. **Stage 3 — Posture, Relationships & Temporal Actions**: Derive spatial/interaction triplets and temporal intervals strictly within the controlled vocabulary.
4. **Stage 4 — Visualization & Multi-Format Export**: Render bounding-box/graph overlays and export validated CSV, JSON, and Excel datasets across multiple UCF-Crime videos.
