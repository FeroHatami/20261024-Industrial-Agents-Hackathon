"""The outgoing-message guard: unknown IDs, leaked urgency or budget, and over-long text are refused before
anything is sent. Pure text rules; no I/O."""

import re

MAX_WORDS = 150
ID_PATTERN = re.compile(r"\b(idx|sc|qn|cost|doc|ctr|quote|offer|news|po|fc):[A-Za-z0-9@.#_\-]+")
# Anything that tells the supplier how much we need it, how little time or budget we have, or that we have
# no other option. The guard refuses any e-mail containing these (api.md: leaking urgency or a budget hurts).
LEAK_PATTERN = re.compile(
    r"\b(budget|urgen\w*|deadline|time is (?:short|running)|running out|no (?:other )?alternative|"
    r"only (?:supplier|option)|must (?:close|sign)|cannot afford|have to (?:close|sign)|threat\w*)\b",
    re.I,
)


class GuardError(ValueError):
    """An outgoing e-mail broke a rule; it is not sent."""


def words(text):
    return len(text.split())


def guard(body, known_ids, subject=None):
    """Raise GuardError if the e-mail cites an ID we do not know, leaks urgency or budget, or is too long."""
    for m in ID_PATTERN.finditer(body):
        ref = m.group(0).rstrip(".")
        if ref not in known_ids:
            raise GuardError(f"unknown id cited: {ref}")
    if leak := LEAK_PATTERN.search(body):
        raise GuardError(f"leaks: {leak.group(0)!r}")
    if words(body) > MAX_WORDS:
        raise GuardError(f"{words(body)} words, more than {MAX_WORDS}")
    if subject is not None and len(subject) > 300:
        raise GuardError("subject over 300 characters")


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def numbers_in(text):
    """Every number in a text as a float (thousands separators ignored): `1,234.50` -> 1234.5."""
    out = set()
    for tok in NUMBER.findall(text or ""):
        tok = tok.replace(",", "") if re.search(r",\d{3}(\D|$)", tok) else tok.replace(",", ".")
        try:
            out.add(round(float(tok), 4))
        except ValueError:
            pass
    return out


def invented_numbers(candidate, reference):
    """Numbers in `candidate` that are not in `reference` (the text code wrote): any is an LLM-originated number."""
    return sorted(numbers_in(candidate) - numbers_in(reference))
