"""Generic, extensible annotation schemas for Crime Scene Graph datasets.

These schemas separate structural dataset representation from any specific
vocabulary profile (such as the 5-frame pilot vocabulary). Arbitrary object
categories, labels, predicates, and temporal action labels are supported.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

ILLUSTRATIVE_MARKER = "ILLUSTRATIVE_EXAMPLE_NOT_GROUND_TRUTH"


class Provenance(str, Enum):
    """Origin of an annotation record."""

    MODEL_PREDICTION = "model_prediction"
    HUMAN_ANNOTATION = "human_annotation"
    HUMAN_REVIEWED = "human_reviewed"
    ADJUDICATED_GROUND_TRUTH = "adjudicated_ground_truth"
    ILLUSTRATIVE_EXAMPLE = "illustrative_example"


class ReviewStatus(str, Enum):
    """Human review lifecycle state of an annotation record."""

    UNREVIEWED = "unreviewed"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"
    ILLUSTRATIVE_ONLY = "illustrative_only"


class OcclusionLevel(str, Enum):
    """Standardized occlusion level descriptors."""

    NONE = "none"
    PARTIAL = "partial"
    HEAVY = "heavy"
    UNKNOWN = "unknown"


class Visibility(str, Enum):
    """Standardized entity visibility descriptors."""

    VISIBLE = "visible"
    PARTIALLY_OCCLUDED = "partially_occluded"
    OCCLUDED = "occluded"
    TRUNCATED = "truncated"
    UNKNOWN = "unknown"


@dataclass
class BoundingBox:
    """Axis-aligned 2D bounding box in pixel coordinates."""

    xmin: float
    ymin: float
    xmax: float
    ymax: float

    def width(self) -> float:
        return self.xmax - self.xmin

    def height(self) -> float:
        return self.ymax - self.ymin


@dataclass
class ObjectRecord:
    """Generic object instance record in a video frame."""

    video_id: str
    frame_id: str
    timestamp_seconds: float
    entity_id: str
    category: str
    label: str
    frame_index: Optional[int] = None
    subcategory: Optional[str] = None
    bbox: Optional[BoundingBox] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    confidence_score: Optional[float] = None
    detection_model: Optional[str] = None
    detection_model_version: Optional[str] = None
    tracking_id: Optional[str] = None
    visible_posture: Optional[str] = None
    attributes: dict[str, Any] = field(default_factory=dict)
    occlusion_level: Optional[str] = None
    visibility: Optional[str] = None
    uncertainty_flag: Optional[int] = None
    annotator_notes: str = ""
    provenance: str = Provenance.HUMAN_ANNOTATION.value
    review_status: str = ReviewStatus.UNREVIEWED.value
    is_illustrative: bool = False
    extra_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RelationshipRecord:
    """Generic directed Subject-Predicate-Object relationship record."""

    relationship_id: str
    video_id: str
    subject_entity_id: str
    predicate: str
    object_entity_id: str
    frame_id: Optional[str] = None
    timestamp_seconds: Optional[float] = None
    start_frame_index: Optional[int] = None
    end_frame_index: Optional[int] = None
    start_timestamp_seconds: Optional[float] = None
    end_timestamp_seconds: Optional[float] = None
    relationship_category: Optional[str] = None
    confidence_score: Optional[float] = None
    uncertainty_flag: Optional[int] = None
    provenance: str = Provenance.HUMAN_ANNOTATION.value
    review_status: str = ReviewStatus.UNREVIEWED.value
    evidence_notes: str = ""
    is_illustrative: bool = False
    extra_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TemporalActionRecord:
    """Generic temporal action/event interval grounded in video frames."""

    action_id: str
    video_id: str
    subject_entity_id: str
    start_frame_index: int
    end_frame_index: int
    start_timestamp_seconds: float
    end_timestamp_seconds: float
    action_label: str
    target_entity_id: Optional[str] = None
    confidence_score: Optional[float] = None
    uncertainty_flag: Optional[int] = None
    provenance: str = Provenance.HUMAN_ANNOTATION.value
    review_status: str = ReviewStatus.UNREVIEWED.value
    annotator_notes: str = ""
    is_illustrative: bool = False
    extra_metadata: dict[str, Any] = field(default_factory=dict)
