"""Synthetic fixtures only. Never start or download a model."""

import asyncio
import json
import re
import time

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from langsmith.utils import tracing_is_enabled
from pydantic import ValidationError

from app import harness, library, local_llm, vaani
from app.answer_units import render_units

DOC = "a" * 32
ROW = dict(
    id=f"{DOC}:1:0",
    document_id=DOC,
    page=1,
    start=0,
    end=len("Private amount 42."),
    text="Private amount 42.",
    name="secret",
    dense=0.8,
    bm25=1.2,
    score=0.03,
)
CLAIM = {"source": "1", "text": "The amount is 42."}
OK = {"answers_question": True, "supported": True, "quote": "Private amount 42."}


def simulate(monkeypatch, outputs, rows=None):
    calls = []
    pending = iter(outputs)

    async def fake(system, data, schema):
        assert not tracing_is_enabled()
        calls.append(data)
        return next(pending)

    monkeypatch.setattr(local_llm, "complete", fake)
    monkeypatch.setattr(library, "retrieve", lambda q, d: [ROW] if rows is None else rows)
    return calls


def run(**limits):
    return asyncio.run(harness.run("sensitive question", limits=harness.Limits(**limits)))


def test_sentence_focus_preserves_full_evidence_and_original_citation(monkeypatch):
    title = "Visitor Guide\nOpening times\n"
    sentence = "The museum opens at 9 AM."
    other = "The shop opens at\n10 AM."
    passage = title + sentence + " " + other
    best = dict(ROW, dense=0.49, text=passage, end=len(passage))
    weaker = dict(ROW, dense=0.40, id=f"{DOC}:2:0", page=2)
    question = "संग्रहालय कब खुलता है?"
    answer = "संग्रहालय 9 AM पर खुलता है।"
    calls = simulate(
        monkeypatch,
        [{"claims": [dict(CLAIM, text=answer)]}, dict(OK, quote=title + sentence)],
        [weaker, best],
    )

    def embed(texts):
        assert texts == [question, sentence, other]
        return [[1, 0], [0.6, 0.8], [0, 1]]

    monkeypatch.setattr(library, "embed", embed)
    reply = asyncio.run(harness.run(question))
    assert reply["answer"] == answer and reply["sources"] == [best]
    assert calls[0]["evidence"] == {"1": "The museum opens at [9 AM]."}
    assert calls[1]["sentences"] == [title + sentence]
    trace = reply["trace"]
    assert [hit["chunk_id"] for hit in trace["spans"][1]["hits"]] == [weaker["id"], best["id"]]
    assert trace["spans"][2]["sentence_dense"] == 0.6
    assert trace["spans"][2]["evidence_ids"] == [best["id"]]
    assert "museum" not in json.dumps(trace)


@pytest.mark.parametrize("scores", [[0.49, 0.47], [0.44], [None]])
def test_weak_or_ambiguous_chunks_do_not_get_a_second_chance(monkeypatch, scores):
    rows = [dict(ROW, dense=score, text="A full sentence here.", end=21) for score in scores]
    monkeypatch.setattr(library, "embed", lambda _: pytest.fail("unexpected embedding"))
    calls = simulate(monkeypatch, [], rows)
    assert run()["refused"] and not calls


def test_sentence_must_meet_configured_threshold(monkeypatch):
    text = "A full sentence here."
    calls = simulate(monkeypatch, [], [dict(ROW, dense=0.57, text=text, end=len(text))])
    monkeypatch.setattr(library, "embed", lambda _: [[1, 0], [0.6, 0.8]])
    reply = run(min_cosine=0.61)
    assert reply["refused"] and not calls and not reply["sources"]
    assert reply["trace"]["spans"][2]["sentence_dense"] == 0.6


def test_sentence_focus_does_not_strip_conditions_or_cut_incomplete_sentences():
    text = "Do not\nSend mail after closing. More information is available"
    assert harness.sentence_candidates(text, 0) == ["Do not\nSend mail after closing."]
    assert harness.sentence_candidates(text, 700) == []


@pytest.mark.parametrize(
    "query,expected",
    [
        ("Kitne din pehle?", "Hinglish"),
        ("Kaise aur kab?", "Hinglish"),
        ("Kaisi dikhti thi?", "Hinglish"),
        ("Where is the kitnet directory?", "English"),
        ("कितने दिन पहले?", "Hindi"),
    ],
)
def test_question_style_inflections(query, expected):
    assert harness.style(query) == expected


