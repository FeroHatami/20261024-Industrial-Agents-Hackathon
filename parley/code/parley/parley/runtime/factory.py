"""Wiring shared by the CLI, the seed and the API: world, store, environment factory and runner."""

from ..envs.sim import SimEnv
from ..knowledge.cases import all_cases
from ..knowledge.world import World
from .runner import CaseRunner
from .store import Store


def make_env_factory(world):
    def factory(kind, config):
        if kind == "sim":
            return SimEnv(world, seed=config.get("seed", 0), personas=config.get("personas") or None)
        raise ValueError(f"unknown environment {kind!r}")

    return factory


def make_runner(store=None, world=None, bus=None, **kw):
    world = world or World()
    store = store or Store()
    return CaseRunner(store, make_env_factory(world), world.facts, bus=bus, world=world, **kw)


def register_cases(runner, world=None, level=None):
    """Put every built case in the DB as `ready` (existing rows keep their status)."""
    world = world or runner.world
    for case in all_cases(world):
        runner.create(case, level=level)
    return runner.store.list_cases()
