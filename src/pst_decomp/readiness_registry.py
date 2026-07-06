from __future__ import annotations

from .readiness_registry_core import CORE_SPECS
from .readiness_registry_publication import PUBLICATION_SPECS
from .readiness_registry_relaxation import RELAXATION_SPECS
from .readiness_registry_types import EvidenceSpec


READINESS_SPEC_GROUPS: tuple[tuple[str, tuple[EvidenceSpec, ...]], ...] = (
    ("core", CORE_SPECS),
    ("relaxation", RELAXATION_SPECS),
    ("publication", PUBLICATION_SPECS),
)

READINESS_SPECS: tuple[EvidenceSpec, ...] = tuple(
    spec
    for _name, specs in READINESS_SPEC_GROUPS
    for spec in specs
)
