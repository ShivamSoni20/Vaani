"""Generate Vaani's synthetic multilingual questions from fixed, fictional source pages."""

import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path

from app import local_llm

ROOT = Path(__file__).resolve().parents[2] / "evals/synthetic"
PAGES = ROOT / "pages.json"
QUESTIONS = ROOT / "questions.json"
HELD_PAGES = ROOT / "held-out" / "pages.json"
HELD_QUESTIONS = ROOT / "held-out" / "questions.json"
OBS_PAGES = ROOT / "observatory" / "pages.json"
OBS_QUESTIONS = ROOT / "observatory" / "questions.json"
OBS_DIGESTS = (
    "8bc74ea35d0381a21d7eece21c5b68fdc7c428d762f04b8fac06b7e3117f2f5a",
    "b9e06cf10b5cf8143c3fc8d0dc837a387ad01d4a17468e1648e751489f044048",
)
# LF-normalized SHA-256 from the pre-evaluation freeze b020648.
HELD_DIGESTS = (
    "27daa17161e59b9b32fda90bbe22dbf6ee6d7e2144090de6f4d18946863656c2",
    "74050f60ff57a01e3f3f29d11e76bde6d1390009acf67ccb90cfe428100b7966",
)
LANGUAGES = ("English", "Hindi", "Hinglish")


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def source(pages_path=PAGES):
    data = json.loads(pages_path.read_text(encoding="utf8"))
    if data["synthetic"] is not True:
        raise ValueError("Only synthetic sample documents are allowed")
    return data


def topics(pages_path=PAGES):
    data = source(pages_path)
    for name, pages in data["documents"].items():
        for number, page in enumerate(pages, 1):
            if len(page) == 3:
                heading, passage, focus = page
                gold = dict(document=name, page=number, section=heading)
                yield gold, dict(passage=passage, topic=focus)
    for topic in data["absent_topics"]:
        yield None, dict(topic=topic)


def validate_questions(questions):
    if not isinstance(questions, dict) or set(questions) != set(LANGUAGES):
        raise ValueError("Expected English, Hindi and Hinglish questions")
    for language, text in questions.items():
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 500:
            raise ValueError(f"Invalid {language} question")
        if bool(re.search(r"[\u0900-\u097f]", text)) != (language == "Hindi"):
            raise ValueError(f"Wrong script for {language}: {text}")
    if len(set(questions.values())) != len(LANGUAGES):
        raise ValueError("Question variants must be distinct")


def load_cases(path=QUESTIONS, *, pages_path=PAGES):
    held_out = pages_path == HELD_PAGES
    if held_out and (digest(pages_path), digest(path)) != HELD_DIGESTS:
        raise ValueError("Held-out synthetic files differ from freeze b020648")
    prefix = "H" if held_out else "S"
    if pages_path == OBS_PAGES:
        if (digest(pages_path), digest(path)) != OBS_DIGESTS:
            raise ValueError("Frozen observatory input changed")
        prefix = "N"
    data = json.loads(path.read_text(encoding="utf8"))
    if data["synthetic"] is not True or data["pages_sha256"] != digest(pages_path):
        raise ValueError("Synthetic label or source fingerprint mismatch")
    seen = set()
    for n, ((gold, _), row) in enumerate(zip(topics(pages_path), data["cases"], strict=True), 1):
        if row["id"] != f"{prefix}{n:02}" or row["gold"] != gold:
            raise ValueError(f"Unexpected synthetic case or gold at position {n}")
        validate_questions(row["questions"])
        for text in row["questions"].values():
            if text.strip().casefold() in seen:
                raise ValueError("Duplicate synthetic question")
            seen.add(text.strip().casefold())
    return data["cases"]


PROMPT = (
    "Write one natural, standalone user question in each of three styles asking for the "
    "exact same fact identified by topic. If a passage is present ask about that specific "
    "fact. Do not include the answer, hints, invented details, or mention a source. "
    "English: English only. Hindi: Hindi in Devanagari. Hinglish: casual conversational "
    "Hindi in Roman letters mixed with English words. Use no Devanagari in Hinglish. "
    "Example for an unrelated topic: English 'When does the shop open?', "
    "Hindi 'दुकान कितने बजे खुलती है?', Hinglish 'Shop kitne baje khulti hai?'. "
    "No answers, explanations, translations in brackets, or multiple questions per field."
)


async def generate(path):
    if path.exists():
        raise FileExistsError(f"Choose a new synthetic dataset path: {path}")
    if problem := local_llm.setup():
        raise RuntimeError(problem)
    roman = {"type": "string", "pattern": "^[A-Za-z0-9 ,.'?-]+$"}
    schema = local_llm.object_schema(English=roman, Hindi={"type": "string"}, Hinglish=roman)
    cases = []
    for n, (gold, task) in enumerate(topics(), 1):
        for attempt in range(3):
            try:
                async with asyncio.timeout(240):
                    questions = await local_llm.complete(PROMPT, task, schema)
                validate_questions(questions)
                break
            except ValueError as exc:
                if attempt == 2:
                    raise
                task = {**task, "correction": str(exc)}
        case = dict(id=f"S{n:02}", gold=gold, questions=questions)
        print("Synthetic", case, flush=True)
        cases.append(case)
    output = dict(
        synthetic=True,
        generator=local_llm.MODEL,
        pages_sha256=digest(PAGES),
        cases=cases,
    )
    with path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    load_cases(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    asyncio.run(generate(parser.parse_args().output))
