"""Substantive-change detectors for an old/new clause pair."""

from __future__ import annotations

import difflib
import re

from .model import Finding
from .textnorm import (
    AMOUNT_RE,
    CAP_RE,
    DURATION_RE,
    PERCENT_RE,
    amount_value,
    canonical,
    duration_days,
)

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}

_NOTICE_WORDS = {
    "notify",
    "notified",
    "notice",
    "notification",
    "notifications",
    "inform",
    "informed",
}
_STRONG = {"shall", "must", "will"}
_MODAL_RE = re.compile(
    r"\b(shall|must|will|may|can|might|should)\s+(not\s+)?(?:[a-z]+ly\s+)?([a-z]+)"
)
_REGIONS = {
    "european economic area": "EEA",
    "eea": "EEA",
    "european union": "EU",
    "eu": "EU",
    "united kingdom": "United Kingdom",
    "uk": "United Kingdom",
    "united states": "United States",
    "switzerland": "Switzerland",
    "singapore": "Singapore",
    "canada": "Canada",
    "australia": "Australia",
    "india": "India",
    "japan": "Japan",
    "ireland": "Ireland",
    "germany": "Germany",
    "brazil": "Brazil",
}
_REGION_RE = re.compile(r"\b(" + "|".join(sorted(_REGIONS, key=len, reverse=True)) + r")\b")
_SAFEGUARDS = ("standard contractual clauses", "adequacy decision", "binding corporate rules")
_TRANSFER_RE = re.compile(r"\b(transfer|transfers|transferred|transferring|export|exported)\b")
_CONTEXT_WINDOW = 8


def _fmt(value: float) -> str:
    return f"{value:g}"


def _severity(old: float, new: float) -> str:
    ratio = abs(new - old) / old if old else 1.0
    if ratio >= 0.5:
        return "high"
    return "medium" if ratio >= 0.2 else "low"


def _context(words: list[str], start: int, end: int) -> frozenset[str]:
    lo, hi = max(0, start - _CONTEXT_WINDOW), end + _CONTEXT_WINDOW
    return frozenset(words[lo:start] + words[end:hi])


def _words_with_spans(text: str) -> tuple[list[str], list[int]]:
    words, starts = [], []
    for m in re.finditer(r"\S+", text):
        words.append(re.sub(r"[^a-z0-9$%]", "", m.group(0)))
        starts.append(m.start())
    return words, starts


def _extract(text: str, pattern: re.Pattern[str], value_of, skip: list[tuple[int, int]]):
    """Return ``(value, context, span)`` for each regex hit outside the ``skip`` spans."""
    words, starts = _words_with_spans(text)
    items = []
    for m in pattern.finditer(text):
        if any(m.start() < e and s < m.end() for s, e in skip):
            continue
        first = max(i for i, st in enumerate(starts) if st <= m.start())
        last = max(i for i, st in enumerate(starts) if st < m.end())
        items.append((value_of(m), _context(words, first, last + 1), (m.start(), m.end())))
    return items


def _pair(old_items, new_items):
    """Pair values of the same kind between versions.

    Equal counts pair in order; otherwise greedy by context overlap (Jaccard >= 0.3). Returns
    ``(pairs, removed, added)``.
    """
    if len(old_items) == len(new_items):
        return list(zip(old_items, new_items, strict=True)), [], []
    scored = []
    for i, o in enumerate(old_items):
        for j, n in enumerate(new_items):
            union = o[1] | n[1]
            jac = len(o[1] & n[1]) / len(union) if union else 0.0
            if jac >= 0.3:
                scored.append((-jac, i, j))
    scored.sort()
    used_o, used_n, pairs = set(), set(), []
    for _, i, j in scored:
        if i not in used_o and j not in used_n:
            used_o.add(i)
            used_n.add(j)
            pairs.append((old_items[i], new_items[j]))
    removed = [o for i, o in enumerate(old_items) if i not in used_o]
    added = [n for j, n in enumerate(new_items) if j not in used_n]
    return pairs, removed, added


def _money(value: float) -> str:
    return f"${value:,.0f}"


