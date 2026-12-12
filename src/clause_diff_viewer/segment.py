"""Split an agreement (Markdown or plain text) into numbered clauses."""

from __future__ import annotations

import re

from .model import Clause

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_SECTION_WORD = re.compile(r"^(Section\s+\d+(?:\.\d+)*)\s*[.:–—-]?\s*(.*)$")
_SUB = re.compile(r"^(\d+(?:\.\d+)+)\(([a-z]{1,4}|\d+)\)\s*(.*)$")
_DECIMAL = re.compile(r"^(\d+(?:\.\d+)+)\.?\s+(.*)$")
_TOP = re.compile(r"^(\d+)\.\s+(.*)$")
_PAREN = re.compile(r"^\(([a-z]{1,4}|\d+)\)\s+(.*)$")
_NUM_PREFIX = re.compile(r"^(?:Section\s+)?\d+(?:\.\d+)*\.?\s+")

_HEADING_MAX_WORDS = 8
# A wrapped line such as "1.5 million dollars applies here." looks like clause 1.5. It continues
# the previous clause only when the number could not be the next clause (1.5 straight after 1.1)
# and the word after it is a quantity word or lower case. A number that is the exact next clause
# (1.2 after 1.1, "1.2 Per diem expenses...") always starts a clause.
_QUANTITY_WORDS = frozenset(
    {"million", "billion", "thousand", "hundred", "percent", "per", "times", "days", "months"}
)


def _strip_number(title: str) -> str:
    return _NUM_PREFIX.sub("", title).strip()


def _looks_like_heading(text: str) -> bool:
    words = text.split()
    return 0 < len(words) <= _HEADING_MAX_WORDS and text[-1] not in ".;:,"


def _parts(number: str) -> tuple[int, ...]:
    return tuple(int(p) for p in number.split("."))


def _could_follow(number: str, previous: tuple[int, ...] | None) -> bool:
    """Whether ``number`` is a plausible next clause after ``previous`` (sibling, child or next)."""
    if previous is None:
        return True
    parts = _parts(number)
    if parts[:-1] == previous[: len(parts) - 1] and len(parts) <= len(previous):
        return parts[-1] <= previous[len(parts) - 1] + 1
    return parts[-1] == 1 or parts[:-1] == previous


def _is_continuation(number: str, body: str, previous: tuple[int, ...] | None) -> bool:
    first = body.split(None, 1)[0] if body.strip() else ""
    if not first or _could_follow(number, previous):
        return False
    return first.lower() in _QUANTITY_WORDS or first[0].islower()


def _is_numbered_start(line: str) -> bool:
    return bool(_SUB.match(line) or _DECIMAL.match(line))


def segment(text: str) -> list[Clause]:
    """Return the clauses of ``text`` in document order.

    Recognised clause lines: ``1.`` (top level), ``1.2``, ``1.2(a)``, ``(iv)`` (child of the
    previous numbered clause) and ``Section 5``. Markdown headings, and short unpunctuated
    ``1. Title`` lines that introduce numbered sub-clauses, set the heading path but are not
    clauses. Unnumbered lines continue the current clause, and so do wrapped lines that merely
    begin with a number (``1.5 million dollars``: a quantity or lower-case word after a number
    that cannot be the next clause). Text before the first clause is ignored. Offsets index
    into ``text`` and cover the clause line through its last
    continuation line.
    """
    lines = text.splitlines(keepends=True)
    offsets: list[int] = []
    pos = 0
    for raw in lines:
        offsets.append(pos)
        pos += len(raw)

    stripped = [raw.strip() for raw in lines]
    clauses: list[dict] = []
    headings: list[tuple[int, str]] = []  # (level, title)
    current: dict | None = None
    parent_id = ""
    last_number: tuple[int, ...] | None = None

    def heading_path() -> tuple[str, ...]:
        return tuple(title for _, title in headings)

    def push_heading(level: int, title: str) -> None:
        while headings and headings[-1][0] >= level:
            headings.pop()
        headings.append((level, title))

    def start_clause(number: str, cid: str, body: str, line_no: int) -> dict:
        clause = {
            "number": number,
            "id": cid,
            "parts": [body.strip()],
            "path": heading_path(),
            "start": offsets[line_no],
            "end": offsets[line_no] + len(lines[line_no].rstrip("\r\n")),
        }
        clauses.append(clause)
        return clause

    for n, line in enumerate(stripped):
        if not line:
            continue
        m = _MD_HEADING.match(line)
        if m:
            push_heading(len(m.group(1)), _strip_number(m.group(2)))
            current = None
            continue
        m = _SUB.match(line)
        if m:
            number = f"{m.group(1)}({m.group(2)})"
            current = start_clause(number, number, m.group(3), n)
            parent_id = number
            last_number = _parts(m.group(1))
            continue
        m = _DECIMAL.match(line)
        if m and not (
            current is not None and _is_continuation(m.group(1), m.group(2), last_number)
        ):
            current = start_clause(m.group(1), m.group(1), m.group(2), n)
            parent_id = m.group(1)
            last_number = _parts(m.group(1))
            continue
        m = _SECTION_WORD.match(line)
        if m:
            current = start_clause(m.group(1), m.group(1), m.group(2), n)
            parent_id = m.group(1)
            continue
        m = _TOP.match(line)
        if m and not (
            current is not None and _is_continuation(m.group(1), m.group(2), last_number)
        ):
            body = m.group(2)
            following = next((s for s in stripped[n + 1 :] if s), "")
            if _looks_like_heading(body) and _is_numbered_start(following):
                push_heading(2, body.strip())
                current = None
            else:
                current = start_clause(m.group(1), m.group(1), body, n)
                parent_id = m.group(1)
                last_number = _parts(m.group(1))
            continue
        m = _PAREN.match(line)
        if m and parent_id:
            number = f"({m.group(1)})"
            current = start_clause(number, f"{parent_id}{number}", m.group(2), n)
            continue
        if current is not None:
            current["parts"].append(line)
            current["end"] = offsets[n] + len(lines[n].rstrip("\r\n"))

    seen: dict[str, int] = {}
    result: list[Clause] = []
    for index, c in enumerate(clauses):
        cid = c["id"]
        seen[cid] = seen.get(cid, 0) + 1
        if seen[cid] > 1:
            cid = f"{cid}~{seen[cid]}"
        result.append(
            Clause(
                index=index,
                id=cid,
                number=c["number"],
                heading_path=c["path"],
                text=" ".join(p for p in c["parts"] if p),
                start=c["start"],
                end=c["end"],
            )
        )
    return result
