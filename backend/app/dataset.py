"""Load and validate TriQuery JSONL question datasets."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

STYLES = {"en", "hi", "hinglish"}
TEMPLATE_AUTHOR = "EXAMPLE-DO-NOT-USE"
GOLD_ID_PATTERN = re.compile(
    r"^supabase/(?:[a-z0-9][a-z0-9_-]*/)*[a-z0-9][a-z0-9_-]*#[a-z0-9][a-z0-9-]*$"
)
EXPECTED_INTENT_COUNTS = {
    ("dev", True): 20,
    ("dev", False): 3,
    ("test", True): 10,
    ("test", False): 2,
}


class QueryRecord(BaseModel):
    """One query style for an evaluation intent."""

    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(min_length=1)
    intent_id: str = Field(min_length=1)
    style: Literal["en", "hi", "hinglish"]
    text: str = Field(min_length=1)
    split: Literal["dev", "test"]
    answerable: bool
    gold_section_ids: list[str]
    written_by: str = Field(min_length=1)

    @field_validator("query_id", "intent_id", "text", "written_by")
    @classmethod
    def reject_blank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("gold_section_ids")
    @classmethod
    def validate_gold_ids(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("must not contain duplicate section IDs")
        for value in values:
            if not GOLD_ID_PATTERN.fullmatch(value):
                raise ValueError(
                    "invalid gold section ID; expected "
                    "supabase/<guide-path-without-.mdx>#<heading-slug>"
                )
        return values

    @model_validator(mode="after")
    def validate_answerability(self) -> QueryRecord:
        if self.answerable and not self.gold_section_ids:
            raise ValueError("answerable records require at least one gold section ID")
        if not self.answerable and self.gold_section_ids:
            raise ValueError("unanswerable records must have an empty gold_section_ids array")
        return self


@dataclass(frozen=True)
class LocatedRecord:
    line_number: int
    record: QueryRecord


@dataclass
class ValidationReport:
    records: list[LocatedRecord] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def intent_count(self) -> int:
        return len({item.record.intent_id for item in self.records})

    @property
    def is_valid(self) -> bool:
        return not self.errors


def _format_pydantic_error(line_number: int, error: dict[str, object]) -> str:
    location = ".".join(str(part) for part in error["loc"])
    prefix = f"line {line_number}"
    if location:
        prefix += f", field {location}"
    return f"{prefix}: {error['msg']}"


def load_jsonl(path: Path) -> ValidationReport:
    """Parse a JSONL file and return line-aware schema errors."""
    report = ValidationReport()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        report.errors.append(f"cannot read {path}: {exc}")
        return report

    if not lines:
        report.errors.append("dataset is empty")
        return report

    for line_number, raw_line in enumerate(lines, start=1):
        if not raw_line.strip():
            report.errors.append(f"line {line_number}: blank lines are not valid JSON objects")
            continue
        try:
            payload = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            report.errors.append(
                f"line {line_number}: invalid JSON at column {exc.colno}: {exc.msg}"
            )
            continue
        try:
            record = QueryRecord.model_validate(payload)
        except ValidationError as exc:
            report.errors.extend(
                _format_pydantic_error(line_number, error) for error in exc.errors()
            )
            continue
        if record.written_by == TEMPLATE_AUTHOR:
            report.errors.append(
                f"line {line_number}: template marker {TEMPLATE_AUTHOR!r} is not valid dataset data"
            )
        report.records.append(LocatedRecord(line_number=line_number, record=record))

    return report


def validate_structure(report: ValidationReport) -> None:
    """Add cross-record structural errors and incomplete-dataset warnings."""
    query_lines: dict[str, int] = {}
    intents: dict[str, list[LocatedRecord]] = defaultdict(list)

    for item in report.records:
        record = item.record
        previous_line = query_lines.get(record.query_id)
        if previous_line is not None:
            report.errors.append(
                f"line {item.line_number}: duplicate query_id {record.query_id!r}; "
                f"first seen on line {previous_line}"
            )
        else:
            query_lines[record.query_id] = item.line_number
        intents[record.intent_id].append(item)

    for intent_id, items in sorted(intents.items()):
        styles = [item.record.style for item in items]
        style_set = set(styles)
        missing = sorted(STYLES - style_set)
        duplicates = sorted(style for style in style_set if styles.count(style) > 1)
        if len(items) != 3 or style_set != STYLES:
            details: list[str] = []
            if missing:
                details.append(f"missing styles: {', '.join(missing)}")
            if duplicates:
                details.append(f"duplicate styles: {', '.join(duplicates)}")
            if not details:
                details.append(f"found {len(items)} records")
            report.errors.append(
                f"intent {intent_id!r}: expected exactly en, hi, and hinglish; "
                + "; ".join(details)
            )

        splits = {item.record.split for item in items}
        if len(splits) != 1:
            locations = ", ".join(
                f"line {item.line_number}={item.record.split}" for item in items
            )
            report.errors.append(f"intent {intent_id!r}: styles span multiple splits ({locations})")

        answerability = {item.record.answerable for item in items}
        if len(answerability) != 1:
            locations = ", ".join(
                f"line {item.line_number}={item.record.answerable}" for item in items
            )
            report.errors.append(
                f"intent {intent_id!r}: styles disagree on answerable ({locations})"
            )

    actual_counts = {key: 0 for key in EXPECTED_INTENT_COUNTS}
    for items in intents.values():
        splits = {item.record.split for item in items}
        answerability = {item.record.answerable for item in items}
        if len(splits) == 1 and len(answerability) == 1:
            key = (next(iter(splits)), next(iter(answerability)))
            actual_counts[key] += 1

    for key, expected in EXPECTED_INTENT_COUNTS.items():
        split, answerable = key
        kind = "answerable" if answerable else "unanswerable"
        actual = actual_counts[key]
        if actual != expected:
            report.warnings.append(
                f"incomplete dataset: {split} has {actual} {kind} intents; expected {expected}"
            )


def validate_file(path: Path) -> ValidationReport:
    report = load_jsonl(path)
    validate_structure(report)
    return report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="validate a questions JSONL file")
    validate_parser.add_argument("path", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command != "validate":
        raise AssertionError(f"unsupported command: {args.command}")

    report = validate_file(args.path)
    for warning in report.warnings:
        print(f"WARNING: {warning}")
    for error in report.errors:
        print(f"ERROR: {error}", file=sys.stderr)

    print(
        f"Checked {len(report.records)} parsed records across {report.intent_count} intents."
    )
    if report.errors:
        print(f"Validation failed with {len(report.errors)} error(s).", file=sys.stderr)
        return 1
    print("Validation passed with no structural errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

