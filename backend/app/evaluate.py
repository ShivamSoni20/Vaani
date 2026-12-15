"""Evaluate retrieval only; answer/refusal scoring is reserved for Phase 6."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.dataset import TEMPLATE_AUTHOR, ValidationReport, validate_file
from app.search import search as run_search

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_ROOT = PROJECT_ROOT / "results"
STYLES = ("en", "hi", "hinglish")
METHODS = ("bm25", "dense", "hybrid")
PROBLEM_CODES = {"D1", "C1", "R1", "R2", "R3", "R4", "G1", "G2", "G3", "G4", "O1", "P1"}
QUERY_PROBLEM_CODES = {"D1", "C1", "R1", "R2", "R3", "G1", "G2", "G3", "G4"}
RUN_PROBLEM_CODES = {"R4", "O1", "P1"}
CODE_PRIORITY = {
    "D1": 0,
    "C1": 1,
    "R1": 2,
    "R2": 3,
    "R3": 4,
    "G1": 5,
    "G2": 5,
    "G3": 5,
    "G4": 5,
}


class EvaluationError(ValueError):
    """Dataset, split or hidden-test gate violation."""


def _load_manual_codes(
    path: Path | None,
) -> tuple[dict[str, dict[str, str]], list[dict[str, str]]]:
    if path is None:
        return {}, []
    codes: dict[str, dict[str, str]] = {}
    run_codes: list[dict[str, str]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            raise EvaluationError(f"sidecar line {line_no}: blank lines are invalid")
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise EvaluationError(f"sidecar line {line_no}: invalid JSON: {exc.msg}") from exc
        if not isinstance(item, dict):
            raise EvaluationError(f"sidecar line {line_no}: expected a JSON object")
        note = item.get("note", "")
        if not isinstance(note, str):
            raise EvaluationError(f"sidecar line {line_no}: note must be a string")
        if "run_problem_code" in item:
            code = item["run_problem_code"]
            if code not in RUN_PROBLEM_CODES:
                raise EvaluationError(
                    f"sidecar line {line_no}: run_problem_code must be one of "
                    f"{sorted(RUN_PROBLEM_CODES)}"
                )
            run_codes.append({"problem_code": code, "note": note})
            continue
        query_id = item.get("query_id")
        code = item.get("problem_code")
        if not isinstance(query_id, str) or not query_id.strip():
            raise EvaluationError(f"sidecar line {line_no}: query_id must be a nonblank string")
        if code not in QUERY_PROBLEM_CODES:
            raise EvaluationError(
                f"sidecar line {line_no}: query problem_code must be one of "
                f"{sorted(QUERY_PROBLEM_CODES)}"
            )
        if query_id in codes:
            raise EvaluationError(f"sidecar line {line_no}: duplicate query_id {query_id!r}")
        codes[query_id] = {"problem_code": code, "note": note}
    return codes, run_codes


def _existing_test_result(results_root: Path) -> Path | None:
    if not results_root.exists():
        return None
    for summary_path in sorted(results_root.glob("*/summary.json")):
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if summary.get("split") == "test":
            return summary_path
    for path in results_root.glob("*-*-test"):
        if path.is_dir() and any(path.iterdir()):
            return path
    return None


def _metric_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    answerable = [record for record in records if record["answerable"]]
    total = len(answerable)
    at1 = sum(record["gold_rank"] == 1 for record in answerable)
    at5 = sum(record["gold_rank"] is not None and record["gold_rank"] <= 5 for record in answerable)
    reciprocal_sum = sum(record["reciprocal_rank"] for record in answerable)
    return {
        "answerable_queries": total,
        "recall_at_1": {
            "hits": at1,
            "total": total,
            "percentage": (100 * at1 / total if total else None),
        },
        "recall_at_5": {
            "hits": at5,
            "total": total,
            "percentage": (100 * at5 / total if total else None),
        },
        "mrr": {
            "reciprocal_rank_sum": reciprocal_sum,
            "total": total,
            "mean": reciprocal_sum / total if total else None,
        },
        "answer_pass_rate": {"status": "not_implemented", "phase": 6},
        "refusal_pass_rate": {"status": "not_implemented", "phase": 6},
    }


def _markdown(summary: dict[str, Any]) -> str:
    lines = [
        f"# Retrieval evaluation: {summary['method']} / {summary['split']}",
        "",
        f"Dataset: `{summary['dataset_path']}`  ",
        f"Generated: `{summary['generated_at_utc']}`  ",
        "Answer and refusal metrics: not implemented (Phase 6).",
        "",
        "| Style | Recall@1 | Recall@5 | MRR (sum / N) | Answer pass | Refusal pass |",
        "|---|---:|---:|---:|---|---|",
    ]
    for style in (*STYLES, "overall"):
        metric = summary["metrics"][style]
        r1 = metric["recall_at_1"]
        r5 = metric["recall_at_5"]
        mrr = metric["mrr"]
        lines.append(
            f"| {style} | {r1['hits']}/{r1['total']} ({_pct(r1['percentage'])}) | "
            f"{r5['hits']}/{r5['total']} ({_pct(r5['percentage'])}) | "
            f"{mrr['reciprocal_rank_sum']:.4f}/{mrr['total']} = "
            f"{mrr['mean'] if mrr['mean'] is not None else 'n/a'} | "
            "not implemented | not implemented |"
        )
    gates = summary["development_gates"]
    lines.extend(
        [
            "",
            "## Frozen development gates",
            "",
            f"- Style gap: {gates['style_gap']['failures']}/"
            f"{gates['style_gap']['intents']} parity failures; "
            f"threshold 3/20; triggered: {gates['style_gap']['triggered']}.",
            f"- English miss: {gates['english_miss']['misses']}/"
            f"{gates['english_miss']['intents']} misses; "
            f"threshold 5/20; triggered: {gates['english_miss']['triggered']}.",
        ]
    )
    lines.extend(["", "## Parity failures", ""])
    if summary["parity_failures"]:
        for failure in summary["parity_failures"]:
            lines.append(
                f"- `{failure['intent_id']}`: English hit; missed in "
                f"{', '.join(failure['missed_styles'])}."
            )
    else:
        lines.append("None observed in this run.")
    lines.extend(
        [
            "",
            "## Query records",
            "",
            "| Query | Intent | Style | Answerable | Gold rank | Top 5 | Code |",
            "|---|---|---|---|---:|---|---|",
        ]
    )
    for record in summary["queries"]:
        lines.append(
            f"| `{record['query_id']}` | `{record['intent_id']}` | {record['style']} | "
            f"{record['answerable']} | {record['gold_rank'] or 'miss'} | "
            f"{', '.join(record['top5_section_ids']) or '—'} | {record['problem_code'] or '—'} |"
        )
    lines.append("")
    return "\n".join(lines)


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}%"


def evaluate(
    dataset_path: Path,
    *,
    method: str = "bm25",
    split: str = "dev",
    i_understand_hidden_test: bool = False,
    sidecar_path: Path | None = None,
    results_root: Path = RESULTS_ROOT,
    retrieve: Callable[..., list[Any]] = run_search,
    now: datetime | None = None,
) -> tuple[dict[str, Any], Path]:
    """Run retrieval metrics for one split and save JSON plus Markdown."""
    if method not in METHODS:
        raise EvaluationError(f"unknown method {method!r}; choose one of {', '.join(METHODS)}")
    if split not in {"dev", "test"}:
        raise EvaluationError("split must be 'dev' or 'test'")
    if split == "test":
        if not i_understand_hidden_test:
            raise EvaluationError("test split requires --i-understand-hidden-test")
        existing = _existing_test_result(results_root)
        if existing is not None:
            raise EvaluationError(f"hidden test already has a results file: {existing}")

    validation: ValidationReport = validate_file(dataset_path)
    if validation.errors:
        raise EvaluationError("invalid dataset:\n" + "\n".join(validation.errors))
    if any(item.record.written_by == TEMPLATE_AUTHOR for item in validation.records):
        raise EvaluationError("template dataset is not valid evaluation input")
    records = [item.record for item in validation.records if item.record.split == split]
    if not records:
        raise EvaluationError(f"dataset has no {split} records")
    manual_codes, run_problem_codes = _load_manual_codes(sidecar_path)
    unknown_manual_ids = set(manual_codes) - {record.query_id for record in records}
    if unknown_manual_ids:
        raise EvaluationError(f"sidecar contains unknown query IDs: {sorted(unknown_manual_ids)}")

    query_results: list[dict[str, Any]] = []
    for record in records:
        ranked = retrieve(record.text, method=method, k=20)
        ranked_ids = [hit.section_id for hit in ranked]
        gold_rank = next(
            (
                rank
                for rank, section_id in enumerate(ranked_ids, start=1)
                if section_id in record.gold_section_ids
            ),
            None,
        )
        manual = manual_codes.get(record.query_id)
        query_results.append(
            {
                "query_id": record.query_id,
                "intent_id": record.intent_id,
                "style": record.style,
                "text": record.text,
                "answerable": record.answerable,
                "gold_section_ids": record.gold_section_ids,
                "gold_rank": gold_rank,
                "reciprocal_rank": 1.0 / gold_rank
                if gold_rank is not None and gold_rank <= 5
                else 0.0,
                "top5_section_ids": ranked_ids[:5],
                "top20_section_ids": ranked_ids[:20],
                "problem_code": manual["problem_code"] if manual else None,
                "problem_code_note": manual["note"] if manual else None,
                "problem_code_source": "manual" if manual else None,
            }
        )

    by_intent: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for result in query_results:
        by_intent[result["intent_id"]][result["style"]] = result
    parity_failures: list[dict[str, Any]] = []
    for intent_id, styles in sorted(by_intent.items()):
        english = styles.get("en")
        if (
            english is None
            or not english["answerable"]
            or english["gold_rank"] is None
            or english["gold_rank"] > 5
        ):
            continue
        misses = [
            style
            for style in ("hi", "hinglish")
            if styles.get(style) is not None
            and styles[style]["answerable"]
            and (styles[style]["gold_rank"] is None or styles[style]["gold_rank"] > 5)
        ]
        if misses:
            parity_failures.append({"intent_id": intent_id, "missed_styles": misses})
            for style in misses:
                result = styles[style]
                current_code = result["problem_code"]
                if current_code is None or CODE_PRIORITY[current_code] > CODE_PRIORITY["R2"]:
                    result["problem_code"] = "R2"
                    result["problem_code_source"] = "mechanical"

    for result in query_results:
        current_code = result["problem_code"]
        if result["answerable"] and (
            current_code is None or CODE_PRIORITY[current_code] > CODE_PRIORITY["R3"]
        ):
            rank = result["gold_rank"]
            if rank is not None and 5 < rank <= 20:
                result["problem_code"] = "R3"
                result["problem_code_source"] = "mechanical"

    metrics: dict[str, Any] = {}
    for style in STYLES:
        metrics[style] = _metric_summary(
            [record for record in query_results if record["style"] == style]
        )
    metrics["overall"] = _metric_summary(query_results)
    dev_answerable = [
        result for result in query_results if result["style"] == "en" and result["answerable"]
    ]
    english_misses = sum(
        result["gold_rank"] is None or result["gold_rank"] > 5 for result in dev_answerable
    )
    intent_count = len({result["intent_id"] for result in dev_answerable})
    development_gates = {
        "applicable": split == "dev",
        "style_gap": {
            "failures": len(parity_failures),
            "intents": intent_count,
            "threshold": 3,
            "triggered": split == "dev" and len(parity_failures) >= 3,
        },
        "english_miss": {
            "misses": english_misses,
            "intents": intent_count,
            "threshold": 5,
            "triggered": split == "dev" and english_misses >= 5,
        },
    }
    generated_at = now or datetime.now(UTC)
    stamp = generated_at.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    output_dir = results_root / f"{stamp}-{method}-{split}"
    if output_dir.exists():
        raise EvaluationError(f"result directory already exists: {output_dir}")
    summary = {
        "method": method,
        "split": split,
        "dataset_path": str(dataset_path.resolve()),
        "generated_at_utc": generated_at.astimezone(UTC).isoformat(),
        "dataset_validation_warnings": validation.warnings,
        "metrics": metrics,
        "parity_failure_count": len(parity_failures),
        "parity_failures": parity_failures,
        "development_gates": development_gates,
        "queries": query_results,
        "run_problem_codes": run_problem_codes,
        "answer_pass_rate": {"status": "not_implemented", "phase": 6},
        "refusal_pass_rate": {"status": "not_implemented", "phase": 6},
    }
    output_dir.mkdir(parents=True)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "summary.md").write_text(_markdown(summary), encoding="utf-8")
    return summary, output_dir


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--method", choices=METHODS, default="bm25")
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--i-understand-hidden-test", action="store_true")
    parser.add_argument("--codes", type=Path, help="manual query problem-code sidecar JSONL")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        summary, output_dir = evaluate(
            args.dataset,
            method=args.method,
            split=args.split,
            i_understand_hidden_test=args.i_understand_hidden_test,
            sidecar_path=args.codes,
        )
    except (EvaluationError, OSError) as exc:
        print(f"evaluation failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Evaluation complete: method={summary['method']} split={summary['split']} "
        f"queries={len(summary['queries'])} parity_failures={summary['parity_failure_count']} "
        f"output={output_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
