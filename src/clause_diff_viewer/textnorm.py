"""Text normalisation: canonical form for equality, typed tokens for similarity."""

from __future__ import annotations

import re

# Convention: a month is 30 days and a year 365, so "12 months" is 360 days while "1 year" is 365.
_UNIT_DAYS = {"hour": 1 / 24, "day": 1.0, "week": 7.0, "month": 30.0, "year": 365.0}
_SCALE = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9}

# "twelve (12)" -> "12": the digits in parentheses are the authoritative value.
_NUMBER_WORD = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
    r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
    r"ninety|hundred|thousand|million|second|third)"
)
_SPELLED = re.compile(rf"\b{_NUMBER_WORD}(?:[- ]{_NUMBER_WORD})*\s*\((\d+(?:\.\d+)?)\)")
_XREF = re.compile(
    r"\b(section|clause|article|paragraph|schedule|annex)\s+\d+(?:\.\d+)*(?:\([a-z0-9]+\))*"
)
_XREF_TARGET = re.compile(
    r"\b(section|clause|article|paragraph|schedule|annex)\s+(\d+(?:\.\d+)*(?:\([a-z0-9]+\))*)"
)
_SPACE = re.compile(r"\s+")

AMOUNT_RE = re.compile(r"[$€£]\s?(\d[\d,]*(?:\.\d+)?)(?:\s?(thousand|million|billion|k|m|bn)\b)?")
PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s?(?:%|percent\b)")
CAP_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s+months?\s+of\s+(?:the\s+|all\s+|any\s+)?"
    r"(?:(?:annual|total|aggregate|recurring)\s+)?fees"
)
DURATION_RE = re.compile(
    r"(\d+(?:\.\d+)?)[\s-]*(?:business\s+|calendar\s+)?(hour|day|week|month|year)s?\b"
)
_NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])")


def canonical(text: str) -> str:
    """Lower-case, whitespace-collapsed text with cross-references neutralised.

    Spelled-out numbers are reduced to their parenthesised digits, and ``Section 5.2`` becomes
    ``section #`` so renumbering a document does not make every cross-reference look edited.
    """
    out = text.lower().replace("’", "'").replace("“", '"').replace("”", '"')
    out = _XREF.sub(lambda m: f"{m.group(1)} #", out)
    out = _SPELLED.sub(lambda m: m.group(1), out)
    return _SPACE.sub(" ", out).strip()


def references(text: str) -> list[tuple[str, str]]:
    """Cross-references in ``text`` as ``(kind, target)`` pairs, in reading order.

    ``canonical`` hides the targets so that renumbering does not look like an edit; this keeps them
    so the classifier can check that each reference still points at the same (renumbered) clause.
    """
    out = text.lower().replace("’", "'")
    return [(m.group(1), m.group(2)) for m in _XREF_TARGET.finditer(out)]


def amount_value(match: re.Match[str]) -> float:
    value = float(match.group(1).replace(",", ""))
    unit = match.group(2)
    return value * _SCALE[unit] if unit else value


def duration_days(match: re.Match[str]) -> float:
    return float(match.group(1)) * _UNIT_DAYS[match.group(2)]


def _fmt(value: float) -> str:
    """Plain decimal text (no exponent, no dot) so the value survives tokenisation."""
    return f"{value:.3f}".rstrip("0").rstrip(".").replace(".", "p")


def typed_tokens(text: str) -> list[str]:
    """Tokens for TF-IDF: words plus typed numbers (``dur_30``, ``amt_1000000``, ``pct_10``).

    Durations are normalised to days, so ``30 days`` and ``one month`` share a token; the unit word
    is absorbed into the typed token. Plain integers become ``num_<n>``.
    """
    s = canonical(text)
    s = AMOUNT_RE.sub(lambda m: f" amt_{_fmt(amount_value(m))} ", s)
    s = PERCENT_RE.sub(lambda m: f" pct_{_fmt(float(m.group(1)))} ", s)
    s = DURATION_RE.sub(lambda m: f" dur_{_fmt(round(duration_days(m), 3))} ", s)
    s = _NUMBER.sub(lambda m: f" num_{_fmt(float(m.group(0)))} ", s)
    return re.sub(r"[^a-z0-9_#]+", " ", s).split()
