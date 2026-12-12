"""Markdown redline report and JSON export."""

from __future__ import annotations

import json

from .diffing import DiffResult
from .model import LABELS, Record
from .substance import SEVERITY_RANK

_STRUCTURAL = ("moved", "moved+edited", "split", "merged", "added", "deleted", "renumbered")


def counts(result: DiffResult) -> dict[str, int]:
    """Records per label, with every label present."""
    out = dict.fromkeys(LABELS, 0)
    for r in result.records:
        out[r.label] += 1
    return out


def _ref(result: DiffResult, r: Record) -> str:
    old, new = "+".join(result.old_ids(r)), "+".join(result.new_ids(r))
    if old and new:
        return old if old == new else f"{old} → {new}"
    return old or new


def _section(result: DiffResult, r: Record) -> str:
    clauses = [result.new[i] for i in r.new] or [result.old[i] for i in r.old]
    path = clauses[0].heading_path
    return " / ".join(path) if path else "-"


def _redline(r: Record) -> str:
    parts = []
    for op, text in r.word_diff:
        parts.append({"equal": text, "delete": f"~~{text}~~", "insert": f"**{text}**"}[op])
    return " ".join(parts)


def _excerpt(text: str, limit: int = 90) -> str:
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def render_markdown(result: DiffResult) -> str:
    """Substantive findings first, then structural changes, then the per-operation counts."""
    lines = ["# Clause redline", ""]
    lines.append(f"Old version: {len(result.old)} clauses. New version: {len(result.new)} clauses.")
    lines.append("")

    findings = [
        (SEVERITY_RANK[f.severity], idx, f, r)
        for idx, r in enumerate(result.records)
        for f in r.findings
    ]
    findings.sort(key=lambda t: (t[0], t[1], t[2].kind, t[2].direction))
    lines.append("## Substantive changes")
    lines.append("")
    if findings:
        lines.append("| Severity | Clause | Finding | Section |")
        lines.append("| --- | --- | --- | --- |")
        for _, _, f, r in findings:
            lines.append(
                f"| {f.severity} | {_ref(result, r)} | {f.label} | {_section(result, r)} |"
            )
    else:
        lines.append("No substantive changes detected.")
    lines.append("")

    redlined = [
        r for r in result.records if r.label in ("edited", "moved+edited", "split", "merged")
    ]
    if redlined:
        lines.append("### Redlines")
        lines.append("")
        for r in redlined:
            lines.append(f"- **{_ref(result, r)}** ({r.label}): {_redline(r)}")
        lines.append("")

    lines.append("## Structural changes")
    lines.append("")
    any_structural = False
    for label in _STRUCTURAL:
        recs = result.of(label)
        if not recs:
            continue
        any_structural = True
        lines.append(f"### {label.capitalize()} ({len(recs)})")
        lines.append("")
        for r in recs:
            if label == "renumbered":
                continue
            body = result.new[r.new[0]].text if r.new else result.old[r.old[0]].text
            lines.append(f"- {_ref(result, r)}: {_excerpt(body)}")
        if label == "renumbered":
            lines.append(
                "Clauses with identical text under a new number: "
                + ", ".join(_ref(result, r) for r in recs[:12])
                + (", ..." if len(recs) > 12 else "")
            )
        lines.append("")
    if not any_structural:
        lines.append("No structural changes.")
        lines.append("")

    lines.append("## Operation counts")
    lines.append("")
    lines.append("| Operation | Records |")
    lines.append("| --- | ---: |")
    for label, n in counts(result).items():
        lines.append(f"| {label} | {n} |")
    lines.append("")
    return "\n".join(lines)


def to_dict(result: DiffResult) -> dict:
    records = []
    for r in result.records:
        item: dict = {
            "label": r.label,
            "old": list(result.old_ids(r)),
            "new": list(result.new_ids(r)),
            "similarity": round(r.similarity, 4),
        }
        if r.label != "unchanged":
            item["old_text"] = " ".join(result.old[i].text for i in r.old)
            item["new_text"] = " ".join(result.new[i].text for i in r.new)
        if r.findings:
            item["findings"] = [f.to_dict() for f in r.findings]
        if r.word_diff:
            item["word_diff"] = [{"op": op, "text": text} for op, text in r.word_diff]
        records.append(item)
    return {
        "old_clauses": len(result.old),
        "new_clauses": len(result.new),
        "counts": counts(result),
        "records": records,
    }


def render_json(result: DiffResult) -> str:
    return json.dumps(to_dict(result), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
