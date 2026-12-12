"""Plain data containers shared by every stage of the pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field

LABELS = (
    "unchanged",
    "renumbered",
    "edited",
    "moved",
    "moved+edited",
    "split",
    "merged",
    "added",
    "deleted",
)


@dataclass(frozen=True)
class Clause:
    """One clause of an agreement.

    ``id`` is the qualified number (``1.2(a)(iv)``) and is unique within a document;
    ``number`` is the label as written on the clause line itself.
    """

    index: int
    id: str
    number: str
    heading_path: tuple[str, ...]
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Finding:
    """One substantive change detected in an edited clause."""

    kind: str
    direction: str
    severity: str
    detail: str

    @property
    def label(self) -> str:
        return f"{self.kind} {self.direction}"

    def to_dict(self) -> dict[str, str]:
        return {
            "kind": self.kind,
            "direction": self.direction,
            "severity": self.severity,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class Record:
    """One alignment record: a label plus the old and new clauses it accounts for."""

    label: str
    old: tuple[int, ...]
    new: tuple[int, ...]
    similarity: float = 0.0
    findings: tuple[Finding, ...] = field(default=())
    word_diff: tuple[tuple[str, str], ...] = field(default=())
