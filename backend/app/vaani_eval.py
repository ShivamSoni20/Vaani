"""Local synthetic evaluation. Only the fixed sample PDFs enter the temporary library."""

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime
from html import escape
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from unittest.mock import patch
from uuid import UUID

from app import synthetic
from app.synthetic import LANGUAGES, PAGES, QUESTIONS, digest, load_cases, source

# A fixed, observable style check, independent of the router and answer renderer.
_ROMAN_HINDI = re.compile(
    r"\b(?:hai|hain|tha|thi|theek|hoga|hogi|honge|ho|hota|hoti|chahiye|sakta|sakti|sakte|"
    r"ka|ki|ke|ko|se|mein|tak|liye|par|aur|ya|ek|nahi|nahin|kar|karna|karne|karein|"
    r"karta|karti|karni|karo|wala|wali|pehle|baad|andar|sirf|din|ghante|ghanta|minat|"
    r"hafta|hafte|mahina|mahine|saal|rupaya|rupaye|pratishat)\b",
    re.I,
)
_ENGLISH_UNIT = re.compile(
    r"\d\s*(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?|rupees?|percent|"
    r"secs?|mins?|hrs?)\b",
    re.I,
)


def language_ok(language, answer):
    """Check visible script, Roman Hindi markers and numeric units, including on refusals."""
    devanagari = bool(re.search(r"[ऄ-हक़-ॡ]", answer))
    latin = bool(re.search(r"[A-Za-z]", answer))
    roman_hindi = bool(_ROMAN_HINDI.search(answer))
    if language == "English":
        return latin and not devanagari and not roman_hindi
    if _ENGLISH_UNIT.search(answer):
        return False
    if language == "Hindi":
        return devanagari
    return language == "Hinglish" and not devanagari and roman_hindi


def _hindi_block(page, box, text, size):
    """Render shaped glyphs and a selectable Unicode layer from the same source."""
    import pymupdf

    box = pymupdf.Rect(box)
    with pymupdf.open() as temp:
        shaped = temp.new_page(width=box.width, height=box.height)
        spare, _ = shaped.insert_htmlbox(
            shaped.rect, escape(text), css=f"* {{font-size: {size}pt}}", scale_low=1
        )
        if spare < 0:
            raise ValueError("Clipped synthetic Hindi PDF")
        page.insert_image(box, pixmap=shaped.get_pixmap(dpi=144))
    # Shaping alone can merge Unicode characters during PDF text extraction.
    font = pymupdf.Font(script=pymupdf.mupdf.UCDN_SCRIPT_DEVANAGARI)
    writer = pymupdf.TextWriter(page.rect)
    if writer.fill_textbox(box, text, font=font, fontsize=size):
        raise ValueError("Clipped synthetic Hindi text layer")
    writer.write_text(page, render_mode=3)


def make_pdf(pages):
    """One sample section per page. Reject clipping before indexing."""
    import pymupdf

    with pymupdf.open() as pdf:
        for heading, text, *_ in pages:
            page = pdf.new_page()
            page.insert_text((56, 72), "SYNTHETIC SAMPLE", fontsize=10)
            if re.search(r"[\u0900-\u097f]", heading + text):
                _hindi_block(page, (56, 95, 540, 150), heading, 19)
                _hindi_block(page, (56, 155, 540, 460), text, 13)
            else:
                page.insert_text((56, 120), heading, fontsize=20)
                if page.insert_textbox((56, 150, 540, 700), text, fontsize=13) < 0:
                    raise ValueError("Invalid sample layout")
            if " ".join(page.get_text().split()) != f"SYNTHETIC SAMPLE {heading} {text}":
                raise ValueError("Synthetic PDF text did not round-trip")
        return pdf.tobytes(no_new_id=True, deflate=True)


