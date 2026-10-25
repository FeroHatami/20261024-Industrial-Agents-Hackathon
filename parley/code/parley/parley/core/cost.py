"""The buyer's cost function C: a thin wrapper over the kit's exact implementation (`arena_kit.cost`), so the
rest of the code depends on one place. Code owns every binding number (ADR-0002)."""

from arena_kit.cost import (  # noqa: F401
    OPS,
    RELATIONSHIP_GOALS,
    closing_terms,
    complete_offer,
    must_haves_ok,
    supplier_value,
    total_cost,
)
