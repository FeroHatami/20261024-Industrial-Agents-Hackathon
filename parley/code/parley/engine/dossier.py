"""Compatibility shim for dossier."""

import sys

from parley.knowledge import dossier as _m

sys.modules[__name__] = _m
