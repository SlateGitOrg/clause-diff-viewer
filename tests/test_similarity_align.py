import numpy as np

from clause_diff_viewer import similarity
from clause_diff_viewer.align import align
from clause_diff_viewer.moves import match_moves
from clause_diff_viewer.segment import segment
from clause_diff_viewer.textnorm import canonical, typed_tokens


def _clauses(*texts):
    return segment("\n".join(f"{i + 1}.1 {t}" for i, t in enumerate(texts)) + "\n")


def test_typed_tokens_normalise_durations_and_numbering():
    assert "dur_30" in typed_tokens("within 30 days")
    assert typed_tokens("within 30 days") == ["within", "dur_30"]
    assert typed_tokens("within 4 weeks") == ["within", "dur_28"]
    assert typed_tokens("a cap of $1,000,000 and 5%") == [
        "a",
        "cap",
        "of",
        "amt_1000000",
        "and",
        "pct_5",
    ]
    assert canonical("see Section 4.2(a) and twelve (12) months") == "see section # and 12 months"


def test_cosine_identity_and_disjoint():
    old = _clauses("The vendor shall encrypt all data at rest.", "Fees are due monthly.")
    new = _clauses("Fees are due monthly.", "Completely unrelated sentence about holidays.")
    sim = similarity.compute(old, new)
    assert sim.pair[1, 0] == 1.0
    assert sim.pair[0, 1] == 0.0


def test_numbers_are_typed_tokens_in_similarity():
    old = _clauses("Notice must be given within 30 days of the incident.")
    same = _clauses("Notice must be given within 30 days of the incident.")
    other = _clauses("Notice must be given within 10 days of the incident.")
    assert similarity.compute(old, same).pair[0, 0] > similarity.compute(old, other).pair[0, 0]


def test_align_is_monotone_and_total():
    old = _clauses("alpha beta gamma delta", "epsilon zeta eta theta", "iota kappa lambda mu")
    new = _clauses("alpha beta gamma delta", "iota kappa lambda mu", "brand new text entirely")
    ops = align(similarity.compute(old, new))
    assert [(o.kind, o.old, o.new) for o in ops] == [
        ("match", (0,), (0,)),
        ("delete", (1,), ()),
        ("match", (2,), (1,)),
        ("insert", (), (2,)),
    ]


def test_align_detects_split_and_merge():
    one = "The processor will notify the controller of every incident without delay"
    two = "and will provide a written report describing the cause and the remedial steps taken"
    old = _clauses(f"{one} {two}")
    new = _clauses(one, two)
    kinds = [o.kind for o in align(similarity.compute(old, new))]
    assert kinds == ["split"]
    assert [o.kind for o in align(similarity.compute(new, old))] == ["merge"]


def test_alignment_ties_are_deterministic():
    old = _clauses("same words here", "same words here")
    new = _clauses("same words here")
    first = align(similarity.compute(old, new))
    assert first == align(similarity.compute(old, new))
    assert [(o.kind, o.old) for o in first] == [("delete", (0,)), ("match", (1,))]


def test_move_matching_is_maximum_weight_with_floor():
    old = _clauses(
        "audit logs are retained for ninety days",
        "backups are encrypted with managed keys",
        "zzz qqq www",
    )
    new = _clauses(
        "backups are encrypted with managed keys and rotated",
        "audit logs are retained for ninety days",
        "something else entirely different",
    )
    sim = similarity.compute(old, new)
    pairs = match_moves(sim, [0, 1, 2], [0, 1, 2])
    assert [(o, n) for o, n, _ in pairs] == [(1, 0), (0, 1)]
    assert all(s >= 0.5 for _, _, s in pairs)
    assert match_moves(sim, [], [0]) == []
    assert np.isclose(sim.pair[2, 2], 0.0)
