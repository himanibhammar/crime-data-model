"""Configurable, independently versioned vocabulary profiles.

Separates open-world generic dataset validation from strict controlled-vocabulary
profiles such as the 5-frame pilot vocabulary defined in
`annotation_pilot/ANNOTATION_GUIDE.md`.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VocabularyProfile:
    """Defines vocabulary constraints (or openness) for a dataset profile."""

    name: str
    version: str
    strict: bool
    object_categories: dict[str, frozenset[str]] = field(default_factory=dict)
    postures: frozenset[str] = field(default_factory=frozenset)
    spatial_predicates: frozenset[str] = field(default_factory=frozenset)
    interaction_predicates: frozenset[str] = field(default_factory=frozenset)
    prohibited_labels: frozenset[str] = field(default_factory=frozenset)

    @property
    def all_predicates(self) -> frozenset[str]:
        return self.spatial_predicates | self.interaction_predicates


PROHIBITED_INTENT_LABELS: frozenset[str] = frozenset(
    {
        "attacker",
        "victim",
        "assailant",
        "criminal",
        "suspect",
        "thief",
        "angry",
        "aggressive",
        "defensive",
        "punching",
        "kicking",
        "strangling",
        "shooting",
        "robbing",
        "weapon",
    }
)

GENERIC_PROFILE = VocabularyProfile(
    name="generic",
    version="1.0.0",
    strict=False,
    prohibited_labels=PROHIBITED_INTENT_LABELS,
)

# Preserves the controlled vocabulary from annotation_pilot/ANNOTATION_GUIDE.md.
PILOT_PROFILE = VocabularyProfile(
    name="pilot_v1",
    version="1.0.0",
    strict=True,
    object_categories={
        "person": frozenset({"adult"}),
        "vehicle": frozenset({"van", "car"}),
        "surface": frozenset({"sidewalk", "road"}),
        "structure": frozenset({"doorway", "building_wall"}),
    },
    postures=frozenset(
        {
            "standing_upright",
            "bending_over",
            "mid_fall",
            "lying_prone",
            "stationary",
            "static",
        }
    ),
    spatial_predicates=frozenset(
        {
            "standing_on",
            "lying_on",
            "near",
            "facing",
            "in_front_of",
            "behind",
            "parked_beside",
        }
    ),
    interaction_predicates=frozenset(
        {
            "in_contact_with",
            "bent_over",
            "walking_away_from",
        }
    ),
    prohibited_labels=PROHIBITED_INTENT_LABELS,
)

_BUILTIN_PROFILES: dict[str, VocabularyProfile] = {
    GENERIC_PROFILE.name: GENERIC_PROFILE,
    PILOT_PROFILE.name: PILOT_PROFILE,
}


def get_profile(name: str) -> VocabularyProfile:
    """Return a registered vocabulary profile by name."""
    if name not in _BUILTIN_PROFILES:
        available = ", ".join(sorted(_BUILTIN_PROFILES))
        raise KeyError(f"Unknown vocabulary profile '{name}'. Available: {available}")
    return _BUILTIN_PROFILES[name]
