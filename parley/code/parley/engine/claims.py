"""Compatibility shim for claims."""

import sys

from parley.core import claims as _m

sys.modules[__name__] = _m
