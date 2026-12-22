"""Run frozen synthetic questions on the original, locally supplied Hindi PDF."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from app import synthetic, vaani_eval
from audit_network import NetworkAudit

ROOT = synthetic.ROOT.parent / "fhml101"
QUESTIONS = ROOT / "questions.json"


def inputs(path):
    spec = json.loads(QUESTIONS.read_bytes())
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise ValueError("Expected the original fhml101.pdf")
    cases = spec["cases"]
    if len(cases) != 12 or sum(c["gold"] is None for c in cases) != 3:
        raise ValueError("Expected 9 answerable and 3 unsupported intents")
    for case in cases:
        synthetic.validate_questions(case["questions"])
    return spec, raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "results.json")
    args = parser.parse_args()
    output = args.output
    if output.exists():
        parser.error("Results already exist")
    spec, raw = inputs(args.pdf)
    audit = NetworkAudit()
    sys.addaudithook(audit)
    from fastapi.testclient import TestClient

    from app import harness, library, local_llm, vaani
    from app.embeddings import MODEL_REVISION

    if harness.Limits() != harness.LIMITS:
        parser.error("Remove limit overrides")
    with (
        audit.watch_http(),
        tempfile.TemporaryDirectory(prefix="vaani-fhml101-") as folder,
        patch.object(library, "ROOT", Path(folder)),
        TestClient(vaani.app) as client,
    ):
        if client.get("/api/documents").raise_for_status().json()["setup"]:
            raise RuntimeError("Local models unavailable")
        name = spec["source"]
        meta = (
            client.post("/api/documents", files={"file": (name, raw, "application/pdf")})
            .raise_for_status()
            .json()
        )
        print("Uploaded", name, meta["pages"], meta["warnings"], flush=True)
        pages = library.extract(name, raw)
        catalog = {meta["id"]: (name, pages)}
        rows = vaani_eval.run_questions(client, spec["cases"], catalog)
    metrics = {
        lang: vaani_eval.metrics([r for r in rows if r["language"] == lang])
        for lang in synthetic.LANGUAGES
    }
    result = dict(
        synthetic_questions=True,
        dataset="fhml101-regression" if output != ROOT / "results.json" else "fhml101-held-out",
        source_sha256=spec["sha256"],
        questions_sha256=synthetic.digest(QUESTIONS),
        model=local_llm.MODEL,
        bge_revision=MODEL_REVISION,
        limits=harness.LIMITS.model_dump(),
        network=audit.summary(),
        metrics=metrics,
        rows=rows,
    )
    with output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(metrics, result["network"])


if __name__ == "__main__":
    main()
