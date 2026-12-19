"""Validation engine and CSV loaders for Crime Scene Graph annotations."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from crime_scene_graph.schema import (
    ILLUSTRATIVE_MARKER,
    BoundingBox,
    ObjectRecord,
    OcclusionLevel,
    Provenance,
    RelationshipRecord,
    ReviewStatus,
    TemporalActionRecord,
    Visibility,
)
from crime_scene_graph.vocabulary import GENERIC_PROFILE, VocabularyProfile

_VALID_PROVENANCES = {p.value for p in Provenance}
_VALID_REVIEW_STATUSES = {r.value for r in ReviewStatus}
_VALID_OCCLUSIONS = {o.value for o in OcclusionLevel}
_VALID_VISIBILITIES = {v.value for v in Visibility}


@dataclass(frozen=True)
class ValidationIssue:
    """Single validation error or warning with file and row context."""

    level: str  # "error" or "warning"
    code: str
    message: str
    file_path: Optional[str] = None
    row_number: Optional[int] = None
    field: Optional[str] = None

    def format(self) -> str:
        loc_parts = []
        if self.file_path:
            loc_parts.append(self.file_path)
        if self.row_number is not None:
            loc_parts.append(f"row {self.row_number}")
        if self.field:
            loc_parts.append(f"field '{self.field}'")
        loc = f" ({', '.join(loc_parts)})" if loc_parts else ""
        return f"[{self.level.upper()}] {self.code}{loc}: {self.message}"


@dataclass
class ValidationResult:
    """Aggregated validation result across one or more annotation tables."""

    issues: list[ValidationIssue] = field(default_factory=list)
    illustrative_row_count: int = 0
    placeholder_row_count: int = 0
    record_counts: dict[str, int] = field(default_factory=dict)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.level == "warning"]

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def add(self, issue: ValidationIssue) -> None:
        self.issues.append(issue)

    def merge(self, other: ValidationResult) -> None:
        self.issues.extend(other.issues)
        self.illustrative_row_count += other.illustrative_row_count
        self.placeholder_row_count += other.placeholder_row_count
        for k, v in other.record_counts.items():
            self.record_counts[k] = self.record_counts.get(k, 0) + v

    def summary(self) -> str:
        lines = [
            f"Validation {'PASSED' if self.is_valid else 'FAILED'}: "
            f"{len(self.errors)} error(s), {len(self.warnings)} warning(s)",
            f"Records: {self.record_counts}",
        ]
        if self.illustrative_row_count:
            lines.append(
                f"Illustrative example rows detected (not ground truth): {self.illustrative_row_count}"
            )
        if self.placeholder_row_count:
            lines.append(f"Incomplete template placeholder rows: {self.placeholder_row_count}")
        for issue in self.issues:
            lines.append("  " + issue.format())
        return "\n".join(lines)


def _clean_str(val: Optional[str]) -> str:
    return (val or "").strip()


def _parse_optional_float(
    raw: Optional[str],
    field_name: str,
    file_path: Optional[str],
    row_num: int,
    result: ValidationResult,
) -> Optional[float]:
    text = _clean_str(raw)
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        result.add(
            ValidationIssue(
                "error",
                "INVALID_FLOAT",
                f"Expected numeric value, got '{text}'.",
                file_path,
                row_num,
                field_name,
            )
        )
        return None


def _parse_optional_int(
    raw: Optional[str],
    field_name: str,
    file_path: Optional[str],
    row_num: int,
    result: ValidationResult,
) -> Optional[int]:
    text = _clean_str(raw)
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        result.add(
            ValidationIssue(
                "error",
                "INVALID_INT",
                f"Expected integer value, got '{text}'.",
                file_path,
                row_num,
                field_name,
            )
        )
        return None


def _has_illustrative_marker(row: dict[str, str]) -> bool:
    return any(ILLUSTRATIVE_MARKER in (v or "") for v in row.values())


def _resolve_provenance_and_review(
    row: dict[str, str],
    is_illustrative: bool,
) -> tuple[str, str]:
    prov = _clean_str(row.get("provenance"))
    rev = _clean_str(row.get("review_status"))
    if is_illustrative:
        if not prov:
            prov = Provenance.ILLUSTRATIVE_EXAMPLE.value
        if not rev:
            rev = ReviewStatus.ILLUSTRATIVE_ONLY.value
    else:
        if not prov:
            prov = Provenance.HUMAN_ANNOTATION.value
        if not rev:
            rev = ReviewStatus.UNREVIEWED.value
    return prov, rev


def _validate_provenance_and_review(
    provenance: str,
    review_status: str,
    is_illustrative: bool,
    file_path: Optional[str],
    row_num: Optional[int],
    result: ValidationResult,
) -> None:
    if provenance not in _VALID_PROVENANCES:
        result.add(
            ValidationIssue(
                "error",
                "INVALID_PROVENANCE",
                f"Unknown provenance '{provenance}'. Allowed: {sorted(_VALID_PROVENANCES)}.",
                file_path,
                row_num,
                "provenance",
            )
        )
    if review_status not in _VALID_REVIEW_STATUSES:
        result.add(
            ValidationIssue(
                "error",
                "INVALID_REVIEW_STATUS",
                f"Unknown review_status '{review_status}'. Allowed: {sorted(_VALID_REVIEW_STATUSES)}.",
                file_path,
                row_num,
                "review_status",
            )
        )

    # Ground-truth protection: never auto-promote model predictions.
    if (
        provenance == Provenance.MODEL_PREDICTION.value
        and review_status == ReviewStatus.APPROVED.value
    ):
        result.add(
            ValidationIssue(
                "error",
                "UNREVIEWED_MODEL_PROMOTION",
                "A 'model_prediction' cannot have review_status='approved' without human review provenance.",
                file_path,
                row_num,
                "review_status",
            )
        )

    # Illustrative example rows must never be treated as verified ground truth.
    if is_illustrative:
        result.illustrative_row_count += 1
        result.add(
            ValidationIssue(
                "warning",
                "ILLUSTRATIVE_EXAMPLE_ROW",
                f"Row contains '{ILLUSTRATIVE_MARKER}' and is NOT verified ground truth.",
                file_path,
                row_num,
                "annotator_notes",
            )
        )
        if provenance == Provenance.ADJUDICATED_GROUND_TRUTH.value or (
            review_status == ReviewStatus.APPROVED.value
        ):
            result.add(
                ValidationIssue(
                    "error",
                    "ILLUSTRATIVE_MARKED_AS_GROUND_TRUTH",
                    "Illustrative example row cannot be marked as approved or adjudicated_ground_truth.",
                    file_path,
                    row_num,
                    "provenance",
                )
            )


def _validate_confidence_and_uncertainty(
    confidence: Optional[float],
    uncertainty_flag: Optional[int],
    file_path: Optional[str],
    row_num: Optional[int],
    result: ValidationResult,
) -> None:
    if confidence is not None and not (0.0 <= confidence <= 1.0):
        result.add(
            ValidationIssue(
                "error",
                "CONFIDENCE_OUT_OF_RANGE",
                f"confidence_score must be in [0.0, 1.0], got {confidence}.",
                file_path,
                row_num,
                "confidence_score",
            )
        )
    if uncertainty_flag is not None and uncertainty_flag not in (0, 1):
        result.add(
            ValidationIssue(
                "error",
                "INVALID_UNCERTAINTY_FLAG",
                f"uncertainty_flag must be 0 or 1, got {uncertainty_flag}.",
                file_path,
                row_num,
                "uncertainty_flag",
            )
        )


def _check_prohibited_term(
    value: Optional[str],
    field_name: str,
    profile: VocabularyProfile,
    file_path: Optional[str],
    row_num: Optional[int],
    result: ValidationResult,
) -> None:
    if not value:
        return
    if value.lower() in profile.prohibited_labels:
        level = "error" if profile.strict else "warning"
        result.add(
            ValidationIssue(
                level,
                "PROHIBITED_INTENT_LABEL",
                f"Label '{value}' implies intent/guilt/prohibited action under '{profile.name}'.",
                file_path,
                row_num,
                field_name,
            )
        )


def validate_object_records(
    records: Iterable[tuple[Optional[int], ObjectRecord]],
    profile: VocabularyProfile = GENERIC_PROFILE,
    file_path: Optional[str] = None,
) -> ValidationResult:
    """Validate a sequence of (row_number, ObjectRecord) items."""
    result = ValidationResult()
    seen_ids: set[tuple[str, str, str]] = set()
    count = 0

    for row_num, rec in records:
        count += 1
        for req_name, req_val in [
            ("video_id", rec.video_id),
            ("frame_id", rec.frame_id),
            ("entity_id", rec.entity_id),
            ("category", rec.category),
            ("label", rec.label),
        ]:
            if not _clean_str(req_val):
                result.add(
                    ValidationIssue(
                        "error",
                        "MISSING_REQUIRED_FIELD",
                        f"Required field '{req_name}' is empty.",
                        file_path,
                        row_num,
                        req_name,
                    )
                )

        if rec.frame_index is not None and rec.frame_index < 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_FRAME_INDEX",
                    f"frame_index must be >= 0, got {rec.frame_index}.",
                    file_path,
                    row_num,
                    "frame_index",
                )
            )
        if rec.timestamp_seconds is None or rec.timestamp_seconds < 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TIMESTAMP",
                    f"timestamp_seconds must be >= 0, got {rec.timestamp_seconds}.",
                    file_path,
                    row_num,
                    "timestamp_seconds",
                )
            )

        key = (rec.video_id, rec.frame_id, rec.entity_id)
        if rec.video_id and rec.frame_id and rec.entity_id:
            if key in seen_ids:
                result.add(
                    ValidationIssue(
                        "error",
                        "DUPLICATE_ENTITY_ID",
                        f"Duplicate entity_id '{rec.entity_id}' in frame '{rec.frame_id}' (video '{rec.video_id}').",
                        file_path,
                        row_num,
                        "entity_id",
                    )
                )
            seen_ids.add(key)

        if rec.image_width is not None and rec.image_width <= 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_IMAGE_DIMENSIONS",
                    f"image_width must be > 0, got {rec.image_width}.",
                    file_path,
                    row_num,
                    "image_width",
                )
            )
        if rec.image_height is not None and rec.image_height <= 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_IMAGE_DIMENSIONS",
                    f"image_height must be > 0, got {rec.image_height}.",
                    file_path,
                    row_num,
                    "image_height",
                )
            )

        if rec.bbox is not None:
            b = rec.bbox
            if b.xmin < 0 or b.ymin < 0:
                result.add(
                    ValidationIssue(
                        "error",
                        "INVALID_BBOX",
                        f"Bounding box coordinates must be >= 0, got ({b.xmin}, {b.ymin}, {b.xmax}, {b.ymax}).",
                        file_path,
                        row_num,
                        "bbox",
                    )
                )
            if b.xmin >= b.xmax or b.ymin >= b.ymax:
                result.add(
                    ValidationIssue(
                        "error",
                        "INVALID_BBOX",
                        f"Bounding box must satisfy xmin < xmax and ymin < ymax, got ({b.xmin}, {b.ymin}, {b.xmax}, {b.ymax}).",
                        file_path,
                        row_num,
                        "bbox",
                    )
                )
            if rec.image_width is not None and rec.image_width > 0 and b.xmax > rec.image_width:
                result.add(
                    ValidationIssue(
                        "error",
                        "BBOX_OUT_OF_BOUNDS",
                        f"bbox_xmax ({b.xmax}) exceeds image_width ({rec.image_width}).",
                        file_path,
                        row_num,
                        "bbox_xmax",
                    )
                )
            if rec.image_height is not None and rec.image_height > 0 and b.ymax > rec.image_height:
                result.add(
                    ValidationIssue(
                        "error",
                        "BBOX_OUT_OF_BOUNDS",
                        f"bbox_ymax ({b.ymax}) exceeds image_height ({rec.image_height}).",
                        file_path,
                        row_num,
                        "bbox_ymax",
                    )
                )

        if rec.occlusion_level and rec.occlusion_level not in _VALID_OCCLUSIONS:
            result.add(
                ValidationIssue(
                    "warning",
                    "UNKNOWN_OCCLUSION_LEVEL",
                    f"Unrecognized occlusion_level '{rec.occlusion_level}'.",
                    file_path,
                    row_num,
                    "occlusion_level",
                )
            )
        if rec.visibility and rec.visibility not in _VALID_VISIBILITIES:
            result.add(
                ValidationIssue(
                    "warning",
                    "UNKNOWN_VISIBILITY",
                    f"Unrecognized visibility '{rec.visibility}'.",
                    file_path,
                    row_num,
                    "visibility",
                )
            )

        _validate_confidence_and_uncertainty(
            rec.confidence_score, rec.uncertainty_flag, file_path, row_num, result
        )
        _validate_provenance_and_review(
            rec.provenance, rec.review_status, rec.is_illustrative, file_path, row_num, result
        )
        _check_prohibited_term(rec.category, "category", profile, file_path, row_num, result)
        _check_prohibited_term(rec.label, "label", profile, file_path, row_num, result)

        if profile.strict:
            if rec.category and rec.category not in profile.object_categories:
                result.add(
                    ValidationIssue(
                        "error",
                        "VOCABULARY_CATEGORY_VIOLATION",
                        f"Category '{rec.category}' is not in profile '{profile.name}' ({sorted(profile.object_categories)}).",
                        file_path,
                        row_num,
                        "category",
                    )
                )
            elif rec.category and rec.subcategory:
                allowed_subs = profile.object_categories.get(rec.category, frozenset())
                if allowed_subs and rec.subcategory not in allowed_subs:
                    result.add(
                        ValidationIssue(
                            "error",
                            "VOCABULARY_SUBCATEGORY_VIOLATION",
                            f"Subcategory '{rec.subcategory}' is not allowed for category '{rec.category}' in '{profile.name}'.",
                            file_path,
                            row_num,
                            "subcategory",
                        )
                    )
            if rec.visible_posture and rec.visible_posture not in profile.postures:
                result.add(
                    ValidationIssue(
                        "error",
                        "VOCABULARY_POSTURE_VIOLATION",
                        f"Posture '{rec.visible_posture}' is not in profile '{profile.name}'.",
                        file_path,
                        row_num,
                        "visible_posture",
                    )
                )

    result.record_counts["objects"] = count
    return result


def validate_relationship_records(
    records: Iterable[tuple[Optional[int], RelationshipRecord]],
    profile: VocabularyProfile = GENERIC_PROFILE,
    known_entities_by_video: Optional[dict[str, set[str]]] = None,
    file_path: Optional[str] = None,
) -> ValidationResult:
    """Validate a sequence of (row_number, RelationshipRecord) items."""
    result = ValidationResult()
    seen_ids: set[tuple[str, str]] = set()
    count = 0

    for row_num, rec in records:
        count += 1
        for req_name, req_val in [
            ("relationship_id", rec.relationship_id),
            ("video_id", rec.video_id),
            ("subject_entity_id", rec.subject_entity_id),
            ("predicate", rec.predicate),
            ("object_entity_id", rec.object_entity_id),
        ]:
            if not _clean_str(req_val):
                result.add(
                    ValidationIssue(
                        "error",
                        "MISSING_REQUIRED_FIELD",
                        f"Required field '{req_name}' is empty.",
                        file_path,
                        row_num,
                        req_name,
                    )
                )

        has_frame_ref = bool(_clean_str(rec.frame_id)) or rec.timestamp_seconds is not None
        has_interval_ref = (
            rec.start_frame_index is not None and rec.end_frame_index is not None
        ) or (
            rec.start_timestamp_seconds is not None and rec.end_timestamp_seconds is not None
        )
        if not has_frame_ref and not has_interval_ref:
            result.add(
                ValidationIssue(
                    "error",
                    "MISSING_TEMPORAL_OR_FRAME_REF",
                    "Relationship must specify either frame_id/timestamp_seconds or a temporal interval.",
                    file_path,
                    row_num,
                    "frame_id",
                )
            )

        if (
            rec.start_frame_index is not None
            and rec.end_frame_index is not None
            and rec.end_frame_index < rec.start_frame_index
        ):
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"end_frame_index ({rec.end_frame_index}) < start_frame_index ({rec.start_frame_index}).",
                    file_path,
                    row_num,
                    "end_frame_index",
                )
            )
        if (
            rec.start_timestamp_seconds is not None
            and rec.end_timestamp_seconds is not None
            and rec.end_timestamp_seconds < rec.start_timestamp_seconds
        ):
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"end_timestamp_seconds ({rec.end_timestamp_seconds}) < start_timestamp_seconds ({rec.start_timestamp_seconds}).",
                    file_path,
                    row_num,
                    "end_timestamp_seconds",
                )
            )

        if rec.video_id and rec.relationship_id:
            key = (rec.video_id, rec.relationship_id)
            if key in seen_ids:
                result.add(
                    ValidationIssue(
                        "error",
                        "DUPLICATE_RELATIONSHIP_ID",
                        f"Duplicate relationship_id '{rec.relationship_id}' in video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "relationship_id",
                    )
                )
            seen_ids.add(key)

        if known_entities_by_video is not None and rec.video_id in known_entities_by_video:
            known = known_entities_by_video[rec.video_id]
            if rec.subject_entity_id and rec.subject_entity_id not in known:
                result.add(
                    ValidationIssue(
                        "error",
                        "UNKNOWN_ENTITY_REFERENCE",
                        f"subject_entity_id '{rec.subject_entity_id}' not found in objects for video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "subject_entity_id",
                    )
                )
            if rec.object_entity_id and rec.object_entity_id not in known:
                result.add(
                    ValidationIssue(
                        "error",
                        "UNKNOWN_ENTITY_REFERENCE",
                        f"object_entity_id '{rec.object_entity_id}' not found in objects for video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "object_entity_id",
                    )
                )

        _validate_confidence_and_uncertainty(
            rec.confidence_score, rec.uncertainty_flag, file_path, row_num, result
        )
        _validate_provenance_and_review(
            rec.provenance, rec.review_status, rec.is_illustrative, file_path, row_num, result
        )
        _check_prohibited_term(rec.predicate, "predicate", profile, file_path, row_num, result)

        if profile.strict and rec.predicate and rec.predicate not in profile.all_predicates:
            result.add(
                ValidationIssue(
                    "error",
                    "VOCABULARY_PREDICATE_VIOLATION",
                    f"Predicate '{rec.predicate}' is not in profile '{profile.name}'.",
                    file_path,
                    row_num,
                    "predicate",
                )
            )

    result.record_counts["relationships"] = count
    return result


def validate_temporal_action_records(
    records: Iterable[tuple[Optional[int], TemporalActionRecord]],
    profile: VocabularyProfile = GENERIC_PROFILE,
    known_entities_by_video: Optional[dict[str, set[str]]] = None,
    file_path: Optional[str] = None,
) -> ValidationResult:
    """Validate a sequence of (row_number, TemporalActionRecord) items."""
    result = ValidationResult()
    seen_ids: set[tuple[str, str]] = set()
    count = 0

    for row_num, rec in records:
        count += 1
        for req_name, req_val in [
            ("action_id", rec.action_id),
            ("video_id", rec.video_id),
            ("subject_entity_id", rec.subject_entity_id),
            ("action_label", rec.action_label),
        ]:
            if not _clean_str(req_val):
                result.add(
                    ValidationIssue(
                        "error",
                        "MISSING_REQUIRED_FIELD",
                        f"Required field '{req_name}' is empty.",
                        file_path,
                        row_num,
                        req_name,
                    )
                )

        if rec.start_frame_index is None or rec.start_frame_index < 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"start_frame_index must be >= 0, got {rec.start_frame_index}.",
                    file_path,
                    row_num,
                    "start_frame_index",
                )
            )
        if (
            rec.start_frame_index is not None
            and rec.end_frame_index is not None
            and rec.end_frame_index < rec.start_frame_index
        ):
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"end_frame_index ({rec.end_frame_index}) < start_frame_index ({rec.start_frame_index}).",
                    file_path,
                    row_num,
                    "end_frame_index",
                )
            )
        if rec.start_timestamp_seconds is None or rec.start_timestamp_seconds < 0:
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"start_timestamp_seconds must be >= 0, got {rec.start_timestamp_seconds}.",
                    file_path,
                    row_num,
                    "start_timestamp_seconds",
                )
            )
        if (
            rec.start_timestamp_seconds is not None
            and rec.end_timestamp_seconds is not None
            and rec.end_timestamp_seconds < rec.start_timestamp_seconds
        ):
            result.add(
                ValidationIssue(
                    "error",
                    "INVALID_TEMPORAL_INTERVAL",
                    f"end_timestamp_seconds ({rec.end_timestamp_seconds}) < start_timestamp_seconds ({rec.start_timestamp_seconds}).",
                    file_path,
                    row_num,
                    "end_timestamp_seconds",
                )
            )

        if rec.video_id and rec.action_id:
            key = (rec.video_id, rec.action_id)
            if key in seen_ids:
                result.add(
                    ValidationIssue(
                        "error",
                        "DUPLICATE_ACTION_ID",
                        f"Duplicate action_id '{rec.action_id}' in video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "action_id",
                    )
                )
            seen_ids.add(key)

        if known_entities_by_video is not None and rec.video_id in known_entities_by_video:
            known = known_entities_by_video[rec.video_id]
            if rec.subject_entity_id and rec.subject_entity_id not in known:
                result.add(
                    ValidationIssue(
                        "error",
                        "UNKNOWN_ENTITY_REFERENCE",
                        f"subject_entity_id '{rec.subject_entity_id}' not found in objects for video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "subject_entity_id",
                    )
                )
            if rec.target_entity_id and rec.target_entity_id not in known:
                result.add(
                    ValidationIssue(
                        "error",
                        "UNKNOWN_ENTITY_REFERENCE",
                        f"target_entity_id '{rec.target_entity_id}' not found in objects for video '{rec.video_id}'.",
                        file_path,
                        row_num,
                        "target_entity_id",
                    )
                )

        _validate_confidence_and_uncertainty(
            rec.confidence_score, rec.uncertainty_flag, file_path, row_num, result
        )
        _validate_provenance_and_review(
            rec.provenance, rec.review_status, rec.is_illustrative, file_path, row_num, result
        )
        _check_prohibited_term(rec.action_label, "action_label", profile, file_path, row_num, result)

    result.record_counts["temporal_actions"] = count
    return result


def load_objects_csv(
    csv_path: Path,
    default_video_id: str = "Assault018_x264.mp4",
) -> tuple[list[tuple[int, ObjectRecord]], ValidationResult]:
    """Load object records from a generic or pilot-template CSV file."""
    parse_result = ValidationResult()
    records: list[tuple[int, ObjectRecord]] = []
    path_str = str(csv_path)

    if not csv_path.exists():
        parse_result.add(ValidationIssue("error", "FILE_NOT_FOUND", "CSV file not found.", path_str))
        return records, parse_result

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file is empty (no header).", path_str)
            )
            return records, parse_result

        row_count = 0
        for row_num, row in enumerate(reader, start=2):
            row_count += 1
            # Detect blank template placeholder rows (e.g. pilot_f02..pilot_f05)
            if not _clean_str(row.get("entity_id")) and not _clean_str(row.get("category")):
                parse_result.placeholder_row_count += 1
                parse_result.add(
                    ValidationIssue(
                        "warning",
                        "INCOMPLETE_TEMPLATE_ROW",
                        f"Placeholder row for frame '{_clean_str(row.get('frame_id'))}' has no object annotation yet.",
                        path_str,
                        row_num,
                    )
                )
                continue

            is_ill = _has_illustrative_marker(row)
            prov, rev = _resolve_provenance_and_review(row, is_ill)

            video_id = _clean_str(row.get("video_id")) or _clean_str(row.get("source_video")) or default_video_id
            category = _clean_str(row.get("category"))
            subcategory = _clean_str(row.get("subcategory")) or None
            label = _clean_str(row.get("label")) or subcategory or category

            ts = _parse_optional_float(row.get("timestamp_seconds"), "timestamp_seconds", path_str, row_num, parse_result)
            frame_idx = _parse_optional_int(row.get("frame_index"), "frame_index", path_str, row_num, parse_result)
            img_w = _parse_optional_int(row.get("image_width"), "image_width", path_str, row_num, parse_result)
            img_h = _parse_optional_int(row.get("image_height"), "image_height", path_str, row_num, parse_result)
            conf = _parse_optional_float(row.get("confidence_score"), "confidence_score", path_str, row_num, parse_result)
            unc = _parse_optional_int(row.get("uncertainty_flag"), "uncertainty_flag", path_str, row_num, parse_result)

            xmin = _parse_optional_float(row.get("bbox_xmin"), "bbox_xmin", path_str, row_num, parse_result)
            ymin = _parse_optional_float(row.get("bbox_ymin"), "bbox_ymin", path_str, row_num, parse_result)
            xmax = _parse_optional_float(row.get("bbox_xmax"), "bbox_xmax", path_str, row_num, parse_result)
            ymax = _parse_optional_float(row.get("bbox_ymax"), "bbox_ymax", path_str, row_num, parse_result)
            bbox = (
                BoundingBox(xmin, ymin, xmax, ymax)
                if None not in (xmin, ymin, xmax, ymax)
                else None
            )

            records.append(
                (
                    row_num,
                    ObjectRecord(
                        video_id=video_id,
                        frame_id=_clean_str(row.get("frame_id")),
                        frame_index=frame_idx,
                        timestamp_seconds=ts if ts is not None else -1.0,
                        entity_id=_clean_str(row.get("entity_id")),
                        category=category,
                        label=label,
                        subcategory=subcategory,
                        bbox=bbox,
                        image_width=img_w,
                        image_height=img_h,
                        confidence_score=conf,
                        detection_model=_clean_str(row.get("detection_model")) or None,
                        detection_model_version=_clean_str(row.get("detection_model_version")) or None,
                        tracking_id=_clean_str(row.get("tracking_id")) or None,
                        visible_posture=_clean_str(row.get("visible_posture")) or None,
                        occlusion_level=_clean_str(row.get("occlusion_level")) or None,
                        visibility=_clean_str(row.get("visibility")) or None,
                        uncertainty_flag=unc,
                        annotator_notes=_clean_str(row.get("annotator_notes")),
                        provenance=prov,
                        review_status=rev,
                        is_illustrative=is_ill,
                    ),
                )
            )

        if row_count == 0:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file has headers but no rows.", path_str)
            )

    return records, parse_result


def load_relationships_csv(
    csv_path: Path,
    default_video_id: str = "Assault018_x264.mp4",
) -> tuple[list[tuple[int, RelationshipRecord]], ValidationResult]:
    """Load relationship records from a generic or pilot-template CSV file."""
    parse_result = ValidationResult()
    records: list[tuple[int, RelationshipRecord]] = []
    path_str = str(csv_path)

    if not csv_path.exists():
        parse_result.add(ValidationIssue("error", "FILE_NOT_FOUND", "CSV file not found.", path_str))
        return records, parse_result

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file is empty (no header).", path_str)
            )
            return records, parse_result

        row_count = 0
        for row_num, row in enumerate(reader, start=2):
            row_count += 1
            if (
                not _clean_str(row.get("subject_entity_id"))
                and not _clean_str(row.get("predicate"))
                and not _clean_str(row.get("object_entity_id"))
            ):
                parse_result.placeholder_row_count += 1
                parse_result.add(
                    ValidationIssue(
                        "warning",
                        "INCOMPLETE_TEMPLATE_ROW",
                        f"Placeholder row for frame '{_clean_str(row.get('frame_id'))}' has no relationship annotation yet.",
                        path_str,
                        row_num,
                    )
                )
                continue

            is_ill = _has_illustrative_marker(row)
            prov, rev = _resolve_provenance_and_review(row, is_ill)
            video_id = _clean_str(row.get("video_id")) or _clean_str(row.get("source_video")) or default_video_id

            records.append(
                (
                    row_num,
                    RelationshipRecord(
                        relationship_id=_clean_str(row.get("relationship_id")),
                        video_id=video_id,
                        frame_id=_clean_str(row.get("frame_id")) or None,
                        timestamp_seconds=_parse_optional_float(
                            row.get("timestamp_seconds"), "timestamp_seconds", path_str, row_num, parse_result
                        ),
                        start_frame_index=_parse_optional_int(
                            row.get("start_frame_index"), "start_frame_index", path_str, row_num, parse_result
                        ),
                        end_frame_index=_parse_optional_int(
                            row.get("end_frame_index"), "end_frame_index", path_str, row_num, parse_result
                        ),
                        start_timestamp_seconds=_parse_optional_float(
                            row.get("start_timestamp_seconds"),
                            "start_timestamp_seconds",
                            path_str,
                            row_num,
                            parse_result,
                        ),
                        end_timestamp_seconds=_parse_optional_float(
                            row.get("end_timestamp_seconds"),
                            "end_timestamp_seconds",
                            path_str,
                            row_num,
                            parse_result,
                        ),
                        subject_entity_id=_clean_str(row.get("subject_entity_id")),
                        predicate=_clean_str(row.get("predicate")),
                        object_entity_id=_clean_str(row.get("object_entity_id")),
                        relationship_category=_clean_str(row.get("relationship_category")) or None,
                        confidence_score=_parse_optional_float(
                            row.get("confidence_score"), "confidence_score", path_str, row_num, parse_result
                        ),
                        uncertainty_flag=_parse_optional_int(
                            row.get("uncertainty_flag"), "uncertainty_flag", path_str, row_num, parse_result
                        ),
                        provenance=prov,
                        review_status=rev,
                        evidence_notes=_clean_str(row.get("evidence_notes") or row.get("annotator_notes")),
                        is_illustrative=is_ill,
                    ),
                )
            )

        if row_count == 0:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file has headers but no rows.", path_str)
            )

    return records, parse_result


def load_temporal_actions_csv(
    csv_path: Path,
    default_video_id: str = "Assault018_x264.mp4",
) -> tuple[list[tuple[int, TemporalActionRecord]], ValidationResult]:
    """Load temporal action records from a generic or pilot-template CSV file."""
    parse_result = ValidationResult()
    records: list[tuple[int, TemporalActionRecord]] = []
    path_str = str(csv_path)

    if not csv_path.exists():
        parse_result.add(ValidationIssue("error", "FILE_NOT_FOUND", "CSV file not found.", path_str))
        return records, parse_result

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file is empty (no header).", path_str)
            )
            return records, parse_result

        row_count = 0
        for row_num, row in enumerate(reader, start=2):
            row_count += 1
            if not _clean_str(row.get("action_id")) and not _clean_str(row.get("action_label")):
                parse_result.placeholder_row_count += 1
                parse_result.add(
                    ValidationIssue(
                        "warning",
                        "INCOMPLETE_TEMPLATE_ROW",
                        "Placeholder temporal action row is empty.",
                        path_str,
                        row_num,
                    )
                )
                continue

            is_ill = _has_illustrative_marker(row)
            prov, rev = _resolve_provenance_and_review(row, is_ill)
            video_id = _clean_str(row.get("video_id")) or _clean_str(row.get("source_video")) or default_video_id

            sf = _parse_optional_int(row.get("start_frame_index"), "start_frame_index", path_str, row_num, parse_result)
            ef = _parse_optional_int(row.get("end_frame_index"), "end_frame_index", path_str, row_num, parse_result)
            st = _parse_optional_float(
                row.get("start_timestamp_seconds"), "start_timestamp_seconds", path_str, row_num, parse_result
            )
            et = _parse_optional_float(
                row.get("end_timestamp_seconds"), "end_timestamp_seconds", path_str, row_num, parse_result
            )

            records.append(
                (
                    row_num,
                    TemporalActionRecord(
                        action_id=_clean_str(row.get("action_id")),
                        video_id=video_id,
                        subject_entity_id=_clean_str(row.get("subject_entity_id")),
                        target_entity_id=_clean_str(row.get("target_entity_id")) or None,
                        start_frame_index=sf if sf is not None else -1,
                        end_frame_index=ef if ef is not None else -1,
                        start_timestamp_seconds=st if st is not None else -1.0,
                        end_timestamp_seconds=et if et is not None else -1.0,
                        action_label=_clean_str(row.get("action_label")),
                        confidence_score=_parse_optional_float(
                            row.get("confidence_score"), "confidence_score", path_str, row_num, parse_result
                        ),
                        uncertainty_flag=_parse_optional_int(
                            row.get("uncertainty_flag"), "uncertainty_flag", path_str, row_num, parse_result
                        ),
                        provenance=prov,
                        review_status=rev,
                        annotator_notes=_clean_str(row.get("annotator_notes")),
                        is_illustrative=is_ill,
                    ),
                )
            )

        if row_count == 0:
            parse_result.add(
                ValidationIssue("warning", "EMPTY_ANNOTATION_FILE", "CSV file has headers but no rows.", path_str)
            )

    return records, parse_result


def validate_dataset_files(
    objects_csv: Optional[Path] = None,
    relationships_csv: Optional[Path] = None,
    temporal_actions_csv: Optional[Path] = None,
    profile: VocabularyProfile = GENERIC_PROFILE,
    default_video_id: str = "Assault018_x264.mp4",
) -> ValidationResult:
    """Validate one or more annotation CSV files together, including cross-table entity integrity."""
    overall = ValidationResult()
    known_entities_by_video: Optional[dict[str, set[str]]] = None

    if objects_csv is not None:
        obj_records, parse_res = load_objects_csv(objects_csv, default_video_id=default_video_id)
        overall.merge(parse_res)
        overall.merge(validate_object_records(obj_records, profile=profile, file_path=str(objects_csv)))
        known_entities_by_video = {}
        for _, rec in obj_records:
            if rec.video_id and rec.entity_id:
                known_entities_by_video.setdefault(rec.video_id, set()).add(rec.entity_id)

    if relationships_csv is not None:
        rel_records, parse_res = load_relationships_csv(
            relationships_csv, default_video_id=default_video_id
        )
        overall.merge(parse_res)
        overall.merge(
            validate_relationship_records(
                rel_records,
                profile=profile,
                known_entities_by_video=known_entities_by_video,
                file_path=str(relationships_csv),
            )
        )

    if temporal_actions_csv is not None:
        act_records, parse_res = load_temporal_actions_csv(
            temporal_actions_csv, default_video_id=default_video_id
        )
        overall.merge(parse_res)
        overall.merge(
            validate_temporal_action_records(
                act_records,
                profile=profile,
                known_entities_by_video=known_entities_by_video,
                file_path=str(temporal_actions_csv),
            )
        )

    return overall
