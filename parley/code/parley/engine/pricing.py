"""Compatibility shim for pricing."""

import sys

from parley.core import pricing as _m

sys.modules[__name__] = _m
