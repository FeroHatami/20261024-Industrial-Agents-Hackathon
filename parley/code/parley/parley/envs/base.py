"""The Environment protocol (ADR-0003): the one seam between the buyer agent and a world of suppliers.

Implementations: `SimEnv` (persona suppliers), `MailEnv` (e-mail), `ArenaEnv` (the hosted arena, regression only).
The runner talks only to this protocol; thread messages are dicts in the arena's message shape (brief/api.md).
"""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Environment(Protocol):
    def open(self, case_ref: str) -> tuple[dict, dict[str, list[dict]]]:
        """Start (or resume) a negotiation: the case file and every thread so far."""

    def send(self, thread_id: str, message: dict) -> dict:
        """Send our message in one thread; returns the supplier's reply."""

    def attachment(self, attachment_id: str) -> bytes:
        """The bytes of an attachment."""

    def close(self, thread_id: str, action: dict) -> dict:
        """End the case with {'type': 'accept', 'term_sheet_id': ...} or {'type': 'walk_away'}; returns the result."""

    def threads(self) -> dict[str, list[dict]]:
        """Every message so far, per supplier thread."""


Result = dict[str, Any]
