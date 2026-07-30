from __future__ import annotations

from .readiness_registry_revision3 import (
    BOUNDARY_SPECS,
    PUBLICATION_CASE_SPECS,
    THEORY_SPECS,
)
from .readiness_registry_types import EvidenceSpec


READINESS_SPEC_GROUPS: tuple[tuple[str, tuple[EvidenceSpec, ...]], ...] = (
    ("theory", THEORY_SPECS),
    ("publication_cases", PUBLICATION_CASE_SPECS),
    ("boundaries", BOUNDARY_SPECS),
)

READINESS_SPECS: tuple[EvidenceSpec, ...] = tuple(
    spec
    for _name, specs in READINESS_SPEC_GROUPS
    for spec in specs
)