def measure(case, language, reply, elapsed_ms, catalog, deeper):
    """Use the real Ask trace. Only expand a miss for full-list MRR, outside timing."""
    from app.completeness import score
    from app.harness import REFUSAL

    trace = reply["trace"]
    if trace["rewrites"]:
        raise ValueError("This regression expects the shipped configuration without rewrites")
    retrieval = next(s for s in trace["spans"] if s["node"] == "retrieve")
    ids = [hit["chunk_id"] for hit in retrieval["hits"][:5]]

    def key(chunk_id):
        doc, page, _ = chunk_id.split(":")
        return f"{catalog[doc][0]}#{int(page)}"

    top = [key(chunk_id) for chunk_id in ids]
    gold = case["gold"]
    target = f"{gold['document']}#{gold['page']}" if gold else None
    rank = None
    if target:
        ordered = top
        if target not in ordered:
            ordered = [key(hit["id"]) for hit in deeper()]
            if ordered[:5] != top:
                raise ValueError("Full ranking disagrees with Ask trace")
        if target in ordered:
            rank = ordered.index(target) + 1

    def correct(citation):
        name, pages = catalog[citation["document_id"]]
        number = citation["page"]
        start, end = citation["start"], citation["end"]
        return (
            name == citation["name"]
            and f"{name}#{number}" == target
            and citation["id"] == f"{citation['document_id']}:{number}:{start}"
            and citation["id"] in ids
            and 0 <= start < end <= len(pages[number - 1])
            and citation["text"] == pages[number - 1][start:end]
        )

    citations = reply["sources"]
    refused = reply["refused"]
    grade = next((s for s in trace["spans"] if s["node"] == "grade"), {})
    return dict(
        case=case["id"],
        language=language,
        completeness_ok=score(case["id"], reply["answer"], refused),
        routed_style=reply["style"],
        language_ok=language_ok(language, reply["answer"]),
        verification=trace.get("verification"),
        regenerations=trace.get("regenerations"),
        evidence=[key(item) for item in grade.get("evidence_ids", [])],
        gold=target,
        top5=top,
        rank=rank,
        refused=refused,
        cited=[key(c["id"]) for c in citations],
        citation_ok=bool(gold and not refused and citations and all(correct(c) for c in citations)),
        refusal_ok=bool(
            not gold
            and refused
            and not citations
            and reply["style"] == language
            and reply["answer"] == REFUSAL[language]
        ),
        retrieval_ms=retrieval["elapsed_ms"],
        elapsed_ms=round(elapsed_ms, 3),
    )


def metrics(rows):
    positives = [r for r in rows if r["gold"]]
    negatives = [r for r in rows if not r["gold"]]
    ranks = [r["rank"] for r in positives]
    times = [r["elapsed_ms"] for r in rows]
    result = dict(
        n=len(rows),
        answerable=len(positives),
        unanswerable=len(negatives),
        hits_at_5=sum(rank is not None and rank <= 5 for rank in ranks),
        ranks=ranks,
        mrr=mean(1 / rank if rank else 0 for rank in ranks) if ranks else None,
        correct_citations=sum(r["citation_ok"] for r in positives),
        answered=sum(not r["refused"] for r in positives),
        correct_refusals=sum(r["refusal_ok"] for r in negatives),
        mean_ms=round(mean(times), 3),
        median_ms=round(median(times), 3),
        median_retrieval_ms=round(median(r["retrieval_ms"] for r in rows), 3),
    )
    if all("language_ok" in r for r in rows):
        replies = [r for r in rows if not r["refused"]]
        result.update(
            language_passes=sum(r["language_ok"] for r in rows),
            non_refusals=len(replies),
            non_refusal_language_passes=sum(r["language_ok"] for r in replies),
        )
    if positives and all(r.get("completeness_ok") is not None for r in positives):
        result.update(
            completeness_passes=sum(r["completeness_ok"] for r in positives),
            completeness_total=len(positives),
            completeness_method="deterministic required-fact presence only",
        )
    return result


