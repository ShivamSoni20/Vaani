"""Exercise the collection CLI with synthetic data confined to tmp_path."""

import csv
import sys
from collections import Counter

import pytest

from app import collect
from app.dataset import validate_file

GOLD = "supabase/synthetic#one"


@pytest.fixture
def sheet(tmp_path, monkeypatch):
    template = tmp_path / "collection-template.csv"
    template.write_bytes((collect.DATA / template.name).read_bytes())
    (tmp_path / "index").mkdir()
    (tmp_path / "index/sections.txt").write_text(f"{GOLD}\tFake\n", encoding="utf-8")
    monkeypatch.setattr(collect, "DATA", tmp_path)
    monkeypatch.setattr(collect, "SHEET", tmp_path / "master.csv")
    monkeypatch.setattr(collect, "OUTPUT", tmp_path / "questions.jsonl")
    monkeypatch.setattr(sys, "argv", ["app.collect", "--export"])
    with template.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    for i, row in enumerate(rows):
        answerable = i < 20 or 23 <= i < 33
        row.update(
            brief="Synthetic",
            en=f"EN-{i}",
            hi=f"परीक्षण, {i}",
            hinglish=f"MIX-{i}",
            en_by="FakeA",
            hi_by="FakeB",
            hinglish_by="FakeC",
            answerable=str(answerable),
            gold_section_ids=GOLD if answerable else "",
            review_notes="Fixture only",
            reviewed_by="FakeD",
        )
    return rows


def write_sheet(rows):
    with collect.SHEET.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.parametrize(
    ("index", "field", "value", "message"),
    [
        (0, "hi", " ", "I01: missing hi"),
        (0, "gold_section_ids", "supabase/synthetic#absent", "against sections.txt"),
        (0, "gold_section_ids", "", "check answerability"),
        (20, "gold_section_ids", GOLD, "check answerability"),
        (23, "split", "dev", "changed ID/split"),
    ],
)
def test_reject_invalid_sheet(sheet, capsys, index, field, value, message):
    sheet[index][field] = value
    write_sheet(sheet)
    with pytest.raises(SystemExit) as error:
        collect.main()
    assert error.value.code == 2
    output = capsys.readouterr()
    assert message in output.out + output.err
    assert not collect.OUTPUT.exists()


def test_missing_row(sheet, capsys):
    write_sheet(sheet[:-1])
    with pytest.raises(SystemExit):
        collect.main()
    assert "I35: missing row" in capsys.readouterr().out
    assert not collect.OUTPUT.exists()


def test_wrong_split_counts_even_when_global_totals_match(sheet, capsys):
    sheet[0].update(answerable="false", gold_section_ids="")
    sheet[-1].update(answerable="true", gold_section_ids=GOLD)
    write_sheet(sheet)
    with pytest.raises(SystemExit):
        collect.main()
    output = capsys.readouterr()
    assert "dev answerable: 19/20" in output.out
    assert "test answerable: 11/10" in output.out
    assert "split counts incorrect" in output.err
    assert not collect.OUTPUT.exists()


def test_review_then_export(sheet, monkeypatch):
    write_sheet(sheet)
    monkeypatch.setattr(sys, "argv", ["app.collect"])
    collect.main()
    assert not collect.OUTPUT.exists()
    draft = collect.SHEET.with_name("review.jsonl").read_bytes()
    monkeypatch.setattr(sys, "argv", ["app.collect", "--export"])
    collect.main()
    assert collect.OUTPUT.read_bytes() == draft
    report = validate_file(collect.OUTPUT)
    assert not report.errors and not report.warnings
    records = [item.record for item in report.records]
    assert len(records) == 105 and report.intent_count == 35
    assert Counter(r.split for r in records) == {"dev": 69, "test": 36}
    assert Counter(r.style for r in records) == {"en": 35, "hi": 35, "hinglish": 35}
    assert (records[1].text, records[1].written_by) == ("परीक्षण, 0", "FakeB")
    assert all(r.gold_section_ids == ([GOLD] if r.answerable else []) for r in records)


def test_refuses_overwrite(sheet, capsys):
    write_sheet(sheet)
    collect.OUTPUT.write_bytes(b"existing fixture")
    with pytest.raises(SystemExit) as error:
        collect.main()
    assert error.value.code == 2
    assert "questions.jsonl" in capsys.readouterr().err
    assert collect.OUTPUT.read_bytes() == b"existing fixture"
