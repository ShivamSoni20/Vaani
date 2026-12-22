"""Package an already-built Vaani UI and only the runtime Python modules."""

import hashlib
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "frontend"
MODULES = (
    "__init__",
    "answer_units",
    "bm25",
    "dense",
    "document_tools",
    "embeddings",
    "guardrails",
    "harness",
    "hindi_passages",
    "ingest",
    "library",
    "local_llm",
    "mcp_server",
    "memory",
    "tokenizer",
    "vaani",
    "voice",
    "voice_assets",
)


def files():
    """Never traverse working data, models, results or the virtual environment."""
    yield "README.md", ROOT / "docs/vaani-release.md"
    for name in ("Start-Vaani.ps1", "backend/pyproject.toml", "backend/uv.lock"):
        yield name, ROOT / name
    for module in MODULES:
        name = f"backend/app/{module}.py"
        yield name, ROOT / name
    index = UI / "dist/index.html"
    yield "frontend/dist/index.html", index
    yield "notices/frontend.md", UI / "dist/.vite/license.md"
    for font in ("inter", "noto-sans-devanagari", "jetbrains-mono"):
        yield f"notices/{font}.txt", UI / "node_modules/@fontsource-variable" / font / "LICENSE"

    # Include only bundles referenced by the entry point and fonts used by those styles.
    entries = set(re.findall(r'/assets/([\w.-]+\.(?:css|js))"', index.read_text("utf8")))
    if {Path(entry).suffix for entry in entries} != {".css", ".js"}:
        raise ValueError("Rebuild frontend/dist with pnpm.cmd build")
    assets = UI / "dist/assets"
    fonts = set()
    for entry in sorted(entries):
        yield f"frontend/dist/assets/{entry}", assets / entry
        if entry.endswith(".css"):
            fonts.update(
                re.findall(r"/assets/([\w.-]+\.woff2)", (assets / entry).read_text("utf8"))
            )
    if not fonts:
        raise ValueError("No local fonts referenced")
    for font in sorted(fonts):
        yield f"frontend/dist/assets/{font}", assets / font


def main():
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT):
        raise SystemExit("Commit the intended changes before packaging")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output = ROOT / "results" / f"Vaani-{revision[:8]}.zip"
    output.parent.mkdir(exist_ok=True)
    content = {"REVISION.txt": (revision + "\n").encode()}
    for name, path in files():
        if not path.resolve(strict=True).is_relative_to(ROOT):
            raise ValueError(f"Unexpected file outside checkout for {name}")
        content[name] = path.read_bytes()
    with ZipFile(output, "x") as archive:
        for name, data in sorted(content.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    with ZipFile(output) as archive:
        if archive.testzip() or any(archive.read(k) != v for k, v in content.items()):
            raise ValueError("Package verification failed")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
    print(output, len(content), "files", output.stat().st_size, "bytes", digest)


if __name__ == "__main__":
    main()
