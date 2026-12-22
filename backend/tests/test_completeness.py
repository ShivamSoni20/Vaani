"""Synthetic checks for verified answers and required-fact reporting."""

from app import vaani_eval
from app.answer_units import render_fragment
from app.completeness import score
from app.local_llm import hinglish_ok


def test_required_facts_and_refusals():
    assert score("S04", "१४ दिन")
    assert not score("S04", "१४")
    assert not score("S04", "14 days", refused=True)
    assert score("F05", "लय और सौंदर्य")
    assert not score("F05", "लय")
    assert score("unsupported", "anything") is None
    assert not score("H03", "Fourteen packets")
    assert not score("F08", "Bankim Chandra")
    assert score("F09", "Makhanlal Chaturvedi")
    assert score("H07", "Science Building")
    assert not score("S02", "90 days")
    assert score("S02", "90 minat")
    assert not score("F06", "It is played by blowing air.")
    assert score("N09", "१८ अक्टूबर")
    assert score("N09", "October 18th")
    assert not score("N09", "18 November")


def test_hinglish_patterns():
    assert hinglish_ok("48 ghante hain.")
    assert not hinglish_ok("48 hours hain.")
    assert not hinglish_ok("The period is two days.")
    assert not hinglish_ok("48 घंटे hain.")


def test_short_hindi_derived_answers_get_roman_frame():
    assert render_fragment("aakash", "Hinglish", "आकाश") == "Iska jawab hai “aakash”."
    assert render_fragment("3", "Hinglish", "तीन") == "Iska jawab hai “3”."
    assert render_fragment("48 hours", "Hinglish", "48 hours") == "48 ghante"
    assert render_fragment("aakash", "Hindi", "आकाश") == "aakash"
    for phrase in ("dya sikhaya", "naresh kumar", "3", "aakash"):
        assert hinglish_ok(render_fragment(phrase, "Hinglish", "उत्तर"))


def test_counts_keep_citation_fact_and_refusal_denominators_separate():
    base = dict(
        gold="synthetic.pdf#1",
        rank=1,
        citation_ok=True,
        refused=False,
        refusal_ok=False,
        elapsed_ms=10,
        retrieval_ms=1,
    )
    rows = [
        dict(base, completeness_ok=True),
        dict(base, completeness_ok=False),
        dict(base, refused=True, citation_ok=False, completeness_ok=False),
        dict(
            base, gold=None, refused=True, citation_ok=False, refusal_ok=True, completeness_ok=None
        ),
    ]
    result = vaani_eval.metrics(rows)
    assert result["correct_citations"] == 2
    assert result["completeness_passes"] == 1
    assert result["completeness_total"] == 3
    assert result["correct_refusals"] == 1
