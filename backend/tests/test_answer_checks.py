"""Synthetic examples for multilingual source checks, no model downloads."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from app import harness, hindi_passages
from app import local_llm as llm


def verify(question, answer, passage):
    claim = llm.Claim(text=answer, source="1")
    return asyncio.run(llm.verify(question, [claim], {"1": passage}))


def test_check_direction_on_the_cited_sentence(monkeypatch):
    judge = AsyncMock(return_value=dict(quote="Walk north.", supported=True, answers_question=True))
    monkeypatch.setattr(llm, "complete", judge)
    passage = "Walk north. Do not walk south."
    assert verify("किधर चलूँ?", "पश्चिम की ओर चलें।", passage) == "unsupported_direction"
    judge.assert_not_awaited()
    assert verify("किधर चलूँ?", "उत्तर की ओर चलें।", passage) == "passed"
    assert judge.await_args.args[1]["sentences"] == ["Walk north."]


def test_count_words_are_local_and_not_substrings(monkeypatch):
    quote = "Members get three visits."
    judge = AsyncMock(return_value=dict(quote=quote, supported=True, answers_question=True))
    monkeypatch.setattr(llm, "complete", judge)
    assert llm.count_values("Twenty-four or one hundred, not someone.") == set()
    assert verify("कितने दौरे?", "४ दौरे।", quote) == "unsupported_number"
    assert verify("कितने दौरे?", "३ दौरे।", quote) == "passed"
    assert verify("What is the charge?", "Pay 3.", quote) == "unsupported_number"
    judge.assert_awaited_once()


def test_quantity_retry_remains_optional_and_uses_only_evidence(monkeypatch):
    model = AsyncMock(return_value={"claims": []})
    monkeypatch.setattr(llm, "complete", model)
    result = asyncio.run(
        llm.generate(
            "Trip pe kitne bags?", "Hinglish", {"1": "Carry four bags."}, True, retry_echo=True
        )
    )
    assert result == []
    claim_schema = model.await_args.args[2]["properties"]["claims"]["items"]
    assert claim_schema["properties"]["text"]["enum"] == ["Trip par 4 bags."]


@pytest.mark.parametrize("question", ["Who runs it?", "कौन चलाता है?", "Kaun chalata hai?"])
def test_timetable_cannot_identify_a_person(monkeypatch, question):
    quote = "अभ्यास हर सोमवार होता है।"
    judge = AsyncMock(return_value=dict(quote=quote, supported=True, answers_question=True))
    monkeypatch.setattr(llm, "complete", judge)
    assert verify(question, quote, quote) == "off_topic"
    assert verify(question, "The team runs it.", quote) == "off_topic"
    assert asyncio.run(llm.supporting_sentence(question, quote)) is None
    assert not llm.schedule_for_person("कौन सा दिन है?", quote)
    assert not llm.schedule_for_person("स्कूल कौन जाता है?", "अजय स्कूल जाता है।")
    assert llm.schedule_for_person("Who sings?", "Practice is held every Friday.")
    assert not llm.schedule_for_person(question, "It is held every Monday by a curator.")


def test_copied_statement_without_auxiliary():
    assert llm.copied_english("Children join the queue.", "First. Children join the queue.")
    assert not llm.copied_english("The Library", "The Library")
    assert not llm.copied_english("Bacche queue mein hain.", "Children join the queue.")


def grade_state(text):
    return dict(
        rows=[dict(text=text, id="fixture", start=0, dense=0.38)],
        queries=["Class kis din hai?"],
        resolved="Class kis din hai?",
        tool="search_documents",
        comparison=None,
        limits=harness.Limits(),
        trace={"style": "Hinglish", "spans": [{}]},
    )


@pytest.mark.parametrize("selection", ["0", "3", 1, None])
def test_cross_script_grade_fails_closed(monkeypatch, selection):
    model = AsyncMock(return_value={"sentence": selection})
    monkeypatch.setattr(llm, "complete", model)
    state = grade_state("कक्ष में प्रवेश करें।")
    assert not asyncio.run(harness.grade(state))["evidence"]
    model.assert_awaited_once()


def test_short_hindi_retry_keeps_source_and_rechecks(monkeypatch):
    text = "कक्षा हर शुक्रवार को सुबह होती है।"
    model = AsyncMock(side_effect=[{"sentence": "1"}, dict(quote=text, supported=False)])
    monkeypatch.setattr(llm, "complete", model)
    state = grade_state(text)
    state.update(asyncio.run(harness.grade(state)))
    state["trace"]["regenerations"] = 0
    state["claims"] = []
    state.update(asyncio.run(harness.generate(state)))
    assert "shukravar" in state["claims"][0].text.lower()
    assert state["claims"][0].source == "1"
    asyncio.run(harness.verify(state))
    assert state["trace"]["verification"] == "unsupported"
    assert hindi_passages.roman_sentence("समय १५ मिनट है।") == "Samay 15 minat hai."
    assert hindi_passages.roman_sentence("ऋतु") is None


def test_count_question_recovers_context(monkeypatch):
    state = grade_state("Each child gets six tokens. Children wait here.")
    state["resolved"] = "How many tokens?"
    match = AsyncMock(return_value=(state["rows"][0], "Children wait here."))
    monkeypatch.setattr(harness, "focused_match", match)
    result = asyncio.run(harness.grade(state))
    assert result["focus"] is None
    assert "six tokens" in result["evidence"]["1"]
