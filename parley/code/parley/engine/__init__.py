"""Compatibility shim: the engine now lives in the `parley` package; old `engine.*` imports keep working."""

from parley.agents.negotiator import Negotiator

__all__ = ["Negotiator"]
