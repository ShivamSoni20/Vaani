"""Check the private collection sheet and optionally export reviewed questions."""

import argparse
import csv
from collections import Counter
from pathlib import Path

from app.dataset import EXPECTED_INTENT_COUNTS, TEMPLATE_AUTHOR, QueryRecord, validate_file

DATA = Path(__file__).resolve().parents[2] / "data"
SHEET = DATA / "collection" / "master.csv"
OUTPUT = DATA / "questions.jsonl"
STYLES = ("en", "hi", "hinglish")


def collect(path: Path) -> list[QueryRecord]:
    sections = {
        line.split("\t")[0]
        for line in (DATA / "index/sections.txt").read_text(encoding="utf-8").splitlines()
    }
    with (DATA / "collection-template.csv").open(encoding="utf-8-sig", newline="") as source:
        template = csv.DictReader(source)
        slots = {row["intent_id"]: row["split"] for row in template}
    records = []
    counts = Counter()
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != template.fieldnames:
            raise ValueError("Keep the original CSV header and column order.")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Line {reader.line_num}: wrong column count.")
            key = row["intent_id"]
            split = row["split"]
            if key in seen or slots.get(key) != split:
                raise ValueError(f"Line {reader.line_num}: duplicate ID or changed ID/split.")
            seen.add(key)
            missing = [
                name
                for name, value in row.items()
                if name != "gold_section_ids" and not value.strip()
            ]
            if missing:
                print(f"{key}: missing {', '.join(missing)}")
                continue
            flag = row["answerable"].strip().lower()
            if flag not in {"true", "false"}:
                raise ValueError(f"{key}: answerable must be true or false.")
            answerable = flag == "true"
            raw = row["gold_section_ids"].strip()
            gold = [item.strip() for item in raw.split("|")] if raw else []
            if bool(gold) != answerable or not sections.issuperset(gold):
                raise ValueError(f"{key}: check answerability and IDs against sections.txt.")
            for style in STYLES:
                writer = row[style + "_by"].strip()
                if writer == TEMPLATE_AUTHOR:
                    raise ValueError(f"{key}: template author is invalid.")
                records.append(
                    QueryRecord(
                        query_id=f"{key}-{style}",
                        intent_id=key,
                        split=split,
                        style=style,
                        text=row[style],
                        written_by=writer,
                        answerable=answerable,
                        gold_section_ids=gold,
                    )
                )
            counts[split, answerable] += 1
    for key in sorted(slots.keys() - seen):
        print(f"{key}: missing row")
    for (split, answerable), target in EXPECTED_INTENT_COUNTS.items():
        kind = "answerable" if answerable else "unanswerable"
        print(f"{split} {kind}: {counts[split, answerable]}/{target} reviewed")
    if counts != EXPECTED_INTENT_COUNTS:
        raise ValueError("Collection incomplete or split counts incorrect. No export.")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()
    try:
        records = collect(SHEET)
        draft = SHEET.with_name("review.jsonl")
        draft.write_text("".join(r.model_dump_json() + "\n" for r in records), encoding="utf-8")
        report = validate_file(draft)
        if report.errors or report.warnings:
            raise ValueError("\n".join(report.errors + report.warnings))
        print(f"Validated {len(records)} records in {draft}")
        if args.export:
            with OUTPUT.open("x", encoding="utf-8") as destination:
                destination.write(draft.read_text(encoding="utf-8"))
            print(f"Exported {OUTPUT}")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