def _detect_caps(
    old: str, new: str
) -> tuple[list[Finding], list[tuple[int, int]], list[tuple[int, int]]]:
    def val(m):
        return float(m.group(1))

    o = _extract(old, CAP_RE, val, [])
    n = _extract(new, CAP_RE, val, [])
    pairs, removed, added = _pair(o, n)
    out = []
    for (ov, _, _), (nv, _, _) in pairs:
        if ov == nv:
            continue
        kind = "cap_reduced" if nv < ov else "cap_increased"
        out.append(
            Finding(
                kind,
                f"{_fmt(ov)}→{_fmt(nv)} months",
                _severity(ov, nv),
                f"liability cap changed from {_fmt(ov)} to {_fmt(nv)} months of fees",
            )
        )
    for ov, _, _ in removed:
        out.append(
            Finding("cap_removed", f"{_fmt(ov)} months→none", "high", "liability cap removed")
        )
    for nv, _, _ in added:
        out.append(Finding("cap_added", f"none→{_fmt(nv)} months", "medium", "liability cap added"))
    return out, [s for _, _, s in o], [s for _, _, s in n]


_FREQUENCY_BEFORE = re.compile(
    r"\b(?:(?:once|every|each|per)\s+(?:[\w()-]+\s+){0,2}|in\s+any\s+(?:[\w()-]+\s+)?)$"
)
_SENTENCE_BREAK = re.compile(r"[.;](?:\s|$)")


def _duration_kind(text: str, span: tuple[int, int]) -> str:
    """``interval`` for a recurrence ("once in any 12 month period"), ``notice`` when the sentence
    is about notifying or giving notice, otherwise ``period``."""
    start = max((m.end() for m in _SENTENCE_BREAK.finditer(text, 0, span[0])), default=0)
    stop = next((m.start() for m in _SENTENCE_BREAK.finditer(text, span[1])), len(text))
    before, after = text[start : span[0]], text[span[1] : stop]
    if _FREQUENCY_BEFORE.search(before):
        return "interval"
    near_after = set(re.findall(r"[a-z]+", " ".join(after.split()[:5])))
    if set(re.findall(r"[a-z]+", before)) & _NOTICE_WORDS or near_after & _NOTICE_WORDS:
        return "notice"
    return "period"


def _detect_durations(old: str, new: str, old_skip, new_skip) -> list[Finding]:
    o = _extract(old, DURATION_RE, duration_days, old_skip)
    n = _extract(new, DURATION_RE, duration_days, new_skip)
    pairs, removed, added = _pair(o, n)
    out = []
    for (ov, _, ospan), (nv, _, nspan) in pairs:
        if ov == nv:
            continue
        stem = _duration_kind(new, nspan)
        if stem == "period":
            stem = _duration_kind(old, ospan)
        notice = stem == "notice"
        kind = f"{stem}_" + ("shortened" if nv < ov else "lengthened")
        out.append(
            Finding(
                kind,
                f"{_fmt(round(ov, 2))}d→{_fmt(round(nv, 2))}d",
                _severity(ov, nv),
                f"{'notice ' if notice else ''}period changed from {_fmt(round(ov, 2))} to "
                f"{_fmt(round(nv, 2))} days",
            )
        )
    for ov, _, _ in removed:
        out.append(
            Finding("duration_removed", f"{_fmt(round(ov, 2))}d→none", "low", "time limit removed")
        )
    for nv, _, _ in added:
        out.append(
            Finding("duration_added", f"none→{_fmt(round(nv, 2))}d", "low", "time limit added")
        )
    return out


def _detect_numbers(old: str, new: str, pattern, value_of, render, kind_stem) -> list[Finding]:
    o = _extract(old, pattern, value_of, [])
    n = _extract(new, pattern, value_of, [])
    pairs, removed, added = _pair(o, n)
    out = []
    for (ov, _, _), (nv, _, _) in pairs:
        if ov == nv:
            continue
        kind = f"{kind_stem}_{'decreased' if nv < ov else 'increased'}"
        out.append(
            Finding(kind, f"{render(ov)}→{render(nv)}", _severity(ov, nv), f"{kind_stem} changed")
        )
    for ov, _, _ in removed:
        out.append(
            Finding(f"{kind_stem}_removed", f"{render(ov)}→none", "low", f"{kind_stem} removed")
        )
    for nv, _, _ in added:
        out.append(Finding(f"{kind_stem}_added", f"none→{render(nv)}", "low", f"{kind_stem} added"))
    return out


