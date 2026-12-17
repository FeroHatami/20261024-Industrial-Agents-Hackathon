"""A synchronous play loop over any Environment: the negotiator decides, the environment answers.

The async case runner (M4) wraps the same steps; this loop serves the benchmark and quick tests.
"""

from ..core.threads import live_threads


def play(env, case_ref, agent, max_steps=200):
    """Play one case to its end; returns (result, case, threads)."""
    case, threads = env.open(case_ref)
    for _ in range(max_steps):
        if env.result is not None:
            break
        if not live_threads(threads):
            result = env.close(next(iter(threads)), {"type": "walk_away"})
            return result, case, env.threads()
        decision = agent.decide(case, threads)
        sid, msg = decision["supplier_id"], decision["message"]
        if msg.get("action"):
            result = env.close(sid, msg["action"])
            return result, case, env.threads()
        env.send(sid, msg)
        threads = env.threads()
    return env.result, case, env.threads()