def run(client, cases, *, pages_path=PAGES):
    from app import library

    if client.get("/api/documents").raise_for_status().json()["setup"]:
        raise RuntimeError("Start local Ollama with qwen3:4b before evaluation")
    catalog = {}
    documents = source(pages_path)["documents"]
    for name, pages in documents.items():
        raw = make_pdf(pages)
        # Synthetic fixtures only. Random upload IDs otherwise break equal-score ties
        # differently each run. Follow document order without consulting any questions.
        with patch.object(library, "uuid4", return_value=UUID(int=len(catalog) + 1)):
            meta = (
                client.post("/api/documents", files={"file": (name, raw, "application/pdf")})
                .raise_for_status()
                .json()
            )
        extracted = library.extract(name, raw)
        if meta["warnings"] or len(extracted) != len(pages):
            raise ValueError("Unexpected synthetic document extraction or screening")
        catalog[meta["id"]] = (name, extracted)
    print("Indexed synthetic sample PDFs", list(documents), flush=True)
    return run_questions(client, cases, catalog)


def run_questions(client, cases, catalog):
    from app import library

    rows = []
    for i, case in enumerate(cases):
        # Rotate the first language. Each question starts a new all-document session.
        offset = i % len(LANGUAGES)
        for language in LANGUAGES[offset:] + LANGUAGES[:offset]:
            question = case["questions"][language]
            start = perf_counter()
            response = client.post("/api/ask", json={"query": question})
            latency = (perf_counter() - start) * 1000
            reply = response.raise_for_status().json()
            row = measure(
                case,
                language,
                reply,
                latency,
                catalog,
                lambda q=question: library.retrieve(q, depth=50),
            )
            row["answer"] = reply["answer"]
            rows.append(row)
            print(
                "Synthetic",
                case["id"],
                language,
                row["rank"],
                row["cited"],
                row["elapsed_ms"],
                reply["answer"],
                flush=True,
            )
    return rows


def main():
    from audit_network import NetworkAudit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--questions", type=Path, default=QUESTIONS)
    group.add_argument("--held-out", action="store_true", help="Frozen synthetic set b020648")
    group.add_argument(
        "--observatory", action="store_true", help="Synthetic observatory regression"
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new results path. Existing files are never overwritten.")
    pages_path = synthetic.HELD_PAGES if args.held_out else PAGES
    questions = synthetic.HELD_QUESTIONS if args.held_out else args.questions
    dataset = "garden-college-regression" if args.held_out else "library-travel-regression"
    if args.observatory:
        pages_path, questions = synthetic.OBS_PAGES, synthetic.OBS_QUESTIONS
        dataset = "observatory-regression"
    cases = load_cases(questions, pages_path=pages_path)
    audit = NetworkAudit()
    sys.addaudithook(audit)
    from fastapi.testclient import TestClient

    from app import harness, library, local_llm, vaani
    from app.embeddings import MODEL_REVISION

    if harness.Limits() != harness.LIMITS:
        parser.error("Remove VAANI_* limit overrides for a comparable run")
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    with (
        audit.watch_http(),
        tempfile.TemporaryDirectory(prefix="vaani-synthetic-") as tmp,
        patch.object(library, "ROOT", Path(tmp)),
        TestClient(vaani.app) as client,
    ):
        rows = run(client, cases, pages_path=pages_path)
    network = audit.summary()
    print("Network audit", network, flush=True)
    if network["blocked"]:
        raise RuntimeError("External network attempt during evaluation")
    summaries = {lang: metrics([r for r in rows if r["language"] == lang]) for lang in LANGUAGES}
    output = dict(
        synthetic=True,
        dataset=dataset,
        limitation="AI-generated samples do not replace evaluation with real users.",
        started=started,
        finished=datetime.now().astimezone().isoformat(timespec="seconds"),
        pages_sha256=digest(pages_path),
        questions_sha256=digest(questions),
        model=local_llm.MODEL,
        bge_revision=MODEL_REVISION,
        limits=harness.LIMITS.model_dump(),
        network=network,
        metrics=summaries,
        rows=rows,
    )
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print("Synthetic evaluation", summaries)


if __name__ == "__main__":
    main()
