"""Template e-mails of the simulated suppliers (German-flavoured business English) and the quote document.

Code writes every number; an optional LLM voice (M6) may rephrase the prose but the guard re-checks the numbers.
"""

from arena_kit.docs import LABELS

NAMES = {field: label for label, field in LABELS.items()}
GREETING = "Guten Tag,"
CLOSING = "Viele Grüße"


def fmt(field, value):
    if value is None:
        return "none"
    if field == "index_clause" and isinstance(value, dict):
        return (
            f"{value['series']}, {round(value['material_share'] * 100)}% material, "
            f"deadband {value['deadband_pct']} %, base {value['base_month']}"
        )
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def terms_line(terms):
    """One readable line of a term sheet: 'Preis EUR 139.80 per unit, 14 days net, ...'."""
    parts = []
    for k, v in terms.items():
        if k == "unit_price":
            parts.append(f"price EUR {v:.2f} per unit")
        elif k == "payment_days":
            parts.append(f"payment {v} days net")
        elif k == "effective_date":
            parts.append(f"valid from {v}")
        elif k == "lead_time_days":
            parts.append(f"lead time {v} days")
        elif k == "contract_months":
            parts.append(f"contract {v} months")
        elif k == "incoterm":
            parts.append(f"Incoterm {v}")
        elif k == "ppm_commitment":
            parts.append(f"quality commitment {v} ppm")
        elif k == "chargeback_eur_per_complaint":
            parts.append(f"chargeback EUR {v} per complaint")
        elif k == "index_clause":
            parts.append("index clause " + ("none" if not v else fmt(k, v)))
        else:
            parts.append(f"{NAMES.get(k, k)} {fmt(k, v)}")
    return ", ".join(parts)


def quote_text(title, offered, standard, fixed):
    """The quote attachment, in the labelled layout the kit's `docs.quote_terms` reads."""

    def block(terms):
        return [f"{NAMES.get(k, k)} {fmt(k, v)}" for k, v in terms.items() if v is not None]

    lines = [f"Quote - {title}", "", "Offered terms", *block(offered)]
    lines += ["", "Our standard terms (apply to everything not stated above)", *block(standard)]
    lines += ["", "Terms fixed by your enquiry", *block(fixed)]
    return "\n".join(lines) + "\n"


def order_text(title, terms):
    return (
        "\n".join(
            [
                f"Order confirmation - {title}",
                "",
                "Agreed terms",
                *(f"{NAMES.get(k, k)} {fmt(k, v)}" for k, v in terms.items() if v is not None),
            ]
        )
        + "\n"
    )


CLAIM_LINES = {
    "verified": "We checked the data you cited; it holds and we took it into account.",
    "contradicted": "The figure you cite does not match our records; we cannot accept that argument.",
    "irrelevant": "The data you cite is correct, but it does not concern our part.",
    "duplicate": "You have already made that point; it is already reflected.",
}


def signature(name, role="Sales"):
    return f"{CLOSING}\n{role}\n{name}"


def opening(name, offered, persona):
    return "\n".join(
        [
            GREETING,
            "",
            "Thank you for your enquiry. Our offer: " + terms_line(offered) + ".",
            "Our quote is attached.",
            persona.voice,
            "",
            signature(name),
        ]
    ).replace("\n\n\n", "\n\n")


def reply(name, status, terms, persona, claim_results, kinds, refused_index=False, note=""):
    lines = [GREETING, ""]
    if status == "agreed":
        lines.append("We can agree to your terms: " + terms_line(terms) + ".")
    elif status == "final_offer":
        lines.append("This is our final offer: " + terms_line(terms) + ". We cannot go further.")
    elif status == "walked_away":
        lines.append("We regret that we have to end the talks here.")
    elif terms:
        lines.append("Our counter-offer: " + terms_line(terms) + ".")
    else:
        lines.append("We keep our offer as it stands.")
    for r, kind in zip(claim_results, kinds, strict=False):
        if kind == "index" and refused_index and r["result"] == "verified":
            lines.append("We checked the index data; our costs do not follow it, so that does not change our position.")
        else:
            lines.append(CLAIM_LINES[r["result"]])
    if note:
        lines.append(note)
    elif status in ("open", "final_offer") and persona.voice:
        lines.append(persona.voice)
    lines += ["", signature(name)]
    return "\n".join(lines)
