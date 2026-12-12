from clause_diff_viewer.substance import detect, word_diff


def _labels(old, new):
    return {f.label for f in detect(old, new)}


def test_notice_shortened_in_days():
    findings = detect(
        "The vendor shall notify the customer within 30 days.",
        "The vendor shall notify the customer within 10 days.",
    )
    assert [(f.kind, f.direction) for f in findings] == [("notice_shortened", "30d→10d")]
    assert findings[0].severity == "high"


def test_weeks_and_months_are_normalised_to_days():
    findings = detect("Notice is due within 2 weeks.", "Notice is due within 1 month.")
    assert [(f.kind, f.direction) for f in findings] == [("notice_lengthened", "14d→30d")]


def test_obligation_weakened_and_strengthened():
    weak = detect("The vendor shall notify the customer.", "The vendor may notify the customer.")
    assert [f.kind for f in weak] == ["obligation_weakened"]
    strong = detect("The vendor may notify the customer.", "The vendor must notify the customer.")
    assert [f.kind for f in strong] == ["obligation_strengthened"]


def test_negation_removed_and_added():
    gone = detect("The vendor will not sell data.", "The vendor will sell data.")
    assert [(f.kind, f.severity) for f in gone] == [("negation_removed", "high")]
    back = detect("The vendor will sell data.", "The vendor will not sell data.")
    assert [f.kind for f in back] == ["negation_added"]


def test_cap_reduced_spelled_digits():
    findings = detect(
        "Liability is limited to twelve (12) months of fees paid.",
        "Liability is limited to three (3) months of fees paid.",
    )
    assert [(f.kind, f.direction, f.severity) for f in findings] == [
        ("cap_reduced", "12→3 months", "high")
    ]


def test_amount_and_percentage_changes():
    assert _labels("Cover of $2,000,000 applies.", "Cover of $1,000,000 applies.") == {
        "amount_decreased $2,000,000→$1,000,000"
    }
    assert _labels("A credit of 5% applies.", "A credit of 10% applies.") == {
        "percentage_increased 5%→10%"
    }


def test_region_and_safeguard_changes():
    found = detect(
        "Transfers stay in the European Economic Area under standard contractual clauses.",
        "Transfers stay in the European Economic Area and India.",
    )
    kinds = {f.kind for f in found}
    assert kinds == {"region_added", "transfer_safeguard_removed"}
    assert all(f.severity == "high" for f in found)


def test_no_findings_for_cosmetic_edit():
    assert detect("The vendor logs access.", "The vendor keeps logs of access.") == ()


def test_findings_are_sorted_high_severity_first():
    found = detect(
        "Fees rise by 5% and the vendor shall notify within 30 days.",
        "Fees rise by 6% and the vendor may notify within 29 days.",
    )
    ranks = [f.severity for f in found]
    assert ranks == sorted(ranks, key={"high": 0, "medium": 1, "low": 2}.get)


def test_word_diff_marks_inserts_and_deletes():
    assert word_diff("pay within 30 days", "pay within 10 days") == (
        ("equal", "pay within"),
        ("delete", "30"),
        ("insert", "10"),
        ("equal", "days"),
    )


def test_recurrence_is_an_interval_not_a_notice_period():
    found = detect(
        "The Customer may audit once in any twelve (12) month period, on written notice.",
        "The Customer may audit once in any twenty-four (24) month period, on written notice.",
    )
    assert [f.kind for f in found] == ["interval_lengthened"]


def test_notify_earlier_in_the_sentence_makes_it_a_notice_period():
    found = detect(
        "The vendor will notify the customer without undue delay and in any event within 30 days.",
        "The vendor will notify the customer without undue delay and in any event within 10 days.",
    )
    assert [f.kind for f in found] == ["notice_shortened"]


def test_retention_period_is_not_a_notice():
    found = detect(
        "Logs are kept for no longer than 60 days.", "Logs are kept for no longer than 30 days."
    )
    assert [f.kind for f in found] == ["period_shortened"]
