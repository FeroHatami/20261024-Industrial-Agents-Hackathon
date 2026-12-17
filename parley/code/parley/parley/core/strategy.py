"""Every strategy parameter in one place."""

from dataclasses import dataclass


@dataclass(frozen=True)
class StrategyConfig:
    """How hard and how fast the buyer moves. Code owns these numbers (ADR-0002)."""

    # Concession path: how far from the supplier's own offer toward its estimated floor we ask it to move,
    # round by round. The first move is a real anchor (half-way), not a value-neutral swap of payment days.
    steps: tuple[float, ...] = (0.5, 0.75, 0.9, 1.0)
    anchor_step: float = 0.5
    # Accept on the second `agreed` (push once more after the first one).
    play_one_more_round_after_agreed: bool = True
    agreed_rounds_to_accept: int = 2
    max_rounds: int = 10  # the case's round_limit wins when present
    max_packages: int = 3  # term sheets per e-mail
    min_margin: float = 0.02  # supplier floor estimate: full cost plus 2 %
    default_rate: float = 0.08  # company cost of money
    cash_squeeze_rate: float = 0.12
    decide_budget_s: float = 40.0


DEFAULT = StrategyConfig()
