"""Compatibility shim for runner."""

import sys

from parley.envs import arena as _m

sys.modules[__name__] = _m