def _modal_map(text: str) -> dict[str, tuple[str, bool]]:
    out: dict[str, tuple[str, bool]] = {}
    for m in _MODAL_RE.finditer(text.replace("cannot", "can not")):
        out.setdefault(m.group(3), (m.group(1), bool(m.group(2))))
    return out


def _detect_modals(old: str, new: str) -> list[Finding]:
    om, nm = _modal_map(old), _modal_map(new)
    out = []
    for verb in sorted(set(om) & set(nm)):
        (omod, oneg), (nmod, nneg) = om[verb], nm[verb]
        if oneg != nneg:
            kind = "negation_removed" if oneg else "negation_added"
            arrow = f"{omod} {'not ' if oneg else ''}{verb}→{nmod} {'not ' if nneg else ''}{verb}"
            out.append(Finding(kind, arrow, "high", f"negation of '{verb}' changed"))
        elif not oneg and (omod in _STRONG) != (nmod in _STRONG):
            weakened = omod in _STRONG
            out.append(
                Finding(
                    "obligation_weakened" if weakened else "obligation_strengthened",
                    f"{omod} {verb}→{nmod} {verb}",
                    "high" if weakened else "medium",
                    f"modal strength of '{verb}' changed",
                )
            )
    return out


def _regions(text: str) -> set[str]:
    return {_REGIONS[m.group(1)] for m in _REGION_RE.finditer(text)}


def _detect_regions(old: str, new: str) -> list[Finding]:
    out = []
    transfer = bool(_TRANSFER_RE.search(new) or _TRANSFER_RE.search(old))
    o, n = _regions(old), _regions(new)
    for region in sorted(n - o):
        out.append(
            Finding(
                "region_added",
                f"+{region}",
                "high" if transfer else "medium",
                f"{region} added to the permitted regions",
            )
        )
    for region in sorted(o - n):
        out.append(Finding("region_removed", f"-{region}", "low", f"{region} removed"))
    for term in _SAFEGUARDS:
        if term in old and term not in new:
            out.append(
                Finding("transfer_safeguard_removed", f"-{term}", "high", f"'{term}' removed")
            )
        elif term in new and term not in old:
            out.append(Finding("transfer_safeguard_added", f"+{term}", "low", f"'{term}' added"))
    return out


def word_diff(old_text: str, new_text: str) -> tuple[tuple[str, str], ...]:
    """Word-level diff as ``(op, text)`` pairs with op in ``equal``, ``delete``, ``insert``."""
    a, b = old_text.split(), new_text.split()
    out: list[tuple[str, str]] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            out.append(("equal", " ".join(a[i1:i2])))
            continue
        if i2 > i1:
            out.append(("delete", " ".join(a[i1:i2])))
        if j2 > j1:
            out.append(("insert", " ".join(b[j1:j2])))
    return tuple(out)


def detect(old_text: str, new_text: str) -> tuple[Finding, ...]:
    """All substantive findings for the change from ``old_text`` to ``new_text``.

    Sorted by severity (high first), then kind and direction, so the order is stable.
    """
    old, new = canonical(old_text), canonical(new_text)
    findings, old_cap_spans, new_cap_spans = _detect_caps(old, new)
    findings += _detect_durations(old, new, old_cap_spans, new_cap_spans)
    findings += _detect_numbers(old, new, AMOUNT_RE, amount_value, _money, "amount")
    findings += _detect_numbers(
        old, new, PERCENT_RE, lambda m: float(m.group(1)), lambda v: f"{_fmt(v)}%", "percentage"
    )
    findings += _detect_modals(old, new)
    findings += _detect_regions(old, new)
    findings.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.kind, f.direction))
    return tuple(findings)
