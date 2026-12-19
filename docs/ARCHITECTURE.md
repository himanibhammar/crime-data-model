# System Architecture

This document describes the current frame-extraction/pilot foundation and the **planned** automated Crime Scene Graph pipeline. Components marked `[IMPLEMENTED]` exist in the repository today; components marked `[PLANNED]` are proposed for future stages.

---

## High-Level Pipeline

```text
[UCF-Crime Video (.mp4)]
        │
        ▼
1. Video Ingestion & Frame Extraction        [IMPLEMENTED - Pilot Scripts]
        │
        ▼
2. Object Detection & Multi-Object Tracking  [PLANNED]
        │
        ▼
3. Observable Attribute & Posture Estimation [PLANNED]
        │
        ▼
4. Scene Graph Relationship Extraction       [PLANNED]
        │
        ▼
5. Temporal Action Interval Detection        [PLANNED]
        │
        ▼
6. Validation, Visualization & Exports       [PLANNED]
   (CSV, JSON, Excel, Annotated Media)
```

---

## Component Breakdown

### 0. Generic Schema & Vocabulary Profiles `[IMPLEMENTED]`
- **Modules**: `src/crime_scene_graph/schema.py`, `src/crime_scene_graph/vocabulary.py`, `src/crime_scene_graph/validation.py`, `src/crime_scene_graph/cli.py`.
- **Generic Schema vs. Pilot Profile**:
  - The **Generic Dataset Schema** (`generic` profile) imposes no closed-world restriction on object `category`/`label`, relationship `predicate`, or `action_label`, enabling arbitrary surveillance scenes and open-vocabulary detectors.
  - The **Pilot Vocabulary Profile** (`pilot_v1`) enforces the controlled vocabulary of `annotation_pilot/ANNOTATION_GUIDE.md` only when explicitly selected.
  - **Ground-Truth Protection**: Distinguishes `model_prediction`, `human_annotation`, `human_reviewed`, `adjudicated_ground_truth`, and `illustrative_example`, blocking unreviewed model predictions or illustrative rows from being marked as approved ground truth.

### 1. Video Ingestion & Frame Extraction `[IMPLEMENTED]`
- **Modules**: `scripts/extract_frames.py`, `scripts/find_action.py`, `scripts/extract_interaction_frames.py`, `scripts/generate_contact_sheet.py`, `scripts/inspect_frames.py`.
- **Outputs**: Raw JPEGs, CSV manifests (`frame_manifest.csv`, `action_scan_manifest.csv`, `manifest.csv`), contact sheets, and preview clips.
- **Planned generalization `[PLANNED]`**: Parameterize video paths, FPS/window selection, and batch processing across multiple UCF-Crime clips.

### 2. Object Detection & Multi-Object Tracking `[PLANNED]`
- **Purpose**: Detect `person`, `vehicle`, `surface`, and `structure` entities per frame and assign temporally consistent `entity_id` values (e.g., `person_1`, `person_2`, `vehicle_van`).
- **Planned Stack**: Ultralytics YOLO for bounding-box detection paired with ByteTrack (or equivalent MOT tracker) for ID persistence across occlusions and rapid motion.
- **Constraints**: Outputs must map to the controlled object categories/subcategories in `annotation_pilot/ANNOTATION_GUIDE.md` and emit `confidence_score` and `uncertainty_flag` when silhouettes overlap.

### 3. Observable Attribute & Posture Estimation `[PLANNED]`
- **Purpose**: Classify strictly observable physical states (`standing_upright`, `bending_over`, `mid_fall`, `lying_prone`, `stationary`) and `occlusion_level` (`none`, `partial`) without inferring intent or emotion.

### 4. Scene Graph Relationship Extraction `[PLANNED]`
- **Purpose**: Generate frame-level directed triplets `(subject_entity_id, predicate, object_entity_id)` using spatial predicates (`standing_on`, `lying_on`, `near`, `facing`, `in_front_of`, `behind`, `parked_beside`) and interaction predicates (`in_contact_with`, `bent_over`, `walking_away_from`).
- **Schema Alignment**: Matches `annotation_pilot/pilot_relationships_template.csv`.

### 5. Temporal Action Interval Detection `[PLANNED]`
- **Purpose**: Aggregate frame-level state transitions into `[start_timestamp_seconds, end_timestamp_seconds]` and `[start_frame_index, end_frame_index]` intervals matching `annotation_pilot/pilot_temporal_actions_template.csv`.

### 6. Validation, Visualization & Multi-Format Exports `[PLANNED]`
- **Validation**: Enforce controlled vocabulary compliance, bounding-box bounds (`0..width`, `0..height`), and prohibited-label checks.
- **Visualization**: Render bounding boxes, `entity_id`s, posture tags, and relationship overlays onto frames and slow-motion previews.
- **Exports**: Structured CSV, Visual Genome-style JSON scene graphs, and multi-sheet Excel (`.xlsx`) workbooks.
