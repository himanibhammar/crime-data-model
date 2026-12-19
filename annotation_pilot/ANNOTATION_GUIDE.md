# CrimeSceneGraph: Annotation Pilot Guide

This guide establishes the annotation protocol for the 5-frame pilot extracted from `videos/Assault018_x264.mp4`. It is designed for beginners and follows Visual Genome principles adapted for surveillance video scene graphs.

> [!IMPORTANT]
> **Core Scientific Rule**: Annotate strictly what is **visually observable** in the pixels. Never infer intent, motive, emotion, or legal guilt (e.g., do not label an individual as `attacker` or `victim`, and do not label an interaction as `assault` or `punching` unless indisputable pixel evidence shows it).

---

## 1. Candidate Pilot Frames

The 5 selected keyframes capture the complete progression of the interaction window:

| Pilot ID | Filename | Frame Index | Timestamp | Physical Configuration |
| :--- | :--- | :---: | :---: | :--- |
| `pilot_f01` | [`frame_054_t1.800s.jpg`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/frame_054_t1.800s.jpg) | 54 | 1.800s | **Pre-Contact**: Two upright figures facing each other on sidewalk. |
| `pilot_f02` | [`frame_062_t2.067s.jpg`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/frame_062_t2.067s.jpg) | 62 | 2.067s | **Physical Convergence**: Silhouettes overlap in direct physical contact. |
| `pilot_f03` | [`frame_066_t2.200s.jpg`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/frame_066_t2.200s.jpg) | 66 | 2.200s | **Dynamic Descent**: Person 1 falling toward pavement at ~45° angle. |
| `pilot_f04` | [`frame_072_t2.400s.jpg`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/frame_072_t2.400s.jpg) | 72 | 2.400s | **Prone / Over**: Person 1 horizontal on ground; Person 2 bent over. |
| `pilot_f05` | [`frame_080_t2.667s.jpg`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/frame_080_t2.667s.jpg) | 80 | 2.667s | **Departure**: Person 2 walking northward away; Person 1 prone. |

All 5 images are staged in [`annotation_pilot/images/`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/images/) ready for manual labeling.

---

## 2. Core Concepts & Definitions

### A. Objects & Bounding Boxes (`bbox`)
- **Object**: A distinct, physically grounded entity in the scene (e.g., `person`, `vehicle`, `sidewalk`, `doorway`).
- **Bounding Box Coordinates**: Recorded as `[bbox_xmin, bbox_ymin, bbox_xmax, bbox_ymax]` relative to the native $320 \times 240$ pixel resolution.
  - Coordinate origin `(0, 0)` is the top-left corner.
  - $x$-range: $0 \dots 320$, $y$-range: $0 \dots 240$.
  - Boxes must be tightly fitted around the visible boundaries of the object.

### B. Stable Entity IDs Across Frames
Surveillance videos involve tracking the same actors across time. An entity **must maintain the same ID** across all frames in which it appears:
- `person_1`: The person walking along the sidewalk who ends up on the ground. (Remains `person_1` when standing, falling, and prone).
- `person_2`: The person emerging from the left entrance who later departs up the sidewalk. (Remains `person_2` throughout).
- `vehicle_van`: The parked white utility van along the curb.
- `sidewalk_1`: The concrete pedestrian walkway pavement.

### C. Observable Attributes vs. Inferred Intent
- **Observable Attributes**: Quantifiable physical properties visible in the image.
  - Posture: `standing_upright`, `bending_over`, `falling`, `lying_prone`.
  - Clothing color: `dark_jacket`, `light_shirt`, `dark_trousers`.
  - Motion state: `moving_forward`, `stationary`, `descending`.
- **Inferred Intent (STRICTLY PROHIBITED)**:
  - Do NOT assign labels like `angry`, `aggressive`, `victim`, `suspect`, `thief`, or `defensive`.

### D. Relationships & Visual Genome Triplets
A relationship connects two entities in a directed graph:
$$\text{Triplet} = (\text{Subject Entity}, \text{Predicate}, \text{Object Entity})$$
- **Subject**: The source entity (e.g., `person_1`).
- **Predicate**: A directional spatial, physical, or comparative verb/preposition (e.g., `standing_on`, `in_contact_with`, `lying_on`, `near`).
- **Object**: The destination entity (e.g., `sidewalk_1`, `person_2`).

