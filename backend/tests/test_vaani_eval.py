"""Synthetic-only regression checks. No model, user's library, or network required."""

import asyncio
import json
from unittest.mock import AsyncMock

import pytest

from app import harness, library, synthetic, vaani_eval


@pytest.mark.parametrize(
    "language,answer,expected",
    [
        ("Hindi", "14 days", False),
        ("Hindi", "१४ दिन", True),
        ("Hindi", "कम से कम 14 days पहले", False),
        ("Hinglish", "48 hours", False),
        ("Hinglish", "48 ghante", True),
        ("Hinglish", "48 hours pehle", False),
        ("Hinglish", "48 घंटे", False),
        ("Hinglish", "At least 48 hours before check-in.", False),
        ("English", "At least 48 hours before check-in.", True),
        ("English", "48 ghante", False),
        ("Hindi", "50 MiB की सीमा है।", True),
    ],
)
def test_language_adherence_uses_reply_text(language, answer, expected):
    assert vaani_eval.language_ok(language, answer) is expected


def test_language_adherence_keeps_refusals_separate():
    rows = [score(10), score(20, answerable=False, refused=True)]
    rows[0]["language_ok"] = False
    result = vaani_eval.metrics(rows)
    assert result["language_passes"] == 1 and result["n"] == 2
    assert result["non_refusal_language_passes"] == 0 and result["non_refusals"] == 1


@pytest.mark.parametrize(
    "filename",
    [
        "measured.json",
        "first-pass.json",
        "verified.json",
        "language-regression.json",
        "held-out-results.json",
        "cross-language-27.json",
        "cross-language-36.json",
        "multilingual-27.json",
        "multilingual-27-final.json",
        "multilingual-36.json",
        "evidence-27.json",
        "evidence-36.json",
    ],
)
def test_published_synthetic_run_matches_inputs_and_counts(filename):
    data = json.loads((synthetic.ROOT / filename).read_text(encoding="utf8"))
    assert data["synthetic"] is True and data["network"]["blocked"] == 0
    held = filename == "held-out-results.json" or filename.endswith("-36.json")
    pages = synthetic.HELD_PAGES if held else synthetic.PAGES
    questions = synthetic.HELD_QUESTIONS if held else synthetic.QUESTIONS
    assert data["pages_sha256"] == synthetic.digest(pages)
    assert data["questions_sha256"] == synthetic.digest(questions)
    cases = {c["id"]: c["gold"] for c in synthetic.load_cases(questions, pages_path=pages)}
    assert len(data["rows"]) == len(cases) * len(synthetic.LANGUAGES)
    for lang in synthetic.LANGUAGES:
        rows = [r for r in data["rows"] if r["language"] == lang]
        assert {r["case"] for r in rows} == set(cases)
        assert data["metrics"][lang] == vaani_eval.metrics(rows)
        for row in rows:
            if "language_passes" in data["metrics"][lang]:
                assert type(row["language_ok"]) is bool
                assert set(row["evidence"]) <= set(row["top5"])
            gold = cases[row["case"]]
            target = f"{gold['document']}#{gold['page']}" if gold else None
            assert row["gold"] == target
            if target in row["top5"]:
                assert row["rank"] == row["top5"].index(target) + 1
            else:
                assert row["rank"] is None or row["rank"] > 5
            if row["citation_ok"]:
                assert target and set(row["cited"]) == {target} and not row["refused"]
            if row["refusal_ok"]:
                assert not target and row["refused"] and not row["cited"]


def test_synthetic_language_regression_preserved_rankings_and_decisions():
    def outcomes(filename):
        data = json.loads((synthetic.ROOT / filename).read_text(encoding="utf8"))
        return {
            (r["case"], r["language"]): (r["top5"], r["rank"], r["citation_ok"], r["refusal_ok"])
            for r in data["rows"]
        }

    assert outcomes("language-regression.json") == outcomes("verified.json")


