"""End-to-end comparison of two agreements."""

from __future__ import annotations

from dataclasses import dataclass

from . import similarity
from .align import DEFAULT_TAU, align
from .classify import check_conservation, classify
from .model import Clause, Record
from .moves import match_moves
from .segment import segment


@dataclass(frozen=True)
class DiffResult:
    old: list[Clause]
    new: list[Clause]
    records: list[Record]

    def of(self, label: str) -> list[Record]:
        return [r for r in self.records if r.label == label]

    def old_ids(self, record: Record) -> tuple[str, ...]:
        return tuple(self.old[i].id for i in record.old)

    def new_ids(self, record: Record) -> tuple[str, ...]:
        return tuple(self.new[i].id for i in record.new)


def diff(old_text: str, new_text: str, tau: float = DEFAULT_TAU) -> DiffResult:
    """Segment, align and classify. The result always satisfies the conservation invariant."""
    old, new = segment(old_text), segment(new_text)
    sim = similarity.compute(old, new)
    ops = align(sim, tau)
    old_free = sorted(i for op in ops if op.kind == "delete" for i in op.old)
    new_free = sorted(j for op in ops if op.kind == "insert" for j in op.new)
    moves = match_moves(sim, old_free, new_free)
    records = classify(old, new, ops, moves)
    check_conservation(old, new, records)
    return DiffResult(old, new, records)