### E. Temporal Actions
While scene graph triplets describe static spatial configurations within a single frame, **Temporal Actions** describe dynamic intervals across video frames:
- Form: `[start_timestamp, end_timestamp]` with an action verb (e.g., `walking_forward`, `falling_to_ground`, `walking_away_from`).
- Grounded in video frame indices (e.g., Frame 45 to Frame 54).

### F. Confidence & Uncertainty Flagging
- **`confidence_score`** ($0.0 \dots 1.0$):
  - `1.0`: Completely clear and unambiguous.
  - `0.7 – 0.9`: Reasonably confident, minor blur or small pixel footprint.
  - `< 0.7`: Significant ambiguity due to compression or occlusion.
- **`uncertainty_flag`** (`0` or `1`):
  - Set to `1` whenever heavy motion blur, macroblocking, or overlapping silhouettes make exact object boundaries or contact points ambiguous.

---

## 3. Controlled Initial Vocabulary

To ensure consistent annotations, use exclusively the following standard vocabulary:

### 1. Object Categories & Subcategories
- **People**:
  - Category: `person` | Subcategory: `adult`
- **Vehicles**:
  - Category: `vehicle` | Subcategory: `van`, `car`
- **Surfaces & Infrastructure**:
  - Category: `surface` | Subcategory: `sidewalk`, `road`
  - Category: `structure` | Subcategory: `doorway`, `building_wall`

### 2. Observable Postures & Movements
- `standing_upright`: Both feet planted or walking with upright spine.
- `bending_over`: Torso tilted downward at $> 30^\circ$ relative to vertical while feet/knees support weight.
- `mid_fall`: Body tilted between $30^\circ$ and $80^\circ$ without self-supporting feet contact.
- `lying_prone`: Body horizontal along pavement with $> 70\%$ surface contact.
- `stationary`: No spatial translation relative to ground.

### 3. Relationship Predicates
- **Spatial Predicates**:
  - `standing_on` (Person $\rightarrow$ Surface)
  - `lying_on` (Person $\rightarrow$ Surface)
  - `near` (Entity A $\leftrightarrow$ Entity B, within ~2 meters)
  - `facing` (Person A $\rightarrow$ Person B)
  - `in_front_of` / `behind` (Relative camera depth)
  - `parked_beside` (Vehicle $\rightarrow$ Surface)
- **Interaction & Physical Contact Predicates**:
  - `in_contact_with` (Silhouettes physically touching or colliding)
  - `bent_over` (Person A standing/leaning over Person B on ground)
  - `walking_away_from` (Person A moving in opposite direction to Person B)

---

## 4. Annotation Rules for Edge Cases

1. **Occlusion Handling**:
   - If an entity is partially occluded (e.g., `person_2` partially behind the door frame in `pilot_f01`), draw the bounding box only around the **visible pixels**. Mark `occlusion_level = partial`.
2. **Silhouette Fusion in Collision (`pilot_f02`)**:
   - In `frame_062_t2.067s.jpg`, the two dark figures blend into a single dark cluster.
   - Separate the bounding boxes based on head/shoulder peaks and foot positions as best as possible.
   - Set `uncertainty_flag = 1` and lower `confidence_score` to $0.75 - 0.80$.
3. **Prohibited Labels**:
   - Prohibited verbs: `punching`, `kicking`, `strangling`, `shooting`, `robbing`.
   - Prohibited nouns: `assailant`, `victim`, `criminal`, `weapon` (unless a weapon is clearly visible as an isolated object, which is not present here).

---

## 5. Illustrative Annotation Examples

> [!NOTE]
> The examples below are **illustrative reference examples** to guide your annotation structure, **not final verified ground truth**.

### Example 1: `pilot_f01` (`frame_054_t1.800s.jpg` @ 1.800s)
- **Visible Scene**: Person 1 walking downward; Person 2 emerging from left doorway; van parked on curb.
- **Objects**:
  - `person_1`: `bbox = [50, 30, 85, 115]`, `standing_upright`, `confidence = 0.95`
  - `person_2`: `bbox = [42, 40, 70, 110]`, `standing_upright`, `occlusion = partial`, `confidence = 0.90`
  - `vehicle_van`: `bbox = [160, 25, 320, 180]`, `stationary`, `confidence = 0.99`
  - `sidewalk_1`: `bbox = [10, 30, 220, 240]`, `static`, `confidence = 0.98`