@pytest.mark.parametrize(
    "original,rerun",
    [
        ("language-regression.json", "multilingual-27-final.json"),
        ("held-out-results.json", "multilingual-36.json"),
    ],
)
def test_cross_language_runs_preserve_refusals_and_recover_misses(original, rerun):
    before, after = [
        json.loads((synthetic.ROOT / name).read_text(encoding="utf8")) for name in (original, rerun)
    ]
    for key in ("questions_sha256", "pages_sha256", "model", "bge_revision", "limits"):
        assert before[key] == after[key]
    for old, new in zip(before["rows"], after["rows"], strict=True):
        for key in ("case", "language", "gold"):
            assert old[key] == new[key]
        if not old["gold"]:
            assert new["refusal_ok"] and not new["cited"]
        else:
            assert new["rank"] and new["rank"] <= 5
            if old["citation_ok"] or not old["rank"] or old["rank"] > 5:
                assert new["citation_ok"]
        assert new["language_ok"]
        if not old["language_ok"]:
            assert not new["refused"] and new["routed_style"] == new["language"]


@pytest.mark.parametrize(
    "original,rerun,expected_recoveries",
    [
        ("multilingual-27-final.json", "evidence-27.json", set()),
        ("multilingual-36.json", "evidence-36.json", {("H02", "Hindi"), ("H04", "Hinglish")}),
    ],
)
def test_evidence_reruns_preserve_rankings_and_unsupported_refusals(
    original, rerun, expected_recoveries
):
    before, after = [
        json.loads((synthetic.ROOT / name).read_text(encoding="utf8")) for name in (original, rerun)
    ]
    for key in ("questions_sha256", "pages_sha256", "model", "bge_revision", "limits"):
        assert before[key] == after[key]
    recovered = set()
    for old, new in zip(before["rows"], after["rows"], strict=True):
        for key in ("case", "language", "gold", "rank", "top5", "language_ok"):
            assert old[key] == new[key]
        if not new["gold"]:
            assert old["refusal_ok"] and new["refusal_ok"]
            continue
        assert new["citation_ok"] and new["verification"] == "passed"
        if old["refused"]:
            recovered.add((new["case"], new["language"]))
    assert recovered == expected_recoveries


def test_sample_questions_match_the_pdf_pages():
    docs = synthetic.source()["documents"]
    pages = {
        name: library.extract(name, vaani_eval.make_pdf(parts)) for name, parts in docs.items()
    }
    cases = synthetic.load_cases()
    assert len(cases) == 9
    assert [bool(case["gold"]) for case in cases] == [True] * 6 + [False] * 3
    assert sum(map(len, pages.values())) > 5
    for case in cases:
        if gold := case["gold"]:
            text = pages[gold["document"]][gold["page"] - 1]
            assert gold["section"] in text
            assert "SYNTHETIC SAMPLE" in text


def test_frozen_synthetic_held_out_pages_and_questions(tmp_path):
    pages_path, questions = synthetic.HELD_PAGES, synthetic.HELD_QUESTIONS
    cases = synthetic.load_cases(questions, pages_path=pages_path)
    assert len(cases) == 12 and sum(bool(c["gold"]) for c in cases) == 9
    assert not {q for c in cases for q in c["questions"].values()}.intersection(
        q for c in synthetic.load_cases() for q in c["questions"].values()
    )
    docs = synthetic.source(pages_path)["documents"]
    assert docs.keys().isdisjoint(synthetic.source()["documents"])
    for name, pages in docs.items():
        text = library.extract(name, vaani_eval.make_pdf(pages))
        assert len(text) == len(pages) == 5
        for page, (heading, body, *_) in zip(text, pages, strict=True):
            assert " ".join(page.split()) == f"SYNTHETIC SAMPLE {heading} {body}"
    changed = tmp_path / "different.json"
    changed.write_bytes(questions.read_bytes() + b" ")
    with pytest.raises(ValueError, match="freeze"):
        synthetic.load_cases(changed, pages_path=pages_path)