def test_roman_hindi_draft_for_devanagari_source(monkeypatch):
    question = "Kitne din tak wait karu?"
    quote = "आवेदन के बाद 2 दिन प्रतीक्षा करें।"
    text = "Application ke baad 2 din rukna hai."
    source = dict(ROW, text=quote, end=len(quote))
    calls = simulate(
        monkeypatch,
        [
            {"claims": [dict(CLAIM, text=quote)]},
            {"claims": [dict(CLAIM, text=text)]},
            dict(OK, quote=quote),
        ],
        [source],
    )
    result = asyncio.run(harness.run(question))
    assert result["trace"]["regenerations"] == 1
    assert calls[-1]["sentences"] == [quote] and calls[-1]["claim"] == text
    assert result["style"] == "Hinglish" and result["answer"] == text
    assert result["sources"][0]["text"] == quote


def test_multiple_english_quotes_still_require_literal_support(monkeypatch):
    first, second = "Request a new pass at reception.", "Bring your old pass."
    paragraph = first + " " + second
    source = dict(ROW, text=paragraph, end=len(paragraph))
    draft = {"claims": [dict(CLAIM, text="Pass replace karne ki fees hai.")]}
    decision = {"quote": first, "supported": False, "answers_question": False}
    calls = simulate(monkeypatch, [draft, decision, draft, decision], [source])
    result = asyncio.run(harness.run("Pass replacement ka charge kitna hai?"))
    assert calls[1]["sentences"] == calls[3]["sentences"] == [first, second]
    assert result["refused"] and not result["sources"]


def test_hinglish_retries_a_verified_english_sentence_and_verifies_again(monkeypatch):
    quote = "Visitors must leave by 9 PM."
    source = dict(ROW, text=quote, end=len(quote))
    first = {"claims": [dict(CLAIM, text=quote)]}
    second = {"claims": [dict(CLAIM, text="Visitors ko 9 PM tak nikalna hai.")]}
    accepted = dict(OK, quote=quote)
    calls = simulate(monkeypatch, [first, accepted, second, accepted], [source])
    reply = asyncio.run(harness.run("Kab tak nikalna hai?"))
    assert reply["trace"]["regenerations"] == 1
    assert reply["answer"] == calls[3]["claim"] == second["claims"][0]["text"]
    assert calls[1]["sentences"] == calls[3]["sentences"] == [quote]
    assert reply["sources"] == [source]
    assert not local_llm.copied_english("48 hours", "This shop is open for 48 hours.")


def test_roman_script_constraint_keeps_symbols_and_source_key(monkeypatch):
    async def inspect(system, data, schema):
        fields = schema["properties"]["claims"]["items"]["properties"]
        pattern = fields["text"]["pattern"]
        assert re.fullmatch(pattern, "Fees ₹1,500 hai. 5:30 PM tak 20% off.")
        assert not re.fullmatch(pattern, "समय 5 PM है।")
        assert fields["source"]["enum"] == ["2"]
        return {"claims": []}

    monkeypatch.setattr(local_llm, "complete", inspect)
    assert not asyncio.run(local_llm.generate("Fees kitni hai?", "Hinglish", {"2": "शुल्क"}, False))


@pytest.mark.parametrize(
    "selected,supported,relevant,expected",
    [
        ("1", True, True, "passed"),
        ("2", True, True, "polarity_mismatch"),
        ("3", True, True, "invalid_quote"),
        ("1", False, True, "unsupported"),
        ("1", True, False, "off_topic"),
    ],
)
def test_numbered_excerpts_require_original_quote_and_both_decisions(
    monkeypatch, selected, supported, relevant, expected
):
    first, second = "संग्रहालय सोमवार को खुलेगा।", "दुकान नहीं खुलेगी।"
    text = f"{first} {second}"
    draft = {"claims": [dict(CLAIM, text="The museum opens on Monday.")]}
    decision = dict(quote_id=selected, supported=supported, answers_question=relevant)
    calls = simulate(monkeypatch, [draft, decision], [dict(ROW, text=text, end=len(text))])
    reply = run(max_regenerations=0)
    assert calls[1]["sentences"] == {"1": first, "2": second}
    assert reply["trace"]["verification"] == expected
    if expected == "passed":
        assert reply["sources"][0]["text"] == text
    else:
        assert reply["refused"] and not reply["sources"]


@pytest.mark.parametrize(
    "question,original,expected",
    [
        pytest.param("कितने दिन?", "14 days", "14 दिन", id="S04-Hindi"),
        pytest.param("Kitni der pehle?", "48 hours", "48 ghante", id="S06-Hinglish"),
    ],
)
def test_localize_units_only_after_verification(monkeypatch, question, original, expected):
    claim = dict(CLAIM, text=original)
    source = dict(ROW, text=original, end=len(original))
    calls = simulate(monkeypatch, [{"claims": [claim]}, dict(OK, quote=original)], [source])
    result = asyncio.run(harness.run(question))
    assert calls[1]["claim"] == original
    assert result["answer"] == expected
    assert result["sources"][0]["text"] == original
    assert result["trace"]["verification"] == "passed"


