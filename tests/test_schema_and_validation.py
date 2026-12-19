"""Unit tests for Crime Scene Graph generic schema, vocabulary profiles, and validation."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from crime_scene_graph.schema import (
    ILLUSTRATIVE_MARKER,
    BoundingBox,
    ObjectRecord,
    Provenance,
    RelationshipRecord,
    ReviewStatus,
    TemporalActionRecord,
)
from crime_scene_graph.validation import (
    validate_dataset_files,
    validate_object_records,
    validate_relationship_records,
    validate_temporal_action_records,
)
from crime_scene_graph.vocabulary import GENERIC_PROFILE, PILOT_PROFILE


class TestSchemaAndValidation(unittest.TestCase):
    def test_arbitrary_object_categories_allowed_in_generic_profile(self) -> None:
        obj = ObjectRecord(
            video_id="Shop001.mp4",
            frame_id="f001",
            timestamp_seconds=1.2,
            entity_id="forklift_1",
            category="industrial_machinery",
            label="electric_forklift",
            bbox=BoundingBox(10, 20, 120, 140),
            image_width=640,
            image_height=480,
            confidence_score=0.91,
            detection_model="yolov8x",
            detection_model_version="8.2.0",
            tracking_id="trk_07",
            provenance=Provenance.MODEL_PREDICTION.value,
            review_status=ReviewStatus.PENDING_REVIEW.value,
            attributes={"color": "yellow"},
        )
        res = validate_object_records([(1, obj)], profile=GENERIC_PROFILE)
        self.assertTrue(res.is_valid, res.summary())

    def test_valid_and_invalid_bounding_boxes(self) -> None:
        invalid_boxes = [
            BoundingBox(-1, 10, 50, 50),
            BoundingBox(60, 10, 50, 50),   # xmin >= xmax
            BoundingBox(10, 60, 50, 50),   # ymin >= ymax
            BoundingBox(10, 10, 350, 50),  # exceeds image_width=320
            BoundingBox(10, 10, 50, 260),  # exceeds image_height=240
        ]
        for idx, bbox in enumerate(invalid_boxes, start=1):
            obj = ObjectRecord(
                video_id="v1.mp4",
                frame_id="f1",
                timestamp_seconds=0.5,
                entity_id=f"obj_{idx}",
                category="backpack",
                label="backpack",
                bbox=bbox,
                image_width=320,
                image_height=240,
            )
            res = validate_object_records([(idx, obj)], profile=GENERIC_PROFILE)
            self.assertFalse(res.is_valid, f"Expected invalid bbox for {bbox}")

    def test_unknown_predicate_under_generic_vs_strict_pilot_profile(self) -> None:
        rel = RelationshipRecord(
            relationship_id="rel_1",
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=1.0,
            subject_entity_id="person_1",
            predicate="carrying_box_into",
            object_entity_id="warehouse_1",
            confidence_score=0.85,
        )
        generic_res = validate_relationship_records([(1, rel)], profile=GENERIC_PROFILE)
        self.assertTrue(generic_res.is_valid, generic_res.summary())

        pilot_res = validate_relationship_records([(1, rel)], profile=PILOT_PROFILE)
        self.assertFalse(pilot_res.is_valid)
        self.assertTrue(any(i.code == "VOCABULARY_PREDICATE_VIOLATION" for i in pilot_res.errors))

    def test_entity_reference_integrity(self) -> None:
        known = {"v1.mp4": {"person_1", "sidewalk_1"}}
        rel = RelationshipRecord(
            relationship_id="rel_1",
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=1.0,
            subject_entity_id="person_1",
            predicate="near",
            object_entity_id="missing_entity_99",
        )
        res = validate_relationship_records(
            [(1, rel)], profile=GENERIC_PROFILE, known_entities_by_video=known
        )
        self.assertFalse(res.is_valid)
        self.assertTrue(any(i.code == "UNKNOWN_ENTITY_REFERENCE" for i in res.errors))

        act = TemporalActionRecord(
            action_id="act_1",
            video_id="v1.mp4",
            subject_entity_id="ghost_actor",
            target_entity_id="person_1",
            start_frame_index=10,
            end_frame_index=20,
            start_timestamp_seconds=0.33,
            end_timestamp_seconds=0.67,
            action_label="walking_forward",
        )
        act_res = validate_temporal_action_records(
            [(1, act)], profile=GENERIC_PROFILE, known_entities_by_video=known
        )
        self.assertFalse(act_res.is_valid)
        self.assertTrue(any(i.code == "UNKNOWN_ENTITY_REFERENCE" for i in act_res.errors))

    def test_duplicate_ids(self) -> None:
        o1 = ObjectRecord("v1.mp4", "f1", 0.0, "e1", "cart", "cart")
        o2 = ObjectRecord("v1.mp4", "f1", 0.0, "e1", "cart", "cart")
        self.assertTrue(
            any(i.code == "DUPLICATE_ENTITY_ID" for i in validate_object_records([(1, o1), (2, o2)]).errors)
        )

        r1 = RelationshipRecord("r1", "v1.mp4", "e1", "near", "e2", frame_id="f1")
        r2 = RelationshipRecord("r1", "v1.mp4", "e1", "near", "e2", frame_id="f2")
        self.assertTrue(
            any(
                i.code == "DUPLICATE_RELATIONSHIP_ID"
                for i in validate_relationship_records([(1, r1), (2, r2)]).errors
            )
        )

        a1 = TemporalActionRecord("a1", "v1.mp4", "e1", 1, 5, 0.1, 0.5, "moving")
        a2 = TemporalActionRecord("a1", "v1.mp4", "e1", 6, 10, 0.6, 1.0, "stopping")
        self.assertTrue(
            any(
                i.code == "DUPLICATE_ACTION_ID"
                for i in validate_temporal_action_records([(1, a1), (2, a2)]).errors
            )
        )

    def test_invalid_temporal_intervals(self) -> None:
        act = TemporalActionRecord(
            action_id="a1",
            video_id="v1.mp4",
            subject_entity_id="e1",
            start_frame_index=50,
            end_frame_index=40,
            start_timestamp_seconds=2.5,
            end_timestamp_seconds=1.5,
            action_label="walking",
        )
        res = validate_temporal_action_records([(1, act)])
        self.assertFalse(res.is_valid)
        codes = {i.code for i in res.errors}
        self.assertIn("INVALID_TEMPORAL_INTERVAL", codes)

    def test_confidence_ranges_and_uncertainty(self) -> None:
        obj = ObjectRecord(
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=0.1,
            entity_id="e1",
            category="crate",
            label="crate",
            confidence_score=1.25,
            uncertainty_flag=2,
        )
        res = validate_object_records([(1, obj)])
        codes = {i.code for i in res.errors}
        self.assertIn("CONFIDENCE_OUT_OF_RANGE", codes)
        self.assertIn("INVALID_UNCERTAINTY_FLAG", codes)

    def test_provenance_and_review_states(self) -> None:
        bad_model_promo = ObjectRecord(
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=0.1,
            entity_id="e1",
            category="bicycle",
            label="bicycle",
            provenance=Provenance.MODEL_PREDICTION.value,
            review_status=ReviewStatus.APPROVED.value,
        )
        res = validate_object_records([(1, bad_model_promo)])
        self.assertFalse(res.is_valid)
        self.assertTrue(any(i.code == "UNREVIEWED_MODEL_PROMOTION" for i in res.errors))

        bad_prov = ObjectRecord(
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=0.1,
            entity_id="e2",
            category="bicycle",
            label="bicycle",
            provenance="magic_oracle",
            review_status="approved",
        )
        res2 = validate_object_records([(1, bad_prov)])
        self.assertTrue(any(i.code == "INVALID_PROVENANCE" for i in res2.errors))

    def test_illustrative_example_detection_and_protection(self) -> None:
        obj = ObjectRecord(
            video_id="v1.mp4",
            frame_id="f1",
            timestamp_seconds=1.8,
            entity_id="person_1",
            category="person",
            label="adult",
            provenance=Provenance.ADJUDICATED_GROUND_TRUTH.value,
            review_status=ReviewStatus.APPROVED.value,
            annotator_notes=f"{ILLUSTRATIVE_MARKER}: demo row",
            is_illustrative=True,
        )
        res = validate_object_records([(1, obj)])
        self.assertEqual(res.illustrative_row_count, 1)
        self.assertTrue(any(i.code == "ILLUSTRATIVE_EXAMPLE_ROW" for i in res.warnings))
        self.assertTrue(any(i.code == "ILLUSTRATIVE_MARKED_AS_GROUND_TRUTH" for i in res.errors))

    def test_empty_annotation_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            empty_csv = tmp / "empty.csv"
            empty_csv.write_text("", encoding="utf-8")

            header_only_csv = tmp / "header_only.csv"
            header_only_csv.write_text(
                "video_id,frame_id,timestamp_seconds,entity_id,category,label\n",
                encoding="utf-8",
            )

            res_empty = validate_dataset_files(objects_csv=empty_csv)
            self.assertTrue(res_empty.is_valid)
            self.assertTrue(any(i.code == "EMPTY_ANNOTATION_FILE" for i in res_empty.warnings))

            res_header = validate_dataset_files(objects_csv=header_only_csv)
            self.assertTrue(res_header.is_valid)
            self.assertTrue(any(i.code == "EMPTY_ANNOTATION_FILE" for i in res_header.warnings))

    def test_existing_pilot_templates_read_only_validation(self) -> None:
        pilot_dir = PROJECT_ROOT / "annotation_pilot"
        res = validate_dataset_files(
            objects_csv=pilot_dir / "pilot_objects_template.csv",
            relationships_csv=pilot_dir / "pilot_relationships_template.csv",
            temporal_actions_csv=pilot_dir / "pilot_temporal_actions_template.csv",
            profile=PILOT_PROFILE,
        )
        self.assertTrue(res.is_valid, res.summary())
        self.assertGreaterEqual(res.illustrative_row_count, 16)
        self.assertEqual(res.placeholder_row_count, 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
