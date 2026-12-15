"""Metric and split-gate fixtures are synthetic and are never study data."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.evaluate import EvaluationError, evaluate

STYLES = ("en", "hi", "hinglish")
GOLD = "supabase/auth/passwords#reset-password"


def _write_dataset(path, *, split="dev", intents=("intent-1",)):
    lines = []
    for intent_id in intents:
        for style in STYLES:
            lines.append(
                {
                    "query_id": f"{intent_id}-{style}",
                    "intent_id": intent_id,
                    "style": style,
                    "text": f"SYNTHETIC TEST FIXTURE {intent_id} {style}",
                    "split": split,
                    "answerable": True,
                    "gold_section_ids": [GOLD],
                    "written_by": "SYNTHETIC-TEST-FIXTURE-NOT-REAL",
                }
            )
    path.write_text("".join(json.dumps(item) + "\n" for item in lines), encoding="utf-8")
    return path


def test_metrics_parity_and_problem_code_by_hand(tmp_path) -> None:
    dataset = _write_dataset(tmp_path / "synthetic.jsonl", intents=("intent-1", "intent-2"))
    ranking = {
        "SYNTHETIC TEST FIXTURE intent-1 en": [GOLD],
        "SYNTHETIC TEST FIXTURE intent-1 hi": ["supabase/other/page#other"],
        "SYNTHETIC TEST FIXTURE intent-1 hinglish": ["supabase/other/page#other", GOLD],
        "SYNTHETIC TEST FIXTURE intent-2 en": ["supabase/other/page#other"],
        "SYNTHETIC TEST FIXTURE intent-2 hi": [GOLD],
        "SYNTHETIC TEST FIXTURE intent-2 hinglish": ["supabase/other/page#other"],
    }

    summary, output_dir = evaluate(
        dataset,
        method="dense",
        retrieve=lambda query, **_kwargs: [
            SimpleNamespace(section_id=section_id) for section_id in ranking[query]
        ],
        results_root=tmp_path / "results",
        now=datetime(2026, 12, 15, tzinfo=UTC),
    )

    assert summary["metrics"]["en"]["recall_at_1"] == {
        "hits": 1,
        "total": 2,
        "percentage": 50.0,
    }
    assert summary["metrics"]["en"]["recall_at_5"]["hits"] == 1
    assert summary["metrics"]["en"]["mrr"]["reciprocal_rank_sum"] == 1.0
    assert summary["metrics"]["en"]["mrr"]["mean"] == 0.5
    assert summary["parity_failures"] == [{"intent_id": "intent-1", "missed_styles": ["hi"]}]
    assert summary["queries"][1]["problem_code"] == "R2"
    assert summary["queries"][1]["problem_code_source"] == "mechanical"
    assert summary["metrics"]["overall"]["answer_pass_rate"]["status"] == "not_implemented"
    assert (output_dir / "summary.json").is_file()
    assert (output_dir / "summary.md").is_file()


def test_test_split_requires_explicit_flag_and_is_single_run(tmp_path) -> None:
    dataset = _write_dataset(tmp_path / "synthetic-test.jsonl", split="test")
    results_root = tmp_path / "results"

    def retrieve(_query, **_kwargs):
        return [SimpleNamespace(section_id=GOLD)]

    with pytest.raises(EvaluationError, match="requires --i-understand-hidden-test"):
        evaluate(dataset, split="test", retrieve=retrieve, results_root=results_root)

    evaluate(
        dataset,
        split="test",
        i_understand_hidden_test=True,
        retrieve=retrieve,
        results_root=results_root,
        now=datetime(2026, 12, 15, tzinfo=UTC),
    )
    with pytest.raises(EvaluationError, match="already has a results file"):
        evaluate(
            dataset,
            split="test",
            i_understand_hidden_test=True,
            retrieve=retrieve,
            results_root=results_root,
            now=datetime(2026, 12, 16, tzinfo=UTC),
        )


def test_invalid_dataset_refuses_to_retrieve(tmp_path) -> None:
    path = tmp_path / "invalid.jsonl"
    path.write_text('{"not":"a query"}\n', encoding="utf-8")

    with pytest.raises(EvaluationError, match="invalid dataset"):
        evaluate(
            path,
            retrieve=lambda *_args, **_kwargs: pytest.fail("invalid data must not be searched"),
            results_root=tmp_path / "results",
        )
