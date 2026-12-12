from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from clause_diff_viewer import diff
from clause_diff_viewer.synth import generate

BASE = generate(7).old_text


def _lines(text):
    return [ln for ln in text.splitlines() if ln[:1].isdigit() and not ln.startswith("#")]


def _doc(bodies):
    return "\n\n".join(f"{i // 5 + 1}.{i % 5 + 1} {b}" for i, b in enumerate(bodies)) + "\n"


def _bodies(text):
    return [ln.split(" ", 1)[1] for ln in _lines(text)]


def _assert_conserved(result):
    old = sorted(i for r in result.records for i in r.old)
    new = sorted(i for r in result.records for i in r.new)
    assert old == list(range(len(result.old)))
    assert new == list(range(len(result.new)))


edit_script = st.lists(
    st.tuples(
        st.sampled_from(["delete", "move", "edit", "swap", "dup", "insert"]),
        st.integers(0, 10_000),
        st.integers(0, 10_000),
    ),
    max_size=14,
)


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(script=edit_script)
def test_conservation_over_random_edit_scripts(script):
    bodies = _bodies(BASE)[:30]
    new = list(bodies)
    for op, a, b in script:
        if not new:
            break
        i, j = a % len(new), b % len(new)
        if op == "delete":
            del new[i]
        elif op == "move":
            new.insert(j, new.pop(i))
        elif op == "edit":
            new[i] = new[i].replace("will", "may", 1) + f" Extra term {b}."
        elif op == "swap":
            new[i], new[j] = new[j], new[i]
        elif op == "dup":
            new.insert(j, new[i])
        else:
            new.insert(j, f"A freshly drafted obligation number {b} about escrow and insurance.")
    for old_text, new_text in ((_doc(bodies), _doc(new)), (_doc(new), _doc(bodies))):
        _assert_conserved(diff(old_text, new_text))


def test_identical_documents_are_all_unchanged():
    result = diff(BASE, BASE)
    assert {r.label for r in result.records} == {"unchanged"}
    assert len(result.records) == len(result.old)


def test_additions_and_deletions_mirror_each_other(seed1):
    forward = diff(seed1.old_text, seed1.new_text)
    backward = diff(seed1.new_text, seed1.old_text)
    added = sorted(forward.new[r.new[0]].text for r in forward.of("added"))
    deleted = sorted(backward.old[r.old[0]].text for r in backward.of("deleted"))
    assert added == deleted and len(added) == 8
    assert len(forward.of("deleted")) == len(backward.of("added")) == 2


def test_inserted_section_renumbers_without_edits_or_moves():
    bodies = _bodies(BASE)
    old = _doc(bodies)
    # Four sections of five clauses, then a new section of three, then the rest renumbered.
    new_bodies = (
        bodies[:15]
        + [
            "The vendor keeps a continuity plan for the Services.",
            "The plan is tested once each year and the summary shared on request.",
            "Recovery time objectives are stated in the Order Form.",
        ]
        + bodies[15:]
    )
    result = diff(old, _doc(new_bodies))
    assert len(result.of("added")) == 3
    assert len(result.of("edited")) == 0 and len(result.of("moved")) == 0
    assert len(result.of("renumbered")) == len(bodies) - 15


def test_moved_and_edited_clause_is_one_record():
    bodies = _bodies(BASE)
    target = 12  # section 3 in the flat five-clauses-per-section layout of _doc
    edited = bodies[target] + " The parties confirm any such change in writing."
    new = bodies[:target] + bodies[target + 1 :]
    new.insert(43, edited)  # section 9
    assert _doc(new).splitlines()[2 * 43].startswith("9.4 ")
    result = diff(_doc(bodies), _doc(new))
    moved = result.of("moved+edited")
    assert len(moved) == 1
    assert result.old[moved[0].old[0]].text == bodies[target]
    assert result.of("deleted") == [] and result.of("added") == []


def test_seed_one_record_counts(seed1):
    result = diff(seed1.old_text, seed1.new_text)
    counts = {
        label: len(result.of(label))
        for label in ("edited", "moved", "moved+edited", "split", "merged", "added", "deleted")
    }
    assert counts == {
        "edited": 10,
        "moved": 3,
        "moved+edited": 2,
        "split": 2,
        "merged": 1,
        "added": 8,
        "deleted": 2,
    }


_REFS_OLD = (
    "1.1 Intro text here.\n\n1.2 Breach is handled under Section 4 and Schedule 2 of this DPA.\n\n"
)
_REFS_OLD += "2.1 Other.\n\n3.1 Retention.\n\n4.1 Security.\n"


def test_retargeted_cross_reference_is_an_edit_with_a_finding():
    new = _REFS_OLD.replace("Section 4", "Section 9")
    result = diff(_REFS_OLD, new)
    (edited,) = result.of("edited")
    assert [f.kind for f in edited.findings] == ["reference_retargeted"]
    assert edited.findings[0].direction == "section 4→section 9"
    assert not result.of("unchanged") or edited not in result.of("unchanged")
    schedule = diff(_REFS_OLD, _REFS_OLD.replace("Schedule 2", "Schedule 3"))
    assert schedule.of("edited")[0].findings[0].direction == "schedule 2→schedule 3"


def test_reference_that_follows_a_renumbered_target_is_not_an_edit():
    old = "1.1 Intro.\n\n1.2 See Section 2.1 for details.\n\n2.1 Detail clause one.\n"
    new = "1.1 Intro.\n\n1.2 See Section 3.1 for details.\n\n3.1 Detail clause one.\n"
    result = diff(old, new)
    assert not result.of("edited")
    assert {r.label for r in result.records} == {"unchanged", "renumbered"}
