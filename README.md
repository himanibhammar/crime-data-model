# Crime Scene Graph Dataset (`crime-data-model`)

A research-oriented pipeline for converting surveillance video footage (sourced from the UCF-Crime dataset) into structured, Visual Genome-inspired **Crime Scene Graph Datasets**.

---

## Project Objective

The long-term objective is to automate the extraction and structuring of surveillance video data into multi-modal scene graph datasets containing:

- Video metadata and extracted frames
- Object detection with bounding boxes
- Consistent entity IDs across frames
- Observable object attributes and postures
- Subject–Predicate–Object scene graph relationships
- Temporal action observations and intervals
- Annotation uncertainty and confidence scores
- Annotated visualizations
- Structured CSV, JSON, and Excel exports

---

## Research Scope & Annotation Principles

- **Strictly Visually Observable**: Annotations must describe only what is directly observable in pixel data (spatial configuration, posture, physical contact, motion).
- **No Inferred Intent or Legal Guilt**: The system and annotators must **never** infer intent, motive, emotion, or legal guilt (e.g., labels such as `attacker`, `victim`, `assailant`, `criminal`, `punching`, `robbing` are prohibited).
- **Controlled Vocabulary**: Defined in [`annotation_pilot/ANNOTATION_GUIDE.md`](annotation_pilot/ANNOTATION_GUIDE.md) and preserved across pilot schemas.
- **Uncertainty & Confidence**: Ambiguities caused by low resolution, motion blur, compression artifacts, or overlapping silhouettes are explicitly recorded via `confidence_score` (`0.0–1.0`) and `uncertainty_flag` (`0` or `1`).

---

## Current Development Status

**Current Stage**: Stage 1B — Isolated GPU Environment, Generic Annotation Schema & Validation Foundation.

- **Implemented**:
  - Frame extraction, contact sheet generation, frame-to-frame similarity metrics, coarse/dense temporal action scanning, interaction-window extraction, and an interactive OpenCV frame viewer (`scripts/`).
  - 5-frame annotation pilot pack (`annotation_pilot/`), including the controlled vocabulary, annotation guide, staged pilot images, and CSV templates (containing illustrative example rows marked `ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH`).
  - Generic, open-world annotation schemas (`src/crime_scene_graph/schema.py`), configurable vocabulary profiles (`src/crime_scene_graph/vocabulary.py` with `generic` and `pilot_v1`), validation engine & CLI (`src/crime_scene_graph/validation.py`, `src/crime_scene_graph/cli.py`), and unit tests (`tests/test_schema_and_validation.py`).
- **Not Yet Implemented**:
  - Automated object detection, multi-object tracking, posture/attribute classification, scene graph relationship generation, temporal action detection, and unified CSV/JSON/Excel export automation.

### Schema & Vocabulary Separation
- **Generic Dataset Schema (`generic` profile)**: Supports arbitrary object categories, labels, relationship predicates, temporal action labels, model provenance (`model_prediction`, `human_annotation`, `human_reviewed`, `adjudicated_ground_truth`), review status, and extensible metadata without hardcoding fixed object classes.
- **Pilot Vocabulary Profile (`pilot_v1`)**: Preserves the strict controlled vocabulary from `annotation_pilot/ANNOTATION_GUIDE.md` as an optional, versioned profile rather than a global system constraint.

To run tests and validate the pilot templates:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m crime_scene_graph.cli --objects annotation_pilot/pilot_objects_template.csv --relationships annotation_pilot/pilot_relationships_template.csv --actions annotation_pilot/pilot_temporal_actions_template.csv --profile pilot_v1
```

See [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) for a full inventory and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the planned pipeline.

---

## Existing Pilot Dataset

- **Source Video**: `videos/Assault018_x264.mp4` (excluded from Git via `.gitignore`; 320×240, 30 FPS, ~12 seconds, ~360 frames).
- **Dense Interaction Window**: `1.500s` to `2.700s` (Frames 45–81; 37 consecutive frames).
- **5 Pilot Keyframes** (staged in `annotation_pilot/images/`):
  - `pilot_f01`: `frame_054_t1.800s.jpg` (Frame 54, `1.800s`)
  - `pilot_f02`: `frame_062_t2.067s.jpg` (Frame 62, `2.067s`)
  - `pilot_f03`: `frame_066_t2.200s.jpg` (Frame 66, `2.200s`)
  - `pilot_f04`: `frame_072_t2.400s.jpg` (Frame 72, `2.400s`)
  - `pilot_f05`: `frame_080_t2.667s.jpg` (Frame 80, `2.667s`)

> **Note**: Existing example rows in `annotation_pilot/pilot_*_template.csv` are illustrative examples (`ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH`), not verified ground truth.

---

## Intended Automated Pipeline (Planned)

1. **Video Ingestion & Frame Extraction** *(Implemented for pilot)*
2. **Object Detection & Tracking** *(Planned)* — bounding boxes and stable cross-frame `entity_id` assignment.
3. **Attribute & Posture Estimation** *(Planned)* — observable posture, occlusion, and confidence scoring.
4. **Scene Graph Relationship Extraction** *(Planned)* — directed `(subject, predicate, object)` triplets using the controlled vocabulary.
5. **Temporal Action Interval Detection** *(Planned)* — frame-grounded `[start_timestamp, end_timestamp]` intervals.
6. **Validation, Visualization & Multi-Format Export** *(Planned)* — CSV, JSON, Excel (`.xlsx`), and annotated overlays.

---

## Current Limitations

- **Low Source Resolution**: `Assault018_x264.mp4` is 320×240 with x264 compression and motion blur during rapid contact (`pilot_f02`).
- **Manual Pilot Stage**: Annotations are currently template-based and manual; no automated detection or tracking models are integrated yet.
- **CPU-Only Torch in Global Conda**: The host's global Conda environment has CPU-only PyTorch; GPU execution requires the project-local `.venv` (Python 3.10.11) configured with `requirements-gpu.txt`.
- **Single-Video Hardcoding**: Existing scripts target `videos/Assault018_x264.mp4` and fixed pilot frame windows.

---

## Setup & Usage (Existing Pilot Scripts)

1. **Clone and enter the repository**:
   ```powershell
   git clone https://github.com/himanibhammar/crime-data-model.git
   cd crime-data-model
   ```

2. **Create a Python 3.10 virtual environment** and install dependencies:
   ```powershell
   py -3.10 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   pip install -r requirements-gpu.txt
   ```

3. **Place source video** at `videos/Assault018_x264.mp4` and run the existing extraction scripts:
   ```powershell
   python scripts/extract_frames.py
   python scripts/generate_contact_sheet.py
   python scripts/find_action.py
   python scripts/extract_interaction_frames.py
   python scripts/inspect_frames.py frames/interaction_frames
   ```
