"""Turn alignment ops and move pairs into labelled records."""

from __future__ import annotations

import re
from collections import Counter

from .align import AlignOp
from .model import Clause, Finding, Record
from .substance import SEVERITY_RANK, detect, word_diff
from .textnorm import canonical, references

_CLAUSE_KINDS = {"section", "clause", "article", "paragraph"}


class _RefMap:
    """Where each old clause number went, learnt from the 1:1 pairs the alignment found."""

    def __init__(self, old: list[Clause], new: list[Clause], pairs: list[tuple[int, int]]):
        self.ids = {old[o].id.lower(): new[n].id.lower() for o, n in pairs}
        votes: Counter[tuple[str, str]] = Counter()
        for o, n in pairs:
            votes[(self._top(old[o].id), self._top(new[n].id))] += 1
        best: dict[str, tuple[int, str]] = {}
        for (src, dst), count in sorted(votes.items()):
            if src not in best or count > best[src][0]:
                best[src] = (count, dst)
        self.tops = {src: dst for src, (_, dst) in best.items()}

    @staticmethod
    def _top(cid: str) -> str:
        m = re.match(r"\d+", cid)
        return m.group(0) if m else cid

    def translate(self, kind: str, target: str) -> str:
        """The number an old reference should carry now; schedules and annexes keep theirs."""
        if kind not in _CLAUSE_KINDS:
            return target
        if target in self.ids:
            return self.ids[target]
        top = self._top(target)
        if top in self.tops:
            return self.tops[top] + target[len(top) :]
        return target


def _retargeted(old_text: str, new_text: str, refs: _RefMap) -> list[Finding]:
    """References whose target changed beyond renumbering (``Section 4`` -> ``Section 9``)."""
    old_refs, new_refs = references(old_text), references(new_text)
    if len(old_refs) != len(new_refs):
        return []
    out = []
    for (kind, target), (new_kind, new_target) in zip(old_refs, new_refs, strict=True):
        if (kind, refs.translate(kind, target)) != (new_kind, new_target):
            direction = f"{kind} {target}\u2192{new_kind} {new_target}"
            out.append(
                Finding(
                    "reference_retargeted",
                    direction,
                    "medium",
                    f"reference to {kind} {target} now points at {new_kind} {new_target}",
                )
            )
    return out


def _same_text(a: str, b: str, refs: _RefMap) -> bool:
    return canonical(a) == canonical(b) and not _retargeted(a, b, refs)


def _joined(clauses: list[Clause], indices: tuple[int, ...]) -> str:
    return " ".join(clauses[i].text for i in indices)


def _changed(
    label: str, old: tuple[int, ...], new: tuple[int, ...], sim: float, old_c, new_c, refs
) -> Record:
    old_text, new_text = _joined(old_c, old), _joined(new_c, new)
    findings = list(detect(old_text, new_text))
    findings += _retargeted(old_text, new_text, refs)
    findings.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.kind, f.direction))
    return Record(
        label=label,
        old=old,
        new=new,
        similarity=sim,
        findings=tuple(findings),
        word_diff=word_diff(old_text, new_text),
    )


def classify(
    old: list[Clause],
    new: list[Clause],
    ops: list[AlignOp],
    moves: list[tuple[int, int, float]],
) -> list[Record]:
    """One record per op, in alignment order; a delete/insert pair found by the move pass
    becomes a single ``moved`` or ``moved+edited`` record at the position of the new clause.
    """
    moved_new = {n: (o, s) for o, n, s in moves}
    moved_old = {o for o, _, _ in moves}
    pairs = [(op.old[0], op.new[0]) for op in ops if op.kind == "match"]
    pairs += [(o, n) for o, n, _ in moves]
    refs = _RefMap(old, new, pairs)
    records: list[Record] = []
    for op in ops:
        if op.kind == "match":
            (o,), (n,) = op.old, op.new
            if not _same_text(old[o].text, new[n].text, refs):
                records.append(_changed("edited", op.old, op.new, op.score, old, new, refs))
            else:
                label = "unchanged" if old[o].id == new[n].id else "renumbered"
                records.append(Record(label, op.old, op.new, op.score))
        elif op.kind == "split":
            records.append(_changed("split", op.old, op.new, op.score, old, new, refs))
        elif op.kind == "merge":
            records.append(_changed("merged", op.old, op.new, op.score, old, new, refs))
        elif op.kind == "delete":
            if op.old[0] not in moved_old:
                records.append(Record("deleted", op.old, ()))
        else:
            n = op.new[0]
            if n in moved_new:
                o, s = moved_new[n]
                if _same_text(old[o].text, new[n].text, refs):
                    records.append(Record("moved", (o,), (n,), s))
                else:
                    records.append(_changed("moved+edited", (o,), (n,), s, old, new, refs))
            else:
                records.append(Record("added", (), (n,)))
    return records


def check_conservation(old: list[Clause], new: list[Clause], records: list[Record]) -> None:
    """Raise ``AssertionError`` unless every old and new clause is in exactly one record."""
    seen_old = sorted(i for r in records for i in r.old)
    seen_new = sorted(i for r in records for i in r.new)
    if seen_old != list(range(len(old))) or seen_new != list(range(len(new))):
        raise AssertionError("alignment records do not account for every clause exactly once")
