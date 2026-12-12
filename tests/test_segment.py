from clause_diff_viewer.segment import segment

FIXTURE = """# Vendor Terms

## 1. Definitions

1.1 "Data" means customer data.
Continued on a second line.

1.2 Security
1.2(a) Encrypt data at rest.
(iv) Keep audit logs.

2. Short heading
2.1 First clause of two.

Section 5 Termination applies after thirty days.
"""


def test_expected_ids_and_texts():
    clauses = segment(FIXTURE)
    assert [c.id for c in clauses] == ["1.1", "1.2", "1.2(a)", "1.2(a)(iv)", "2.1", "Section 5"]
    assert clauses[0].text == '"Data" means customer data. Continued on a second line.'
    assert clauses[2].text == "Encrypt data at rest."
    assert clauses[3].number == "(iv)"
    assert clauses[5].text == "Termination applies after thirty days."


def test_heading_path_and_numbered_title_line():
    clauses = segment(FIXTURE)
    assert clauses[0].heading_path == ("Vendor Terms", "Definitions")
    assert clauses[4].heading_path == ("Vendor Terms", "Short heading")


def test_offsets_slice_the_source():
    clauses = segment(FIXTURE)
    assert FIXTURE[clauses[1].start : clauses[1].end] == "1.2 Security"
    assert FIXTURE[clauses[0].start : clauses[0].end].endswith("Continued on a second line.")


def test_top_level_numbered_clause_is_a_clause():
    clauses = segment("1. The Supplier shall deliver the Services on time and in full.\n2. Fees.\n")
    assert [c.id for c in clauses] == ["1", "2"]


def test_duplicate_ids_are_made_unique():
    ids = [c.id for c in segment("1.1 One clause here.\n1.1 Another clause here.\n")]
    assert ids == ["1.1", "1.1~2"]


def test_text_before_first_clause_is_ignored():
    assert segment("Preamble only.\n\nMore preamble.\n") == []


def test_wrapped_line_starting_with_a_decimal_stays_in_its_clause():
    text = "1.1 The cap is limited to\n1.5 million dollars applies here.\n\n1.2 Next clause.\n"
    clauses = segment(text)
    assert [c.id for c in clauses] == ["1.1", "1.2"]
    assert clauses[0].text == "The cap is limited to 1.5 million dollars applies here."


def test_wrapped_line_starting_with_a_whole_number_stays_in_its_clause():
    text = "1.1 Fees are due within\n30. days of invoice.\n"
    assert [c.id for c in segment(text)] == ["1.1"]


def test_next_numbered_clause_starting_with_a_quantity_word_is_still_a_clause():
    text = (
        "1.1 Fees are payable.\n"
        "1.2 Per diem expenses are reimbursed.\n"
        "1.3 Days of notice are counted from receipt.\n"
        "1.4 Months of arrears accrue interest.\n"
    )
    assert [c.id for c in segment(text)] == ["1.1", "1.2", "1.3", "1.4"]
