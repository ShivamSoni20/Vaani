"""Replay refused Hindi PDF cases with local diagnostic instrumentation."""

import argparse
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from app import fhml101_eval, harness, library


async def diagnose(pdf):
    spec, raw = fhml101_eval.inputs(pdf)
    old = json.loads((fhml101_eval.ROOT / "final.json").read_bytes())
    failures = {(r["case"], r["language"]) for r in old["rows"] if r["gold"] and r["refused"]}
    records = []
    with tempfile.TemporaryDirectory() as folder, patch.object(library, "ROOT", Path(folder)):
        library.ingest(spec["source"], raw)
        for case in spec["cases"]:
            for language, question in case["questions"].items():
                if (case["id"], language) not in failures:
                    continue
                reply = await harness.run(question)
                spans = reply["trace"]["spans"]
                retrieval = next(s for s in spans if s["node"] == "retrieve")
                records.append(dict(case=case["id"], language=language, gold=case["gold"],
                                    hits=retrieval["hits"], trace=reply["trace"],
                                    answer=reply["answer"]))
                print(case["id"], language, reply["trace"]["verification"], flush=True)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    records = asyncio.run(diagnose(args.pdf))
    with args.output.open("x", encoding="utf8") as stream:
        json.dump(records, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
