# clause-diff-viewer

[![CI](https://github.com/SlateGitOrg/clause-diff-viewer/actions/workflows/ci.yml/badge.svg)](https://github.com/SlateGitOrg/clause-diff-viewer/actions/workflows/ci.yml)

![clause-diff-viewer](assets/hero.png)

clause-diff-viewer compares two versions of a vendor agreement (terms of service, a data processing addendum) clause by clause. It aligns the clauses with a monotone dynamic program, finds clauses that moved with a bipartite matching, labels every clause as unchanged, renumbered, edited, moved, moved+edited, split, merged, added or deleted, and reports the substantive changes first: a shorter notice window, a lower liability cap, a `shall` that became `may`, a new transfer region. Every old and new clause lands in exactly one record. All agreements in this repository are synthetic.

## The problem

Vendor-risk reviewers have to find the changes that matter in each new version of a supplier's terms. Vendors reorder and renumber sections between versions, so a line diff marks nearly everything as changed. A clause that was moved and edited at once looks like an unrelated deletion plus an addition, which is where a reviewer is most likely to miss a changed liability cap or notice period.

## How it works

```mermaid
flowchart LR
    A["Old agreement"] --> S["Clause segmentation<br/>numbering + headings"]
    B["New agreement"] --> S
    S --> T["TF-IDF similarity<br/>word 1-2-grams, typed numbers"]
    T --> D["Monotone DP alignment<br/>match, split, merge, insert, delete"]
    D --> M["Bipartite move matching<br/>linear_sum_assignment"]
    M --> C["Clause classification<br/>9 labels, conservation check"]
    C --> X["Substance detectors<br/>durations, caps, modals, regions"]
    X --> R["Redline report<br/>Markdown + JSON"]
```

1. `segment` splits Markdown or plain text on `1.`, `1.2`, `1.2(a)`, `(iv)` and `Section 5`, keeping number, heading path, text and offsets.
2. `similarity` fits one TF-IDF vectoriser (word 1-2-grams, numbering stripped, durations normalised to days, amounts and percentages as typed tokens) on the union of both versions' clauses.
3. `align` runs a Needleman-Wunsch style DP over the two sequences. A match scores similarity minus tau (0.35); 1-to-2 splits and 2-to-1 merges score the concatenated similarity minus tau minus a small penalty; ties break in a fixed order.
4. `moves` pairs the old clauses the DP deleted with the new clauses it inserted using `scipy.optimize.linear_sum_assignment`, with a minimum similarity of 0.5.
5. `classify` labels each record and checks that no clause is dropped or counted twice. `substance` runs the detectors on edited, moved+edited, split and merged records.
6. `report` writes a Markdown redline (substantive findings first) or JSON.

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

clause-diff-viewer gen --seed 1 --out demo        # old.md, new.md, edit_script.json
clause-diff-viewer diff demo/old.md demo/new.md   # Markdown redline
clause-diff-viewer diff demo/old.md demo/new.md --json
clause-diff-viewer bench --seeds 50               # precision/recall vs difflib
pytest -q
```

`diff` accepts any two Markdown or plain-text agreements; `--tau` changes the match threshold.

## Example output

`clause-diff-viewer diff` on the seed 1 pair (70 old clauses, 77 new), with the per-clause redlines and structural lists elided:

```text
Old version: 70 clauses. New version: 77 clauses.

## Substantive changes

| Severity | Clause | Finding | Section |
| --- | --- | --- | --- |
| high | 3.3 → 3.4 | negation_removed will not sell→will sell | Data Processing Addendum / Processing Instructions |
| high | 11.3 → 6.1 | period_shortened 60d→30d | Data Processing Addendum / Security Measures |
| high | 6.2 → 7.2 | notice_shortened 30d→14d | Data Processing Addendum / Sub-processors |
| high | 8.1 → 9.1 | obligation_weakened shall notify→may notify | Data Processing Addendum / Data Subject Requests and Assistance |
| high | 9.1 → 10.1 | notice_shortened 30d→10d | Data Processing Addendum / Security Incidents |
| high | 10.1 → 11.1 | interval_lengthened 360d→720d | Data Processing Addendum / Audits |
| high | 11.1 → 12.2 | period_lengthened 45d→90d | Data Processing Addendum / Deletion and Return |
| high | 12.1 → 13.1 | cap_reduced 12→3 months | Data Processing Addendum / Fees, Liability and Term |
| high | 12.6 → 13.6 | percentage_decreased 5%→2% | Data Processing Addendum / Fees, Liability and Term |
| medium | 7.1 → 8.1 | region_added +Singapore | Data Processing Addendum / International Transfers |
| low | 12.5 → 13.4 | percentage_decreased 99.9%→99.5% | Data Processing Addendum / Fees, Liability and Term |

...

## Operation counts

| Operation | Records |
| --- | ---: |
| unchanged | 7 |
| renumbered | 42 |
| edited | 10 |
| moved | 3 |
| moved+edited | 2 |
| split | 2 |
| merged | 1 |
| added | 8 |
| deleted | 2 |
```

`clause-diff-viewer bench --seeds 50` (seeds 1-50, synthetic agreements with planted edits):

```text
Seeds 1-50

| Operation | Tool precision | Tool recall | difflib precision | difflib recall |
| --- | ---: | ---: | ---: | ---: |
| edited | 1.000 | 1.000 | n/a | 0.000 |
| moved | 1.000 | 1.000 | n/a | 0.000 |
| moved+edited | 1.000 | 1.000 | n/a | 0.000 |
| split | 1.000 | 1.000 | n/a | 0.000 |
| merged | 1.000 | 1.000 | n/a | 0.000 |
| added | 1.000 | 1.000 | 0.110 | 1.000 |
| deleted | 1.000 | 1.000 | 0.030 | 1.000 |
```

The baseline is a line diff (`difflib.SequenceMatcher`) over `id text` lines. It can only say that a line exists in one file and not the other, so a moved, renumbered or edited clause is reported as a delete plus an add. Its added and deleted precision is low for that reason, and its move, edit, split and merge recall is zero. It never predicts those four operations, so their precision is undefined and shown as `n/a`.

## Design decisions

- **Monotone DP plus a separate move pass.** The DP cannot cross, so a clause moved to another section is deleted and inserted. A second pass matches those leftovers by maximum-weight bipartite matching. This keeps the alignment simple and optimal for in-order text, and recognises moves without letting them distort the alignment of everything around them. The cost is that a moved clause must still be at least 0.5 similar to its old text to be recognised; a heavily rewritten move is reported as a delete plus an add.
- **Typed number tokens in the similarity.** `30 days` becomes `dur_30` and `$1,000,000` becomes `amt_1000000`, so two clauses that differ only in a notice period are still near-identical (and aligned) but not identical, which is what the edit detectors need.
- **Cross-references follow the renumbering.** `Section 4.2` is compared as `section #`, so renumbering a document does not make every cross-reference look like an edit, and a clause with identical text under a new number is `renumbered`. The reference targets are still checked: each old target is translated through the clause numbers the alignment matched and must equal the new target. A reference that now points somewhere else (`Section 4` to `Section 9`, `Schedule 2` to `Schedule 3`) makes the clause `edited` with a `reference_retargeted` finding. Only numeric targets are checked, schedules and annexes are not translated (a deliberate schedule renumbering is reported), and the check only runs when the old and new clause carry the same number of references.
- **Wrapped numbers stay in their clause.** A wrapped line such as `1.5 million dollars applies here.` is not read as clause 1.5: a quantity word or a lower-case word after a number that cannot be the next clause makes it a continuation line. A number that is the exact next clause (`1.2 Per diem expenses...` after `1.1`) always starts a clause, whatever its first word. The remaining ambiguity: a wrapped line whose number happens to be the next clause (`1.2 million` straight after `1.1`) is read as a clause.
- **Conservation is enforced, not assumed.** `diff` raises if any old or new clause is missing or repeated across records, and a Hypothesis test checks it over 200 random edit scripts in both directions.
- **Rule-based substance detectors.** Durations, caps, percentages, modals, negations and regions are matched by regex and paired by order or context overlap. They are explainable and cheap, but they only know the patterns in the code: a changed obligation worded another way is still shown in the word diff but is not given a finding. Two known gaps: a frequency word without a number (`every year` to `every second year`) is not a duration, and a modal is tracked once per verb, so a new `shall not be liable` goes unnoticed when an earlier `shall be ...` in the same clause uses the same verb. Durations use one fixed convention, a month is 30 days and a year 365, so `12 month` is shown as 360d next to `1 year` as 365d.
- **Synthetic benchmark.** The synthetic agreements are built from clause templates, and the thresholds (tau 0.35, 0.5 move floor) were chosen with them in mind. The perfect scores show that the pipeline recovers planted edits; they are not an estimate of accuracy on real contracts, which have more varied wording.

## Testing

```bash
pytest -q
```

54 tests pass: segmentation fixtures (including wrapped lines that begin with a number), similarity and alignment (including split, merge and tie-breaking), move matching, every detector, a Hypothesis conservation property (200 examples), the insert-a-section and moved-and-edited scenarios, retargeted and renumbered cross-references, exact recovery of the seed 1 edit script, the 50-seed benchmark thresholds, planted-finding recovery over all 50 seeds, byte-identical Markdown and JSON across runs, and the CLI. CI runs `ruff check`, `ruff format --check` and `pytest -q` on Python 3.12 and 3.13.

## Project layout

```text
src/clause_diff_viewer/
  segment.py     clause splitting
  textnorm.py    canonical text, typed tokens, number patterns
  similarity.py  TF-IDF cosine similarity
  align.py       monotone DP alignment
  moves.py       bipartite move matching
  classify.py    labels and the conservation check
  substance.py   word diff and substantive-change detectors
  diffing.py     end-to-end diff()
  report.py      Markdown and JSON output
  synth.py       seeded agreements and edit scripts
  _templates.py  clause templates for synth
  bench.py       precision/recall scoring and the difflib baseline
  cli.py         clause-diff-viewer command
tests/
```

## License

MIT
