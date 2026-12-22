"""Check the frozen Hindi PDF regression record without requiring a local upload."""

import json

from app import fhml101_eval, synthetic, vaani_eval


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
