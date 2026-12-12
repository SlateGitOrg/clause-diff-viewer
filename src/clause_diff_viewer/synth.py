"""Seeded generator for agreements, version pairs and the ground-truth edit script.

Three fictional vendors publish a data processing addendum of roughly 70-80 clauses in 12
sections. A version pair applies a fixed edit plan: 8 in-place edits (including
``within 30 days`` -> ``within 10 days`` and ``twelve (12) months of fees`` -> ``three (3) months
of fees``), 1 modal flip, 1 negation removal, 5 moves (2 also edited), 2 splits, 1 merge,
3 additions, 2 deletions, and a new section inserted at position 4 that renumbers everything after
it. The script records the expected alignment record for every clause, so recovery can be scored.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ._templates import EXTRAS, NEW_SECTIONS, SECTIONS, Mutation, Slot

VENDORS = (
    ("Northwind Cloud", "Northwind"),
    ("Brightpath Analytics", "Brightpath"),
    ("Cedarline Software", "Cedarline"),
)
INSERT_AT = 3  # zero-based: the new section becomes section 4
MIN_MOVE_DISTANCE = 3
_REGION_CHOICES = (
    "the European Economic Area and the United Kingdom",
    "the European Economic Area, Switzerland and the United Kingdom",
    "the European Economic Area",
)
_EDIT_POOL = (
    "sub_notice",
    "xfer_regions",
    "retention",
    "del_end",
    "aud_freq",
    "insurance",
    "sla_uptime",
    "sla_credit",
)
_FORCED = ("inc_notify", "liab_cap", "dsr_notify", "no_sell")
_N_SPLIT, _N_MOVE, _N_MOVE_EDITED, _N_DELETE, _N_ADD = 2, 5, 2, 2, 3


@dataclass(frozen=True)
class TruthRecord:
    """The record a perfect comparison would emit, in clause ids."""

    label: str
    old: tuple[str, ...]
    new: tuple[str, ...]
    expect: tuple[str, ...] = ()
    change: str = ""

    def key(self) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
        return (self.label, self.old, self.new)


@dataclass(frozen=True)
class EditScript:
    seed: int
    vendor: str
    inserted_section: str
    records: tuple[TruthRecord, ...]

    def planted(self) -> list[TruthRecord]:
        """Records other than unchanged and renumbered, i.e. the edits that were planted."""
        return [r for r in self.records if r.label not in ("unchanged", "renumbered")]

    def to_dict(self) -> dict:
        return {
            "seed": self.seed,
            "vendor": self.vendor,
            "inserted_section": {"position": INSERT_AT + 1, "title": self.inserted_section},
            "planted": [
                {
                    "op": r.label,
                    "old": list(r.old),
                    "new": list(r.new),
                    **({"expect_findings": list(r.expect)} if r.expect else {}),
                    **({"change": r.change} if r.change else {}),
                }
                for r in self.planted()
            ],
            "renumbered": sum(1 for r in self.records if r.label == "renumbered"),
            "unchanged": sum(1 for r in self.records if r.label == "unchanged"),
        }


@dataclass(frozen=True)
class GeneratedPair:
    old_text: str
    new_text: str
    script: EditScript


@dataclass
class _Item:
    old: tuple[int, ...]  # uids of the old clauses this item descends from
    text: str
    op: str = "same"  # same|edited|moved|moved+edited|split|merged|added
    group: int = 0
    expect: tuple[str, ...] = ()
    change: str = ""
    slot: str = ""


@dataclass
class _Plan:
    params: dict = field(default_factory=dict)


def _params(rng: random.Random, short: str) -> dict:
    sub_days = rng.choice((30, 45, 60))
    insurance = rng.choice((2, 3, 5))
    credit = rng.choice((5, 10, 15))
    delete_days = rng.choice((30, 45))
    retention = rng.choice((60, 90, 120))
    return {
        "V": short,
        "sub_days": sub_days,
        "sub_low": {30: 14, 45: 21, 60: 30}[sub_days],
        "retention_days": retention,
        "retention_low": retention // 2,
        "delete_days": delete_days,
        "delete_high": delete_days * 2,
        "dsr_days": rng.choice((5, 7, 10)),
        "regions": rng.choice(_REGION_CHOICES),
        "insurance": f"${insurance},000,000",
        "insurance_low": f"${ {2: 1, 3: 1, 5: 2}[insurance] },000,000",
        "credit": f"{credit}%",
        "credit_low": f"{ {5: 2, 10: 5, 15: 10}[credit] }%",
        "uptime": "99.9%",
        "uptime_low": "99.5%",
    }


def _render(slot: Slot, params: dict) -> str:
    return slot.text.format(**params)


def _mutate(slot: Slot, text: str, params: dict) -> tuple[str, Mutation, str]:
    m = slot.mutations[0]
    find, repl = m.find.format(**params), m.repl.format(**params)
    assert find in text, (slot.key, find)
    return text.replace(find, repl, 1), m, f"{find} -> {repl}"


def _two_sentences(text: str) -> tuple[str, str] | None:
    parts = text.split(". ")
    if len(parts) != 2 or not text.endswith("."):
        return None
    first, second = parts[0] + ".", parts[1]
    if min(len(first.split()), len(second.split())) < 8:
        return None
    return first, second


def _split_distance(a: int, b: int) -> bool:
    return abs(a - b) >= MIN_MOVE_DISTANCE


def _insertion_point(rng: random.Random, items: list[_Item]) -> int:
    """A random index that does not fall between the two halves of a split clause."""
    allowed = [
        i
        for i in range(len(items) + 1)
        if not (0 < i < len(items) and items[i - 1].group and items[i - 1].group == items[i].group)
    ]
    return rng.choice(allowed)


def _number(sections: list[tuple[str, list[_Item]]]) -> list[list[str]]:
    return [
        [f"{s + 1}.{k + 1}" for k in range(len(items))] for s, (_, items) in enumerate(sections)
    ]


def _markdown(title: str, vendor: str, sections: list[tuple[str, list[_Item]]]) -> str:
    out = [f"# {title}", "", f"Between the Customer and {vendor}.", ""]
    ids = _number(sections)
    for s, (name, items) in enumerate(sections):
        out += [f"## {s + 1}. {name}", ""]
        for cid, item in zip(ids[s], items, strict=True):
            out += [f"{cid} {item.text}", ""]
    return "\n".join(out)


def generate(seed: int) -> GeneratedPair:
    """Build the old and new agreement for ``seed`` plus the ground-truth edit script."""
    rng = random.Random(seed)
    vendor_name, short = VENDORS[seed % len(VENDORS)]
    params = _params(rng, short)
    slots: dict[str, Slot] = {s.key: s for _, group in SECTIONS for s in group}

    protected = {k for k, s in slots.items() if s.mutations or _two_sentences(_render(s, params))}
    droppable = sorted(set(slots) - protected)
    dropped = set(rng.sample(droppable, rng.randint(14, 22)))

    # Old version: surviving slots, numbered by section.
    old_sections: list[tuple[str, list[_Item]]] = []
    uid = 0
    uid_of: dict[str, int] = {}
    for name, group in SECTIONS:
        items = []
        for slot in group:
            if slot.key in dropped:
                continue
            items.append(_Item((uid,), _render(slot, params), slot=slot.key))
            uid_of[slot.key] = uid
            uid += 1
        old_sections.append((name, items))
    old_ids = _number(old_sections)
    id_of_uid = {
        item.old[0]: old_ids[s][k]
        for s, (_, items) in enumerate(old_sections)
        for k, item in enumerate(items)
    }
    present = sorted(uid_of)

    # Role assignment (every choice draws from a sorted list so seeds are reproducible).
    edits = list(_FORCED) + rng.sample(sorted(_EDIT_POOL), 8 - 2)
    used = set(edits)
    splittable = [k for k in present if k not in used and _two_sentences(_render(slots[k], params))]
    splits = rng.sample(splittable, _N_SPLIT)
    used |= set(splits)
    with_mutation = [k for k in present if k not in used and slots[k].mutations]
    moved_edited = rng.sample(with_mutation, _N_MOVE_EDITED)
    used |= set(moved_edited)
    plain_pool = [k for k in present if k not in used]
    moved_plain = rng.sample(plain_pool, _N_MOVE - _N_MOVE_EDITED)
    used |= set(moved_plain)
    deletes = rng.sample([k for k in present if k not in used], _N_DELETE)
    used |= set(deletes)
    pairs = [
        (a.slot, b.slot)
        for _, items in old_sections
        for a, b in zip(items, items[1:], strict=False)
        if a.slot not in used and b.slot not in used
    ]
    merge_pair = rng.choice(pairs)
    used |= set(merge_pair)
    extras = rng.sample(EXTRAS, _N_ADD)

    new_sections: list[tuple[str, list[_Item]]] = [
        (name, [_Item(i.old, i.text, slot=i.slot) for i in items]) for name, items in old_sections
    ]

    def find(key: str) -> tuple[int, int]:
        for s, (_, items) in enumerate(new_sections):
            for k, item in enumerate(items):
                if item.slot == key:
                    return s, k
        raise KeyError(key)

    # 1. In-place edits and the modal flip / negation removal.
    for key in edits:
        s, k = find(key)
        item = new_sections[s][1][k]
        item.text, m, change = _mutate(slots[key], item.text, params)
        item.op, item.expect, item.change = "edited", (m.kind,) if m.kind else (), change

    # 2. Merge two adjacent clauses.
    s, k = find(merge_pair[0])
    items = new_sections[s][1]
    a, b = items[k], items[k + 1]
    items[k : k + 2] = [_Item(a.old + b.old, f"{a.text} {b.text}", "merged", slot=a.slot)]

    # 3. Splits.
    for key in splits:
        s, k = find(key)
        items = new_sections[s][1]
        first, second = _two_sentences(items[k].text)  # type: ignore[misc]
        g = items[k].old[0] + 1
        items[k : k + 1] = [
            _Item(items[k].old, first, "split", g, slot=key),
            _Item(items[k].old, second, "split", g, slot=key),
        ]

    # 4. Deletions.
    deleted_uids = []
    for key in deletes:
        s, k = find(key)
        deleted_uids.append(new_sections[s][1][k].old[0])
        del new_sections[s][1][k]

    # 5. Moves: remove, then insert at least MIN_MOVE_DISTANCE sections away.
    for key in moved_edited + moved_plain:
        s, k = find(key)
        item = new_sections[s][1].pop(k)
        item.op = "moved"
        if key in moved_edited:
            item.text, m, change = _mutate(slots[key], item.text, params)
            item.op, item.expect, item.change = "moved+edited", (m.kind,) if m.kind else (), change
        targets = [t for t in range(len(new_sections)) if _split_distance(t, s)]
        t = rng.choice(targets)
        new_sections[t][1].insert(_insertion_point(rng, new_sections[t][1]), item)

    # 6. Additions.
    for slot in extras:
        t = rng.randrange(len(new_sections))
        new_sections[t][1].insert(
            _insertion_point(rng, new_sections[t][1]), _Item((), _render(slot, params), "added")
        )

    # 7. A new section at position 4.
    new_title, new_slots = NEW_SECTIONS[rng.randrange(len(NEW_SECTIONS))]
    new_sections.insert(
        INSERT_AT, (new_title, [_Item((), _render(sl, params), "added") for sl in new_slots])
    )

    # Ground truth.
    new_ids = _number(new_sections)
    records: list[TruthRecord] = []
    groups: dict[int, list[tuple[_Item, str]]] = {}
    for s, (_, items) in enumerate(new_sections):
        for k, item in enumerate(items):
            cid = new_ids[s][k]
            if item.op == "added":
                records.append(TruthRecord("added", (), (cid,)))
            elif item.op == "split":
                groups.setdefault(item.group, []).append((item, cid))
            elif item.op == "merged":
                records.append(TruthRecord("merged", tuple(id_of_uid[u] for u in item.old), (cid,)))
            elif item.op in ("edited", "moved", "moved+edited"):
                records.append(
                    TruthRecord(
                        item.op, (id_of_uid[item.old[0]],), (cid,), item.expect, item.change
                    )
                )
            else:
                old_id = id_of_uid[item.old[0]]
                records.append(
                    TruthRecord("unchanged" if old_id == cid else "renumbered", (old_id,), (cid,))
                )
    for members in groups.values():
        old_id = id_of_uid[members[0][0].old[0]]
        records.append(TruthRecord("split", (old_id,), tuple(c for _, c in members)))
    for u in deleted_uids:
        records.append(TruthRecord("deleted", (id_of_uid[u],), ()))

    title = "Data Processing Addendum"
    return GeneratedPair(
        old_text=_markdown(title, vendor_name, old_sections),
        new_text=_markdown(title, vendor_name, new_sections),
        script=EditScript(seed, vendor_name, new_title, tuple(sorted(records, key=_sort_key))),
    )


def _sort_key(r: TruthRecord) -> tuple:
    return (r.label, r.old, r.new)
