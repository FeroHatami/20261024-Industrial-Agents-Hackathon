"""The LLM provider interface. `complete(system, messages, schema, max_tokens, timeout, purpose)` returns a dict
(when a pydantic `schema` is given), a string, or None on any failure: callers then use their deterministic
fallback, so the product works without a key (`LLM_ENABLED=0`, the default) and when the API is down.

The model never sets a number or a decision (ADR-0002): agents give it text to read or prose to write around
numbers that code has fixed, and code re-checks what comes back.
"""

import json
import os
import re

from ..config import env_flag, load_env

DEFAULT_MODEL = "claude-haiku-5-5"  # cheapest fast Claude model; override with LLM_MODEL
# USD per million tokens (input, output), only used for the spend estimate; override with LLM_PRICE_IN / LLM_PRICE_OUT.
PRICES = {"haiku": (1.0, 5.0), "sonnet": (3.0, 15.0), "opus": (5.0, 25.0)}


def estimate_cost(model, tokens_in, tokens_out):
    pin, pout = next((p for k, p in PRICES.items() if k in model), (3.0, 15.0))
    pin = float(os.environ.get("LLM_PRICE_IN", pin))
    pout = float(os.environ.get("LLM_PRICE_OUT", pout))
    return (tokens_in * pin + tokens_out * pout) / 1_000_000


def extract_json(text):
    """The first JSON object in a model reply (it may be wrapped in prose or a code fence)."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("no JSON object in the reply")
    return json.loads(m.group(0))


def _validate(schema, data):
    return schema.model_validate(data).model_dump(mode="json")


class FakeProvider:
    """Deterministic stand-in for tests and offline demos. `script`: a callable, or {purpose: callable}, taking
    (system, messages) and returning a str, a dict or None; with no script every call returns None (fallbacks)."""

    name = "fake"
    enabled = True

    def __init__(self, script=None):
        self.script, self.calls = script, []

    def complete(self, system, messages, schema=None, max_tokens=600, timeout=30, purpose=""):
        self.calls.append({"system": system, "messages": messages, "purpose": purpose, "max_tokens": max_tokens})
        fn = self.script.get(purpose) if isinstance(self.script, dict) else self.script
        out = fn(system, messages) if fn else None
        if out is not None and schema is not None:
            try:
                out = _validate(schema, extract_json(out) if isinstance(out, str) else out)
            except Exception:
                return None
        return out


class AnthropicProvider:
    """The official `anthropic` SDK: 30 s timeout, one retry, schema-validated, every call logged to `llm_usage`."""

    name = "anthropic"

    def __init__(self, api_key=None, model=None, store=None, budget_usd=None, client=None):
        load_env()
        self.model = model or os.environ.get("LLM_MODEL", DEFAULT_MODEL)
        self.store = store
        self.budget = float(budget_usd if budget_usd is not None else os.environ.get("LLM_BUDGET_USD", 5))
        self.spent = 0.0  # this process, when there is no store
        self._client = client
        self._key = api_key or os.environ.get("ANTHROPIC_API_KEY")

    @property
    def client(self):
        if self._client is None:
            import anthropic

            self._client = anthropic.Anthropic(api_key=self._key, max_retries=0)
        return self._client

    def spent_usd(self):
        return self.store.usage_total()["cost_usd"] if self.store else self.spent

    @property
    def enabled(self):
        return bool(self._key or self._client) and self.spent_usd() < self.budget

    def complete(self, system, messages, schema=None, max_tokens=600, timeout=30, purpose="", model=None):
        if not self.enabled:
            return None
        model = model or self.model
        for _ in range(2):  # one retry
            try:
                resp = self.client.messages.create(
                    model=model,
                    max_tokens=min(max_tokens, 800),
                    system=system,
                    messages=messages,
                    timeout=timeout,
                )
                self._log(model, resp, purpose)
                text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
                return _validate(schema, extract_json(text)) if schema is not None else text
            except Exception:
                continue
        return None

    def _log(self, model, resp, purpose):
        tin, tout = resp.usage.input_tokens, resp.usage.output_tokens
        cost = estimate_cost(model, tin, tout)
        self.spent += cost
        if self.store:
            self.store.add_usage(model, tin, tout, cost, purpose)


def get_provider(store=None):
    """The real provider only when `LLM_ENABLED=1` and a key is set; otherwise the fake (fallback) provider."""
    load_env()
    if env_flag("LLM_ENABLED") and os.environ.get("ANTHROPIC_API_KEY"):
        return AnthropicProvider(store=store)
    return FakeProvider()


def llm_status(store=None):
    load_env()
    on = env_flag("LLM_ENABLED") and bool(os.environ.get("ANTHROPIC_API_KEY"))
    return {
        "enabled": on,
        "model": os.environ.get("LLM_MODEL", DEFAULT_MODEL),
        "budget_usd": float(os.environ.get("LLM_BUDGET_USD", 5)),
        "used_usd": round(store.usage_total()["cost_usd"], 4) if store else 0.0,
        "calls": store.usage_total()["calls"] if store else 0,
    }