- **Relationships**:
  - `(person_1, standing_on, sidewalk_1)`
  - `(person_2, standing_on, sidewalk_1)`
  - `(person_2, facing, person_1)`
  - `(person_1, near, person_2)`
  - `(vehicle_van, parked_beside, sidewalk_1)`

### Example 2: `pilot_f03` (`frame_066_t2.200s.jpg` @ 2.200s)
- **Visible Scene**: Person 1 is suspended mid-fall towards the pavement; Person 2 is leaning forward above them.
- **Objects**:
  - `person_1`: `bbox = [58, 48, 110, 105]`, `mid_fall`, `confidence = 0.88`, `uncertainty = 1`
  - `person_2`: `bbox = [52, 32, 85, 95]`, `bending_over`, `confidence = 0.88`
- **Relationships**:
  - `(person_1, falling_toward, sidewalk_1)`
  - `(person_2, near, person_1)`

### Example 3: `pilot_f04` (`frame_072_t2.400s.jpg` @ 2.400s)
- **Visible Scene**: Person 1 is lying horizontal on pavement; Person 2 is bent directly over Person 1.
- **Objects**:
  - `person_1`: `bbox = [62, 54, 138, 92]`, `lying_prone`, `confidence = 0.98`
  - `person_2`: `bbox = [52, 34, 88, 96]`, `bending_over`, `confidence = 0.92`
- **Relationships**:
  - `(person_1, lying_on, sidewalk_1)`
  - `(person_2, bent_over, person_1)`

---

## 6. How to Use Roboflow for Manual Bounding Box Annotation

You can use Roboflow's free web tool to draw precise bounding boxes on the 5 candidate images.

> [!NOTE]
> This guide provides step-by-step instructions for you to perform in your own browser. We have not accessed, modified, or connected to your personal Roboflow account.

### Step 1: Create a Free Project in Roboflow
1. Go to [app.roboflow.com](https://app.roboflow.com/) in your web browser and sign in.
2. Click **Create New Project**.
3. Set:
   - **Project Name**: `CrimeSceneGraph-Pilot`
   - **Project Type**: **Object Detection (Bounding Box)**
   - **Annotation Group**: `objects` (default)
4. Click **Create Project**.

### Step 2: Upload the 5 Pilot Images
1. In the project dashboard, select the **Upload Data** tab.
2. Drag and drop the 5 images from your project directory:
   - Path: `d:\data\vs code\crime-data-model\annotation_pilot\images\`
   - Select: `frame_054_t1.800s.jpg`, `frame_062_t2.067s.jpg`, `frame_066_t2.200s.jpg`, `frame_072_t2.400s.jpg`, `frame_080_t2.667s.jpg`
3. Click **Save and Continue** to stage the images.

### Step 3: Draw Bounding Boxes
1. Click on the first image (`frame_054_t1.800s.jpg`) to enter the annotation editor.
2. Press <kbd>B</kbd> or select the **Bounding Box** tool.
3. Draw a tight rectangle around each entity:
   - Label for Person 1: `person`
   - Label for Person 2: `person`
   - Label for the Van: `vehicle`
   - Label for the building entrance/frame: `doorway`
4. Repeat for all 5 images. Press <kbd>→</kbd> or click the checkmark to save and move to the next image.

### Step 4: Export Coordinates to Your Pilot Template
1. In Roboflow, navigate to **Generate Version** $\rightarrow$ select default preprocessing (keep original 320x240 size).
2. Click **Export Dataset** and choose **CSV** or **Pascal VOC XML**.
3. Open the downloaded CSV or XML files. Copy the bounding box coordinates (`xmin, ymin, xmax, ymax`) into your local file:
   - [`annotation_pilot/pilot_objects_template.csv`](file:///d:/data/vs%20code/crime-data-model/annotation_pilot/pilot_objects_template.csv)
4. Add the corresponding `entity_id` (`person_1`, `person_2`), posture attributes, and confidence scores.