@pytest.mark.parametrize(
    "language,original,expected",
    [
        ("Hindi", "१४ days या १ hour", "१४ दिन या १ घंटा"),
        ("Hinglish", "1 hour aur 30 minutes", "1 ghanta aur 30 minat"),
        ("Hindi", "1.5 hours में 2,000 rupees", "1.5 घंटे में 2,000 रुपये"),
        ("Hinglish", "3 weeks aur 5 din", "3 hafte aur 5 din"),
        ("English", "14 days, 48 hours", "14 days, 48 hours"),
        ("Hindi", "5 PM, 50 MiB, 90%, 4 दिन", "5 PM, 50 MiB, 90%, 4 दिन"),
        ("Hinglish", "A14 days, 12 daydreams", "A14 days, 12 daydreams"),
    ],
)
def test_render_units(language, original, expected):
    assert render_units(original, language) == expected
    assert render_units(expected, language) == expected


def test_success_trace_private(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    simulate(monkeypatch, [{"claims": [CLAIM]}, OK])
    reply = run()
    trace = reply["trace"]
    assert reply["answer"] == CLAIM["text"] and reply["sources"] == [ROW]
    assert trace["verification"] == "passed" and trace["outcome"] == "answered"
    assert [s["node"] for s in trace["spans"]] == [
        "router",
        "retrieve",
        "grade",
        "generate",
        "verify",
        "answer",
        "memory_update",
    ]
    assert trace["spans"][1]["hits"] == [
        dict(chunk_id=ROW["id"], bm25=1.2, dense=0.8, rrf=0.03, rerank=None, eligible=True)
    ]
    assert all(s["elapsed_ms"] >= 0 for s in trace["spans"])
    for private in ("secret", "Private amount", "sensitive question", CLAIM["text"]):
        assert private not in json.dumps(trace)


def test_rewrites_bounded(monkeypatch):
    calls = simulate(monkeypatch, [{"query": "first"}, {"query": "second"}], [dict(ROW, dense=0.2)])
    reply = run(max_rewrites=2)
    assert reply["refused"] and not reply["sources"]
    assert len(calls) == reply["trace"]["rewrites"] == 2
    assert sum(s["node"] == "retrieve" for s in reply["trace"]["spans"]) == 3
    assert reply["trace"]["verification"] == "not_run"


def test_rewrite_preserves_scope_and_original_question(monkeypatch):
    claim = dict(CLAIM, text="Amount 42 hai.")
    calls = simulate(monkeypatch, [{"query": "better"}, {"claims": [claim]}, OK])
    seen = []

    def retrieve(q, doc):
        seen.append((q, doc))
        return [dict(ROW, dense=0.8 if q == "better" else 0.1)]

    monkeypatch.setattr(library, "retrieve", retrieve)
    reply = asyncio.run(harness.run("kab hai", DOC, harness.Limits(max_rewrites=2)))
    assert seen == [("kab hai", DOC), ("better", DOC)]
    assert all(c["question"] == "kab hai" for c in calls)
    assert reply["style"] == "Hinglish" and not reply["refused"]


@pytest.mark.parametrize("response", [{}, {"query": "sensitive question"}])
def test_bad_rewrite_stops(monkeypatch, response):
    calls = simulate(monkeypatch, [response], [dict(ROW, dense=0.2)])
    assert run(max_rewrites=2)["refused"]
    assert len(calls) == 1


@pytest.mark.parametrize(
    "draft,verdict",
    [
        ({}, "no_claims"),
        ({"claims": []}, "no_claims"),
        ({"claims": [{"text": "Unsupported"}]}, "no_claims"),
        ({"claims": [dict(CLAIM, source="9")]}, "invalid_citation"),
    ],
)
def test_bad_source_regenerate_once(monkeypatch, draft, verdict):
    calls = simulate(monkeypatch, [draft, draft])
    result = run()
    assert result["refused"] and not result["sources"]
    assert len(calls) == 2 and result["trace"]["regenerations"] == 1
    assert result["trace"]["verification"] == verdict


def test_retry_fixes_unsupported_second_claim(monkeypatch):
    simulate(
        monkeypatch,
        [
            {"claims": [CLAIM, dict(CLAIM, text="It is red.")]},
            OK,
            {"supported": False, "quote": ""},
            {"claims": [CLAIM]},
            OK,
        ],
    )
    result = run()
    assert not result["refused"] and result["answer"] == CLAIM["text"]
    assert [s["verification"] for s in result["trace"]["spans"] if "verification" in s] == [
        "unsupported",
        "passed",
    ]


@pytest.mark.parametrize(
    "claim,decision,reason",
    [
        (CLAIM, dict(OK, quote="fabricated"), "invalid_quote"),
        (dict(CLAIM, text="The amount is 142."), OK, "unsupported_number"),
        (dict(CLAIM, text="The amount is not 42."), OK, "polarity_mismatch"),
        (CLAIM, dict(OK, supported="yes"), "unsupported"),
    ],
)
def test_verification_fails_closed(monkeypatch, claim, decision, reason):
    simulate(monkeypatch, [{"claims": [claim]}, decision])
    result = run(max_regenerations=0)
    assert result["refused"] and not result["sources"]
    assert result["trace"]["verification"] == reason


def test_wrong_unit_rejected_even_if_model_agrees(monkeypatch):
    quote = "Size limit is 50 MiB."
    simulate(
        monkeypatch,
        [
            {"claims": [dict(CLAIM, text="Size limit is 50 GiB.")]},
            dict(OK, quote=quote),
        ],
        [dict(ROW, text=quote, end=len(quote))],
    )
    result = run(max_regenerations=0)
    assert result["refused"] and result["trace"]["verification"] == "unsupported_number"


@pytest.mark.parametrize("clock", ["7 PM", "7:00 pm", "७ P.M."])
def test_clock_claim_filters_out_a_lexical_distractor(monkeypatch, clock):
    quote = "All deliveries must arrive by 7 PM."
    text = quote + " Bring identification when making a delivery at 7 AM."
    draft = dict(CLAIM, text=f"The deadline is {clock}.")
    calls = simulate(
        monkeypatch,
        [{"claims": [draft]}, dict(OK, quote=quote)],
        [dict(ROW, text=text, end=len(text))],
    )
    result = asyncio.run(harness.run("What time is the delivery deadline?"))
    assert calls[1]["sentences"] == [quote]
    assert result["answer"] == draft["text"] and not result["refused"]


def test_copy_clock_without_altering_verification_source(monkeypatch):
    quote = "The workshop starts at 9:15 AM."
    draft = dict(CLAIM, text="कार्यशाला [9:15 AM] पर शुरू होती है।")
    calls = simulate(
        monkeypatch,
        [{"claims": [draft]}, dict(OK, quote=quote)],
        [dict(ROW, text=quote, end=len(quote))],
    )
    reply = asyncio.run(harness.run("कार्यशाला कितने बजे शुरू होगी?"))
    assert calls[0]["evidence"]["1"] == "The workshop starts at [9:15 AM]."
    assert calls[1]["sentences"] == [quote]
    assert reply["answer"] == "कार्यशाला 9:15 AM पर शुरू होती है।"
    assert reply["sources"][0]["text"] == quote
    full = {"1": "8 PM " * 518}
    assert local_llm.mark_times(full) == full


def test_echoed_question_is_not_an_answer(monkeypatch):
    draft = {"claims": [dict(CLAIM, text="Sensitive question?")]}
    calls = simulate(monkeypatch, [draft, draft])
    reply = run()
    assert len(calls) == 2 and reply["refused"] and not reply["sources"]
    assert reply["trace"]["verification"] == "off_topic"


@pytest.mark.parametrize(
    "question,statement",
    [
        ("How many tickets?", "___ tickets."),
        ("कितनी सीटें हैं?", "___ सीटें हैं."),
        ("Kitna hai?", "___ hai."),
        ("Kya hai?", None),
        ("Kitne din aur kitne ghante?", None),
    ],
)
def test_quantity_retry_requires_one_unknown(question, statement):
    assert local_llm.quantity_statement(question) == statement


@pytest.mark.parametrize(
    "second,verdict",
    [
        ("Pass 7 din tak valid hai.", "passed"),
        ("Pass ___ din tak valid hai.", "no_claims"),
        ("Pass valid hai.", "no_claims"),
        ("Pass 8 din tak valid hai.", "unsupported_number"),
        ("Ticket 7 din tak valid hai.", "off_topic"),
    ],
)
def test_echo_retry_is_bounded_and_still_requires_support(monkeypatch, second, verdict):
    question = "Pass kitne din tak valid hai?"
    quote = "The pass is valid for 7 days."
    row = dict(ROW, text=quote, end=len(quote))
    calls = simulate(
        monkeypatch,
        [
            {"claims": [dict(CLAIM, text=question)]},
            {"claims": [dict(CLAIM, text=second)]},
            dict(OK, quote=quote, answers_question=verdict == "passed"),
        ],
        [row],
    )
    reply = asyncio.run(harness.run(question))
    assert "statement" not in calls[0]
    assert calls[1] == {**calls[0], "statement": "Pass ___ din tak valid hai."}
    assert reply["trace"]["regenerations"] == 1
    assert reply["trace"]["verification"] == verdict
    if verdict in {"passed", "off_topic"}:
        assert calls[2] == dict(sentences=[quote], question=question, claim=second)
    else:
        assert len(calls) == 2
    if verdict == "passed":
        assert reply["answer"] == second and reply["sources"] == [row]
    else:
        assert reply["refused"] and not reply["sources"]


@pytest.mark.parametrize("changed", ["7 AM", "7:30 PM", "7", "7 days"])
def test_clock_mismatch_rejected_before_verification(monkeypatch, changed):
    text = "The deadline is 7 PM."
    calls = simulate(
        monkeypatch,
        [{"claims": [dict(CLAIM, text=f"The deadline is {changed}.")]}],
        [dict(ROW, text=text, end=len(text))],
    )
    result = run(max_regenerations=0)
    assert len(calls) == 1
    assert result["refused"] and result["trace"]["verification"] == "unsupported_number"


@pytest.mark.parametrize(
    "relevance", [{}, {"answers_question": False}, {"answers_question": "yes"}]
)
def test_true_but_irrelevant_fact_cannot_answer_another_question(monkeypatch, relevance):
    quote = "The baggage allowance is 23 kg per passenger."
    decision = {"quote": quote, "supported": True, **relevance}
    draft = {"claims": [dict(CLAIM, text=quote)]}
    simulate(
        monkeypatch,
        [draft, decision, draft, decision],
        [dict(ROW, text=quote, end=len(quote))],
    )
    result = asyncio.run(harness.run("Parcel ka weight limit kitna hai?"))
    assert result["trace"]["verification"] == "off_topic"
    assert result["trace"]["regenerations"] == 1
    assert result["refused"] and result["sources"] == []


@pytest.mark.parametrize(
    "options",
    [
        {"max_rewrites": 3},
        {"max_regenerations": 2},
        {"model_seconds": 0},
        {"retrieve_seconds": -1},
        {"run_seconds": float("inf")},
    ],
)
def test_invalid_limits(options):
    with pytest.raises(ValidationError):
        harness.Limits(**options)


@pytest.mark.parametrize("deadline", ["retrieve_seconds", "model_seconds", "run_seconds"])
def test_deadlines_fail_closed(monkeypatch, deadline):
    def retrieve(q, doc):
        if deadline == "retrieve_seconds":
            time.sleep(0.08)
        return [ROW]

    async def slow(*args):
        await asyncio.sleep(1)

    monkeypatch.setattr(library, "retrieve", retrieve)
    monkeypatch.setattr(local_llm, "complete", slow)
    trace = {}
    limits = harness.Limits(**{deadline: 0.02})
    with pytest.raises(HTTPException) as exc:
        asyncio.run(harness.run("test", limits=limits, trace=trace))
    assert exc.value.status_code == 504
    assert trace["outcome"] == "timeout" and trace["elapsed_ms"] > 0


def test_http_error_trace(monkeypatch):
    def missing(q, doc):
        raise HTTPException(404, "Document unavailable.")

    monkeypatch.setattr(library, "retrieve", missing)
    response = TestClient(vaani.app).post("/api/ask", json={"query": "sensitive question"})
    assert response.status_code == 404
    assert response.json()["trace"]["spans"][-1]["status"] == "error"
    assert "sensitive question" not in response.text


def test_unexpected_error_redacts_private_data(monkeypatch):
    def broken(q, doc):
        raise RuntimeError("Private document contents")

    monkeypatch.setattr(library, "retrieve", broken)
    response = TestClient(vaani.app).post("/api/ask", json={"query": "test"})
    assert response.status_code == 500
    assert "Private" not in response.text
    assert response.json()["trace"]["spans"][-1]["status"] == "error"


def test_blank_question():
    response = TestClient(vaani.app).post("/api/ask", json={"query": "   "})
    assert response.status_code == 422


def test_in_flight_deletion_blocks_answer(monkeypatch, tmp_path):
    monkeypatch.setattr(library, "ROOT", tmp_path)
    simulate(monkeypatch, [{"claims": [CLAIM]}, OK], [ROW])
    response = TestClient(vaani.app).post("/api/ask", json={"query": "test"})
    assert response.status_code == 404 and "Private" not in response.text
    assert response.json()["trace"]["outcome"] == "error"
