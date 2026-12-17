"""Compatibility shim for negotiator."""

import sys

from parley.agents import negotiator as _m

sys.modules[__name__] = _m