@pytest.mark.parametrize("problem", ["duplicate", "gold", "script", "label", "fingerprint", "drop"])
def test_invalid_synthetic_data(tmp_path, problem):
    path = tmp_path / "synthetic.json"
    data = json.loads(synthetic.QUESTIONS.read_text(encoding="utf8"))
    rows = data["cases"]
    if problem == "duplicate":
        rows[1]["questions"] = rows[0]["questions"]
    elif problem == "gold":
        rows[0]["gold"]["page"] = 2
    elif problem == "script":
        rows[0]["questions"]["Hinglish"] = "क्ष"
    elif problem == "label":
        data["synthetic"] = False
    elif problem == "fingerprint":
        data["pages_sha256"] = "stale"
    else:
        rows.pop()
    path.write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ValueError):
        synthetic.load_cases(path)


def test_synthetic_generator_keeps_gold_out_of_model_output(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.json"
    expected = synthetic.load_cases()
    results = [dict(English="invalid"), *(case["questions"] for case in expected)]
    complete = AsyncMock(side_effect=results)
    monkeypatch.setattr(synthetic.local_llm, "complete", complete)
    monkeypatch.setattr(synthetic.local_llm, "setup", lambda: None)
    asyncio.run(synthetic.generate(path))
    assert synthetic.load_cases(path) == expected
    assert complete.await_count == len(expected) + 1
    with pytest.raises(FileExistsError):
        asyncio.run(synthetic.generate(path))


def sample(rank=1, *, answerable=True, refused=False, style="English", source="a:1:0"):
    keys = ["a:2:0", "b:1:0", "a:3:0", "b:2:0", "b:3:0"]
    if rank is not None:
        keys.insert(rank - 1, "a:1:0")
    hits = [{"chunk_id": key} for key in keys[:5]]
    span = dict(node="retrieve", elapsed_ms=5, hits=hits)
    catalog = {"a": ("a.pdf", ["test"] * 3), "b": ("b.pdf", ["test"] * 3)}
    doc, page, _ = source.split(":")
    citation = dict(
        document_id=doc,
        name=catalog[doc][0],
        page=int(page),
        id=source,
        text="test",
        start=0,
        end=4,
    )
    reply = dict(
        trace=dict(rewrites=0, spans=[span]),
        sources=[] if refused else [citation],
        style=style,
        refused=refused,
        answer=harness.REFUSAL[style] if refused else "test",
    )
    case = dict(id="S00", gold=dict(document="a.pdf", page=1) if answerable else None)
    return case, reply, catalog, lambda: [{"id": key} for key in keys]


def score(ms, **kwargs):
    case, reply, catalog, deeper = sample(**kwargs)
    return vaani_eval.measure(case, "English", reply, ms, catalog, deeper)


def test_synthetic_totals_rank_beyond_five_and_refusal_denominators():
    rows = [
        score(10),
        score(20, rank=2, refused=True),
        score(30, rank=6, source="b:1:0"),
        score(40, rank=None, refused=True),
        score(60, answerable=False, refused=True),
        score(80, answerable=False),
    ]
    result = vaani_eval.metrics(rows)
    assert result["hits_at_5"] == 2
    assert result["ranks"] == [1, 2, 6, None]
    assert result["mrr"] == pytest.approx((1 + 0.5 + 1 / 6) / 4)
    assert result["correct_citations"] == 1 and result["answerable"] == 4
    assert result["correct_refusals"] == 1 and result["unanswerable"] == 2
    assert result["mean_ms"] == 40 and result["median_ms"] == 35
    assert not score(1, answerable=False, refused=True, style="Hindi")["refusal_ok"]


def test_citation_checks_all_sources_page_document_and_offsets():
    assert not score(10, source="b:1:0")["citation_ok"]
    assert not score(10, source="a:2:0")["citation_ok"]
    case, reply, catalog, deeper = sample()
    reply["sources"].append({**reply["sources"][0], "end": 2})
    row = vaani_eval.measure(case, "English", reply, 10, catalog, deeper)
    assert not row["citation_ok"]
    assert "test" not in json.dumps(row)
    reply["sources"] = []
    assert not vaani_eval.measure(case, "English", reply, 10, catalog, deeper)["citation_ok"]


def test_mrr_must_use_the_same_order_as_ask():
    case, reply, catalog, _ = sample(6)
    with pytest.raises(ValueError, match="ranking disagrees"):
        vaani_eval.measure(case, "English", reply, 10, catalog, lambda: [])
