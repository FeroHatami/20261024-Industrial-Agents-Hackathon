"""Compatibility shim for events."""

import sys

from parley.runtime import events as _m

sys.modules[__name__] = _m
