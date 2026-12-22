"""Offline checks with synthetic Hindi snippets and stubbed Qwen responses."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from app import harness, library, local_llm
from app import hindi_passages as hp


@pytest.mark.parametrize(
    "text,style",
    [
        ("Who is the author of Dilli Ki Raat?", "English"),
        ("Dilli ki raat ka writer kaun hai?", "Hinglish"),
        ("लेखक कौन हैं?", "Hindi"),
    ],
)
def test_title_routing(text, style):
    assert harness.style(text) == style


VERSE = "नई किताब\nकविता\nनहीं रुके हम,\nचलते गए।\n— नरेश कुमार"
QUESTION = "Who is the poet of Nayi Kitaab?"


def test_signed_poem_preserves_negative_lines():
    assert hp.byline(QUESTION, VERSE) == "नरेश कुमार"
    assert hp.byline("What did they do?", VERSE) is None
    assert hp.byline("कविता में कौन चल रहा है?", VERSE) is None
    assert hp.blocks(VERSE)[-1] == "— नरेश कुमार"
    assert "नहीं" in hp.blocks(VERSE)[0]
    assert hp.byline(QUESTION, VERSE + "\n— रोहित कुमार") is None
    assert hp.requested_field(QUESTION, VERSE) == ("author", "नरेश कुमार")
    assert hp.requested_field("Who is the poet of October?", VERSE) is None


def test_extracted_name_requires_matching_transliteration_and_verification(monkeypatch):
    complete = AsyncMock(side_effect=[{"roman": "Naresh Kumar"}, {"roman": "Someone Else"}])
    monkeypatch.setattr(local_llm, "complete", complete)
    first = asyncio.run(local_llm.field_draft("English", "1", "author", "नरेश कुमार"))
    assert first[0].text == "The author is Naresh Kumar."
    assert not asyncio.run(local_llm.field_draft("English", "1", "author", "नरेश कुमार"))


def test_match_requires_hindi_text_and_a_distinctive_key():
    row = dict(text=VERSE, dense=0.42)
    assert hp.matches(QUESTION, [row]) == row
    assert hp.matches("who is it?", [row]) is None
    assert hp.matches(QUESTION, [dict(row, dense=None)]) is None
    assert hp.matches(QUESTION, [dict(row, text="Kitaab")]) is None


def test_table_values_keep_column_context():
    table = "तालिका\n1\n2\n3\nक\nख\nग\nउत्तर"
    assert hp.blocks(table) == [table]
    table = "1.\tपहला\n2.\tदूसरा\n3.\tतीसरा\n1.\tअर्थ एक।\n2.\tअर्थ दो।\n3.\tअधूरा"
    assert hp.matching_columns(table) == {
        "terms": ["पहला", "दूसरा", "तीसरा"],
        "possible_definitions": ["अर्थ एक।", "अर्थ दो।"],
    }


def test_pronoun_stays_with_exact_definition():
    text = "सितार एक वाद्य है।\nयह तारों से बजता है।"
    assert hp.with_antecedent(text, local_llm.excerpts(text)) == [text]


def test_nasal_marks_and_romanized_names():
    row = dict(text="शीर्षक\nवाद्य\nवंशी\nस्वर\nधुन", dense=0.43)
    assert hp.matches("Vanshi kaise bajate hain?", [row]) == row


def test_missing_word_or_echo_cannot_pass_as_an_answer(monkeypatch):
    table = "तालिका\n1\n2\n3\nक म ल\nअ म र\nप व न\nकमल"
    question = "पहला शब्द कौन सा है?"
    assert hp.solved_example(table) == "कमल"
    complete = AsyncMock()
    monkeypatch.setattr(local_llm, "complete", complete)
    for text in ("पहला शब्द दिया गया है।", "क्या कमल है?"):
        claim = local_llm.Claim(source="1", text=text)
        assert asyncio.run(local_llm.verify(question, [claim], {"1": table})) == "off_topic"
    complete.assert_not_called()


def test_example_is_not_an_explanation(monkeypatch):
    passage = "प्रयोग\nकवि\nशब्द\nबदलते हैं।\nलय के लिए ऐसा करते हैं।"
    q = "कवि शब्द क्यों बदलते हैं?"
    complete = AsyncMock(return_value=dict(quote_id="1", supported=True, answers_question=True))
    monkeypatch.setattr(local_llm, "complete", complete)
    claim = local_llm.Claim(text="कवि शब्द बदलते हैं।", source="1")
    assert asyncio.run(local_llm.verify(q, [claim], {"1": passage})) == "off_topic"
    complete.assert_not_called()
    claim.text = "लय के लिए ऐसा करते हैं।"
    assert asyncio.run(local_llm.verify(q, [claim], {"1": passage})) == "passed"


@pytest.mark.parametrize("supported", [True, False])
def test_roman_match_still_needs_verification(monkeypatch, supported):
    row = dict(
        id="a" * 32 + ":1:0",
        document_id="a" * 32,
        page=1,
        name="poem",
        text=VERSE,
        start=0,
        end=len(VERSE),
        dense=0.42,
        score=0.1,
        bm25=None,
    )
    monkeypatch.setattr(library, "retrieve", lambda q, doc: [row])
    complete = AsyncMock(
        side_effect=[
            {"roman": "Wrong Name"},
            dict(claims=[dict(text="The poet is Naresh Kumar.", source="1")]),
            dict(quote_id="1", supported=supported, answers_question=True),
        ]
    )
    monkeypatch.setattr(local_llm, "complete", complete)
    reply = asyncio.run(harness.run(QUESTION, limits=harness.Limits(max_regenerations=0)))
    assert complete.await_count == 3
    assert reply["refused"] is not supported
    assert reply["sources"] == ([row] if supported else [])
    assert "नरेश" not in str(reply["trace"])


def test_structured_field_excludes_wrong_titles_and_extra_claims():
    valid = "The author is Naresh Kumar."
    assert local_llm.grounded_field(QUESTION, VERSE, valid)
    assert not local_llm.grounded_field("Who is the poet of Mumbai?", VERSE, valid)
    for name in ("Kumar Naresh", "Naresh Kumar 22", "Naresh Kumar is ill", "Kumar", "Narish Kumar"):
        assert not local_llm.grounded_field(QUESTION, VERSE, f"The author is {name}.")


def test_simple_names_preserve_source_vowels(monkeypatch):
    assert hp.roman_field("कमल कुमार") == "Kamal Kumar"
    assert hp.roman_field("कविता") == "Kavita"
    assert hp.roman_field("ऋषि") is None
    complete = AsyncMock(return_value={"roman": "Narish Kumar"})
    monkeypatch.setattr(local_llm, "complete", complete)
    claims = asyncio.run(local_llm.field_draft("English", "1", "author", "नरेश कुमार"))
    assert claims[0].text == "The author is Naresh Kumar."


def test_indented_verse_keeps_raw_quote_id(monkeypatch):
    passage = "सुबह\nफूल\n\tखिलते\nहैं।\nफिर रात होती है।"
    complete = AsyncMock(
        return_value={"quote_id": "1", "supported": True, "answers_question": True}
    )
    monkeypatch.setattr(local_llm, "complete", complete)
    claim = local_llm.Claim(source="1", text="In the morning.")
    verdict = asyncio.run(local_llm.verify("When do flowers bloom?", [claim], {"1": passage}))
    assert complete.await_args.args[1]["sentences"]["1"] == "सुबह फूल खिलते हैं।"
    assert verdict == "passed"


@pytest.mark.parametrize("selection", ["0", "99", None, []])
def test_retry_cannot_render_absent_or_invalid_clauses(monkeypatch, selection):
    complete = AsyncMock(return_value={"clause": selection})
    monkeypatch.setattr(local_llm, "complete", complete)
    assert not asyncio.run(local_llm.translated_span(QUESTION, "English", "1", VERSE))
    assert complete.await_count == 1


def test_retry_requires_support_for_the_rendered_answer(monkeypatch):
    complete = AsyncMock(
        side_effect=[
            {"clause": "1"},
            {"roman_hindi": "Yeh laal hai."},
            {"quote_id": "1", "supported": False, "answers_question": True},
        ]
    )
    monkeypatch.setattr(local_llm, "complete", complete)
    passage = "स्कूल\nपरिसर\nपेड़\nहरे\nहैं।"
    question = "Ped kis rang ke hain?"
    claims = asyncio.run(local_llm.translated_span(question, "Hinglish", "1", passage))
    assert complete.await_args_list[1].args[1] == {"hindi": hp.compact(passage).rstrip("।")}
    assert asyncio.run(local_llm.verify(question, claims, {"1": passage})) == "unsupported"
