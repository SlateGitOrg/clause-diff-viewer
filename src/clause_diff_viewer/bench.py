"""Operation-level precision and recall against planted edits, with a line-diff baseline."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .diffing import diff
from .segment import segment
from .synth import TruthRecord, generate

OPERATIONS = ("edited", "moved", "moved+edited", "split", "merged", "added", "deleted")
_SPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class Score:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    def __add__(self, other: Score) -> Score:
        return Score(self.tp + other.tp, self.fp + other.fp, self.fn + other.fn)

    @property
    def precision(self) -> float | None:
        """``None`` when nothing was predicted: precision is undefined, not perfect."""
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 1.0


def _score(predicted: set, truth: set) -> dict[str, Score]:
    """Score ``(label, old, new)`` keys per operation type."""
    out = {}
    for op in OPERATIONS:
        p = {k for k in predicted if k[0] == op}
        t = {k for k in truth if k[0] == op}
        out[op] = Score(len(p & t), len(p - t), len(t - p))
    return out


def tool_keys(old_text: str, new_text: str) -> set[tuple[str, tuple[str, ...], tuple[str, ...]]]:
    result = diff(old_text, new_text)
    return {
        (r.label, result.old_ids(r), result.new_ids(r))
        for r in result.records
        if r.label in OPERATIONS
    }


def baseline_keys(
    old_text: str, new_text: str
) -> set[tuple[str, tuple[str, ...], tuple[str, ...]]]:
    """What a line diff can say: a clause line that is only in one file is deleted or added, and a
    replaced line is also a delete plus an add. It never reports edited, moved, split or merged,
    and renumbering is invisible to it, so a moved clause shows up as a delete plus an add."""
    old, new = segment(old_text), segment(new_text)

    def lines(clauses):
        return [f"{c.id} {c.text}" for c in clauses]

    a, b = lines(old), lines(new)
    keys = set()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for i in range(i1, i2):
            keys.add(("deleted", (old[i].id,), ()))
        for j in range(j1, j2):
            keys.add(("added", (), (new[j].id,)))
    return keys


def _truth_keys(records: tuple[TruthRecord, ...]) -> set:
    return {r.key() for r in records if r.label in OPERATIONS}


def run(seeds: range) -> dict[str, dict[str, Score]]:
    """Totals per method and operation over ``seeds``."""
    totals = {
        "clause-diff-viewer": dict.fromkeys(OPERATIONS, Score()),
        "difflib": dict.fromkeys(OPERATIONS, Score()),
    }
    for seed in seeds:
        pair = generate(seed)
        truth = _truth_keys(pair.script.records)
        for name, keys in (
            ("clause-diff-viewer", tool_keys(pair.old_text, pair.new_text)),
            ("difflib", baseline_keys(pair.old_text, pair.new_text)),
        ):
            for op, s in _score(keys, truth).items():
                totals[name][op] = totals[name][op] + s
    return totals


def _ratio(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def render_table(totals: dict[str, dict[str, Score]]) -> str:
    lines = [
        "| Operation | Tool precision | Tool recall | difflib precision | difflib recall |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for op in OPERATIONS:
        t, d = totals["clause-diff-viewer"][op], totals["difflib"][op]
        lines.append(
            f"| {op} | {_ratio(t.precision)} | {t.recall:.3f} | {_ratio(d.precision)} "
            f"| {d.recall:.3f} |"
        )
    return "\n".join(lines) + "\n"
