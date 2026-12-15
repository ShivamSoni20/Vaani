"""Tests for the TriQuery JSONL dataset validator."""

from __future__ import annotations

import json
from pathlib import Path

from app.dataset import TEMPLATE_AUTHOR, validate_file

STYLES = ("en", "hi", "hinglish")


def _records(
    *,
    intent_id: str = "fixture-intent",
    split: str = "dev",
    answerable: bool = True,
) -> list[dict[str, object]]:
    gold_ids = ["supabase/fixture/path#fixture-heading"] if answerable else []
    return [
        {
            "query_id": f"{intent_id}-{style}",
            "intent_id": intent_id,
            "style": style,
            "text": f"fixture text for {style}",
            "split": split,
            "answerable": answerable,
            "gold_section_ids": gold_ids,
            "written_by": "TEST-FIXTURE",
        }
        for style in STYLES
    ]


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> Path:
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )
    return path


def test_valid_mini_dataset_passes_with_size_warnings(tmp_path: Path) -> None:
    report = validate_file(_write_jsonl(tmp_path / "valid.jsonl", _records()))

    assert report.is_valid
    assert report.warnings


def test_duplicate_query_id_fails(tmp_path: Path) -> None:
    records = _records()
    records[1]["query_id"] = records[0]["query_id"]

    report = validate_file(_write_jsonl(tmp_path / "duplicate.jsonl", records))

    assert any("duplicate query_id" in error for error in report.errors)


def test_intent_split_across_dev_and_test_fails(tmp_path: Path) -> None:
    records = _records()
    records[2]["split"] = "test"

    report = validate_file(_write_jsonl(tmp_path / "split.jsonl", records))

    assert any("span multiple splits" in error for error in report.errors)


def test_missing_style_fails(tmp_path: Path) -> None:
    records = _records()[:2]

    report = validate_file(_write_jsonl(tmp_path / "missing.jsonl", records))

    assert any("missing styles: hinglish" in error for error in report.errors)


def test_unanswerable_with_gold_ids_fails(tmp_path: Path) -> None:
    records = _records(answerable=False)
    records[0]["gold_section_ids"] = ["supabase/fixture/path#fixture-heading"]

    report = validate_file(_write_jsonl(tmp_path / "unanswerable.jsonl", records))

    assert any(
        "unanswerable records must have an empty gold_section_ids array" in error
        for error in report.errors
    )


def test_template_file_is_rejected() -> None:
    template = Path(__file__).resolve().parents[2] / "data" / "questions.template.jsonl"

    report = validate_file(template)

    assert not report.is_valid
    assert any(TEMPLATE_AUTHOR in error for error in report.errors)

