"""Check the frozen Hindi PDF regression record without requiring a local upload."""

import json

import pytest

from app import fhml101_eval, hindi_passages, library, synthetic, vaani_eval


@pytest.mark.parametrize("pages", [synthetic.PAGES, synthetic.HELD_PAGES])
def test_earlier_fixtures_do_not_trigger_hindi_layout_handling(pages):
    for name, items in synthetic.source(pages)["documents"].items():
        for text in library.extract(name, vaani_eval.make_pdf(items)):
            assert not hindi_passages.multiline(text)


@pytest.mark.parametrize(
    "folder,baseline,rerun",
    [
        (synthetic.ROOT, "evidence-27", "hindi-pdf-27"),
        (synthetic.ROOT, "evidence-36", "hindi-pdf-36"),
        (fhml101_eval.ROOT, "results", "regression"),
        (fhml101_eval.ROOT, "results", "layout"),
        (fhml101_eval.ROOT, "results", "final"),
    ],
)
def test_hindi_layout_regression_records(folder, baseline, rerun):
    before, after = [
        json.loads((folder / f"{name}.json").read_bytes()) for name in (baseline, rerun)
    ]
    assert after["network"]["blocked"] == 0
    source_key = "source_sha256" if folder == fhml101_eval.ROOT else "pages_sha256"
    for key in (source_key, "questions_sha256", "model", "bge_revision", "limits"):
        assert before[key] == after[key]
    for lang in synthetic.LANGUAGES:
        rows = [row for row in after["rows"] if row["language"] == lang]
        assert after["metrics"][lang] == vaani_eval.metrics(rows)
    for old, new in zip(before["rows"], after["rows"], strict=True):
        for key in ("case", "language", "gold", "rank", "top5"):
            assert old[key] == new[key]
        if not new["gold"]:
            assert new["refusal_ok"] and not new["cited"]
        if new["citation_ok"]:
            assert new["verification"] == "passed" and set(new["cited"]) == {new["gold"]}
        if folder == synthetic.ROOT:
            assert new["citation_ok"] == old["citation_ok"] and new["language_ok"]
        if new["case"] == "F09":
            assert new["language"] == new["routed_style"]


def test_fhml101_frozen_questions_and_measured_rows():
    spec = json.loads(fhml101_eval.QUESTIONS.read_bytes())
    run = json.loads((fhml101_eval.ROOT / "results.json").read_bytes())
    assert run["questions_sha256"] == synthetic.digest(fhml101_eval.QUESTIONS)
    assert run["source_sha256"] == spec["sha256"]
    assert run["network"]["blocked"] == 0
    cases = {c["id"]: c for c in spec["cases"]}
    assert len(cases) == 12 and sum(c["gold"] is None for c in cases.values()) == 3
    for case in cases.values():
        synthetic.validate_questions(case["questions"])
        assert bool(case["expected"]) == bool(case["gold"])
    assert len(run["rows"]) == 36
    for language in synthetic.LANGUAGES:
        rows = [r for r in run["rows"] if r["language"] == language]
        assert {r["case"] for r in rows} == set(cases)
        assert vaani_eval.metrics(rows) == run["metrics"][language]
        for row in rows:
            gold = cases[row["case"]]["gold"]
            if gold:
                assert row["gold"] == f"{spec['source']}#{gold['page']}"
                assert row["rank"] == row["top5"].index(row["gold"]) + 1
                if row["citation_ok"]:
                    assert set(row["cited"]) == {row["gold"]} and not row["refused"]
            else:
                assert row["refusal_ok"] and row["refused"] and not row["cited"]
