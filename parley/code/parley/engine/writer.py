"""Compatibility shim for writer."""

import sys

from parley.agents import writer as _m

sys.modules[__name__] = _m
