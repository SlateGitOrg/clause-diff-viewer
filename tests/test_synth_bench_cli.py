import json
import re

import pytest

from clause_diff_viewer import bench, diff
from clause_diff_viewer.cli import main
from clause_diff_viewer.report import render_json, render_markdown
from clause_diff_viewer.segment import segment
from clause_diff_viewer.synth import generate

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _norm(text):
    return " ".join(ANSI.sub("", text).split())


def _ops(pair):
    planted = pair.script.planted()
    return {
        label: sum(1 for r in planted if r.label == label)
        for label in ("edited", "moved", "moved+edited", "split", "merged", "added", "deleted")
    }


@pytest.mark.parametrize("seed", [1, 2, 3, 17, 50])
def test_generated_agreements_match_the_brief(seed):
    pair = generate(seed)
    old, new = segment(pair.old_text), segment(pair.new_text)
    assert 60 <= len(old) <= 90 and 60 <= len(new) <= 90
    old_sections = {c.heading_path[-1] for c in old}
    new_sections = {c.heading_path[-1] for c in new}
    assert 10 <= len(old_sections) <= 12  # the brief's 10-12 sections
    assert len(new_sections) == len(old_sections) + 1  # plus the inserted section
    ops = _ops(pair)
    assert ops["edited"] == 10  # 8 in-place edits + modal flip + negation removal
    assert (ops["moved"], ops["moved+edited"]) == (3, 2)
    assert (ops["split"], ops["merged"], ops["deleted"]) == (2, 1, 2)
    assert ops["added"] >= 3 + 3  # 3 additions plus a new section of at least 3 clauses


def test_new_section_is_inserted_at_position_four(seed1):
    new = segment(seed1.new_text)
    fourth = [c for c in new if c.id.startswith("4.")]
    assert len(fourth) == 5
    assert {c.heading_path[-1] for c in fourth} == {seed1.script.inserted_section}


def test_generation_is_deterministic_and_seed_dependent():
    assert generate(5).new_text == generate(5).new_text
    assert generate(5).old_text != generate(6).old_text


def test_seed_one_recovers_the_planted_script_exactly(seed1):
    truth = {r.key() for r in seed1.script.records if r.label in bench.OPERATIONS}
    assert bench.tool_keys(seed1.old_text, seed1.new_text) == truth


def test_planted_findings_are_detected(seed1):
    result = diff(seed1.old_text, seed1.new_text)
    kinds = {
        (result.old_ids(r), result.new_ids(r)): {f.kind for f in r.findings} for r in result.records
    }
    checked = 0
    for t in seed1.script.planted():
        for expected in t.expect:
            assert expected in kinds[(t.old, t.new)], (t, kinds[(t.old, t.new)])
            checked += 1
    assert checked >= 4


def test_planted_findings_are_detected_over_all_benchmark_seeds():
    checked = 0
    for seed in range(1, 51):
        pair = generate(seed)
        result = diff(pair.old_text, pair.new_text)
        kinds = {
            (result.old_ids(r), result.new_ids(r)): {f.kind for f in r.findings}
            for r in result.records
        }
        for t in pair.script.planted():
            for expected in t.expect:
                assert expected in kinds[(t.old, t.new)], (seed, t, kinds[(t.old, t.new)])
                checked += 1
    assert checked >= 4 * 50


def test_precision_is_undefined_without_predictions():
    assert bench.Score(tp=0, fp=0, fn=3).precision is None
    assert bench.Score(tp=2, fp=2, fn=0).precision == 0.5
    totals = {
        "clause-diff-viewer": dict.fromkeys(bench.OPERATIONS, bench.Score(1, 0, 0)),
        "difflib": dict.fromkeys(bench.OPERATIONS, bench.Score(0, 0, 4)),
    }
    assert "| moved | 1.000 | 1.000 | n/a | 0.000 |" in bench.render_table(totals)


def test_benchmark_over_fifty_seeds_meets_targets():
    totals = bench.run(range(1, 51))
    for op in bench.OPERATIONS:
        tool = totals["clause-diff-viewer"][op]
        assert tool.precision >= 0.95 and tool.recall >= 0.95, op
    for op in ("moved", "moved+edited", "split", "merged", "edited"):
        assert totals["difflib"][op].recall == 0.0


def test_outputs_are_byte_identical_across_runs(seed1):
    first = diff(seed1.old_text, seed1.new_text)
    second = diff(seed1.old_text, seed1.new_text)
    assert render_markdown(first) == render_markdown(second)
    assert render_json(first) == render_json(second)


def test_markdown_lists_substance_before_structure(seed1):
    md = render_markdown(diff(seed1.old_text, seed1.new_text))
    assert md.index("## Substantive changes") < md.index("## Structural changes")
    assert "cap_reduced 12→3 months" in md
    assert "| moved+edited | 2 |" in md


def test_json_report_is_complete(seed1):
    data = json.loads(render_json(diff(seed1.old_text, seed1.new_text)))
    assert data["old_clauses"] == 70 and data["new_clauses"] == 77
    assert sum(data["counts"].values()) == len(data["records"])
    assert data["counts"]["added"] == 8


def test_cli_gen_diff_and_json(tmp_path, capsys):
    assert main(["gen", "--seed", "1", "--out", str(tmp_path)]) == 0
    capsys.readouterr()
    old, new = str(tmp_path / "old.md"), str(tmp_path / "new.md")
    assert main(["diff", old, new]) == 0
    assert "## Substantive changes" in capsys.readouterr().out
    assert main(["diff", old, new, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["counts"]["split"] == 2
    script = json.loads((tmp_path / "edit_script.json").read_text())
    assert script["seed"] == 1 and script["inserted_section"]["position"] == 4


def test_cli_bench_prints_table(capsys):
    assert main(["bench", "--seeds", "3"]) == 0
    out = _norm(capsys.readouterr().out)
    assert "Seeds 1-3" in out and "| moved | 1.000 | 1.000 | n/a | 0.000 |" in out
