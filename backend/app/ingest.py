"""Deterministically parse the pinned MDX corpus into SQLite sections and chunks."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORPUS_ROOT = PROJECT_ROOT / "data" / "corpus"
SNAPSHOT_ROOT = CORPUS_ROOT / "supabase-docs"
MANIFEST_PATH = CORPUS_ROOT / "manifest.json"
INDEX_ROOT = PROJECT_ROOT / "data" / "index"
DATABASE_PATH = INDEX_ROOT / "triquery.db"
SECTIONS_PATH = INDEX_ROOT / "sections.txt"
SOURCE_URL_BASE = "https://supabase.com/docs/guides/"

HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```+|~~~+)")
PARTIAL_TAG = re.compile(r"<\$Partial\s+(?P<attrs>[^>]*)/\s*>", re.IGNORECASE | re.DOTALL)
PARTIAL_IMPORT = re.compile(
    r"(?m)^\s*import\s+(?:[^\n]*?\s+from\s+)?['\"](?P<path>[^'\"]*_partials/[^'\"]+\.mdx)['\"]"
)
PATH_ATTRIBUTE = re.compile(r"\bpath\s*=\s*(['\"])(?P<path>.*?)\1", re.DOTALL)
IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
COMPONENT_ATTRIBUTE = re.compile(r"\b([\w-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|\{[^}]*\})")
INLINE_COMPONENT = re.compile(r"</?[A-Z$][A-Za-z0-9$]*(?:\s+[^<>]*?)?\s*/?>", re.DOTALL)
HTML_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
FRONTMATTER = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", re.DOTALL)


@dataclass(frozen=True)
class Section:
    id: str
    page_path: str
    heading_path: str
    title: str
    body_md: str
    source_url: str


@dataclass(frozen=True)
class Chunk:
    id: str
    section_id: str
    ord: int
    text: str
    token_count: int


@dataclass(frozen=True)
class ParsedPage:
    page_path: str
    title: str
    sections: tuple[Section, ...]


def slugify_heading(heading: str) -> str:
    slug = heading.lower().strip()
    slug = re.sub(r"[`*_~]", "", slug)
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    return re.sub(r"[-\s]+", "-", slug).strip("-") or "section"


def _strip_frontmatter(text: str) -> tuple[dict[str, object], str]:
    match = FRONTMATTER.match(text)
    if not match:
        return {}, text
    metadata = yaml.safe_load(match.group(1)) or {}
    if not isinstance(metadata, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return metadata, text[match.end() :]


def _resolve_partial_path(parent_path: Path, partial_path: str) -> Path:
    partial_root = SNAPSHOT_ROOT / "apps" / "docs" / "content" / "_partials"
    relative = Path(partial_path.replace("\\", "/"))
    candidates = [partial_root / relative]
    candidates.extend(partial_root.rglob(relative.name))
    for candidate in candidates:
        if candidate.is_file() and candidate.suffix.lower() == ".mdx":
            return candidate
    raise ValueError(f"partial not found: {partial_path}")


def _replace_partial_tags(text: str, page_file: Path) -> str:
    def replace(match: re.Match[str]) -> str:
        path_match = PATH_ATTRIBUTE.search(match.group("attrs"))
        if not path_match:
            return " "
        partial_file = _resolve_partial_path(page_file, path_match.group("path"))
        _, partial_content = _strip_frontmatter(partial_file.read_text(encoding="utf-8"))
        return "\n" + partial_content + "\n"

    text = PARTIAL_TAG.sub(replace, text)

    def replace_import(match: re.Match[str]) -> str:
        partial_path = match.group("path").split("_partials/", 1)[-1]
        partial_file = _resolve_partial_path(page_file, partial_path)
        _, partial_content = _strip_frontmatter(partial_file.read_text(encoding="utf-8"))
        return "\n" + partial_content + "\n"

    return PARTIAL_IMPORT.sub(replace_import, text)


def _component_text(match: re.Match[str]) -> str:
    tag = match.group(0)
    if tag.startswith("</"):
        return " "
    attrs_text = tag[1 : tag.rfind(">")].rstrip("/ ")
    attrs: dict[str, str] = {}
    for attr in COMPONENT_ATTRIBUTE.finditer(attrs_text):
        attrs[attr.group(1).lower()] = attr.group(2) or attr.group(3) or ""
    name = re.match(r"/?([A-Za-z][\w.]*)", attrs_text)
    component = name.group(1).lower() if name else ""
    if component in {"img", "image"}:
        return attrs.get("alt", " ")
    if component in {"br", "hr"}:
        return "\n"
    return attrs.get("alt", " ")


def clean_mdx(text: str, page_file: Path) -> str:
    """Resolve included partials and remove JSX/image markup while preserving code."""
    text = _replace_partial_tags(text, page_file)
    lines = text.splitlines()
    cleaned: list[str] = []
    fence_marker: str | None = None
    code_buffer: list[str] = []
    for line in lines:
        fence = FENCE.match(line)
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                fence_marker = marker[0]
                code_buffer = [line]
            elif marker[0] == fence_marker:
                fence_marker = None
                code_buffer.append(line)
                cleaned.append("\n".join(code_buffer))
                code_buffer = []
            else:
                code_buffer.append(line)
            continue
        if fence_marker is not None:
            code_buffer.append(line)
            continue
        cleaned.append(line)
    text = "\n".join(cleaned)
    text = IMAGE.sub(lambda match: match.group(1), text)
    text = INLINE_COMPONENT.sub(_component_text, text)
    return HTML_TAG.sub(" ", text)


def _heading_slug_with_suffix(heading: str, counts: dict[str, int]) -> str:
    base = slugify_heading(heading)
    counts[base] = counts.get(base, 0) + 1
    return base if counts[base] == 1 else f"{base}-{counts[base]}"


def parse_mdx_page(path: Path, guide_root: Path) -> ParsedPage:
    raw = path.read_text(encoding="utf-8")
    metadata, body = _strip_frontmatter(raw)
    relative = path.relative_to(guide_root).as_posix()
    page_path = relative[:-4] if relative.endswith(".mdx") else relative
    filename_title = path.stem.replace("-", " ").replace("_", " ").title()
    page_title = str(metadata.get("title") or filename_title).strip()
    cleaned = clean_mdx(body, path)
    lines = cleaned.splitlines()

    intro_lines: list[str] = []
    blocks: list[tuple[int, str, list[str]]] = []
    current: tuple[int, str, list[str]] | None = None
    for line in lines:
        match = HEADING.match(line)
        if match:
            if current is not None:
                blocks.append(current)
            current = (len(match.group(1)), match.group(2).strip(), [])
        elif current is None:
            intro_lines.append(line)
        else:
            current[2].append(line)
    if current is not None:
        blocks.append(current)

    slug_counts: dict[str, int] = {}
    page_slug = _heading_slug_with_suffix(path.stem, slug_counts)
    sections: list[Section] = []

    def add_section(slug: str, heading_path: str, title: str, section_lines: list[str]) -> None:
        body_md = "\n".join(section_lines).strip()
        section_id = f"supabase/{page_path}#{slug}"
        sections.append(
            Section(
                id=section_id,
                page_path=page_path,
                heading_path=heading_path,
                title=title,
                body_md=body_md,
                source_url=f"{SOURCE_URL_BASE}{page_path}#{slug}",
            )
        )

    add_section(page_slug, page_title, page_title, intro_lines)
    heading_stack: dict[int, tuple[str, str]] = {}
    for level, heading, content in blocks:
        slug = _heading_slug_with_suffix(heading, slug_counts)
        heading_stack = {depth: value for depth, value in heading_stack.items() if depth < level}
        heading_stack[level] = (heading, slug)
        heading_path = " > ".join(value[0] for _, value in sorted(heading_stack.items()))
        add_section(slug, f"{page_title} > {heading_path}", heading, content)

    return ParsedPage(page_path=page_path, title=page_title, sections=tuple(sections))


def verify_manifest() -> tuple[dict[str, object], list[Path]]:
    if not MANIFEST_PATH.is_file():
        raise ValueError(f"corpus manifest not found: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
    expected: dict[str, dict[str, object]] = {
        entry["path"]: entry for entry in manifest.get("files", [])
    }
    actual_files = sorted(SNAPSHOT_ROOT.rglob("*.mdx"))
    actual_paths = {path.relative_to(SNAPSHOT_ROOT).as_posix(): path for path in actual_files}
    errors: list[str] = []
    for relative, entry in expected.items():
        path = actual_paths.get(relative)
        if path is None:
            errors.append(f"missing corpus file: {relative}")
            continue
        content = path.read_bytes()
        if len(content) != entry.get("bytes"):
            errors.append(f"byte count mismatch: {relative}")
        digest = hashlib.sha256(content).hexdigest()
        if digest != entry.get("sha256"):
            errors.append(f"SHA-256 mismatch: {relative}")
    for relative in sorted(actual_paths.keys() - expected.keys()):
        errors.append(f"unlisted corpus file: {relative}")
    if errors:
        raise ValueError("corpus manifest verification failed:\n" + "\n".join(errors))
    return manifest, [actual_paths[name] for name in sorted(expected)]


def _split_long_section(
    section: Section, target_tokens: int = 700, overlap: int = 100
) -> list[Chunk]:
    body_tokens = section.body_md.split()
    if len(body_tokens) <= target_tokens:
        text = section.body_md
        return [Chunk(section.id + "::0", section.id, 0, text, len(text.split()))]

    lines = section.body_md.splitlines(keepends=True)
    units: list[str] = []
    current_unit: list[str] = []
    fence_marker: str | None = None
    for line in lines:
        fence_match = FENCE.match(line)
        if fence_match:
            current_unit.append(line)
            marker = fence_match.group(1)[0]
            if fence_marker is None:
                fence_marker = marker
            elif marker == fence_marker:
                fence_marker = None
                units.append("".join(current_unit))
                current_unit = []
            continue
        if fence_marker is not None:
            current_unit.append(line)
            continue
        if not line.strip():
            if current_unit:
                units.append("".join(current_unit))
                current_unit = []
            units.append(line)
        else:
            current_unit.append(line)
    if current_unit:
        units.append("".join(current_unit))
    units = [unit for unit in units if unit and not unit.isspace()]
    grouped: list[str] = []
    current: list[str] = []
    current_count = 0
    in_fence = False
    for unit in units:
        unit_count = len(unit.split())
        fence_events = len(re.findall(r"(?m)^\s*(```+|~~~+)", unit))
        if current and current_count + unit_count > target_tokens and not in_fence:
            grouped.append("".join(current).strip())
            current = []
            current_count = 0
        current.append(unit)
        current_count += unit_count
        if fence_events % 2:
            in_fence = not in_fence
    if current:
        grouped.append("".join(current).strip())

    windows: list[str] = []
    previous_tokens: list[str] = []
    for group in grouped:
        group_tokens = group.split()
        if not windows:
            windows.append(group)
        else:
            carry = previous_tokens[-overlap:]
            windows.append(" ".join(carry + group_tokens) if carry else group)
        previous_tokens = group_tokens
    return [
        Chunk(f"{section.id}::{index}", section.id, index, text, len(text.split()))
        for index, text in enumerate(windows)
    ]


def build_records(files: Iterable[Path]) -> tuple[list[ParsedPage], list[Chunk]]:
    guide_root = SNAPSHOT_ROOT / "apps" / "docs" / "content" / "guides"
    guides = [path for path in files if "_partials" not in path.parts]
    pages = [parse_mdx_page(path, guide_root) for path in guides]
    all_chunks = [
        chunk
        for page in pages
        for section in page.sections
        for chunk in _split_long_section(section)
    ]
    return pages, all_chunks


def _all_sections(pages: Iterable[ParsedPage]) -> list[Section]:
    return [section for page in pages for section in page.sections]


def rebuild_database(pages: list[ParsedPage], chunks: list[Chunk], database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS embedding_map;
            DROP TABLE IF EXISTS chunks;
            DROP TABLE IF EXISTS sections;
            CREATE TABLE sections (
                id TEXT PRIMARY KEY,
                page_path TEXT NOT NULL,
                heading_path TEXT NOT NULL,
                title TEXT NOT NULL,
                body_md TEXT NOT NULL,
                source_url TEXT NOT NULL
            );
            CREATE TABLE chunks (
                id TEXT PRIMARY KEY,
                section_id TEXT NOT NULL REFERENCES sections(id),
                ord INTEGER NOT NULL,
                text TEXT NOT NULL,
                token_count INTEGER NOT NULL
            );
            CREATE INDEX chunks_section_id_idx ON chunks(section_id);
            """
        )
        connection.executemany(
            "INSERT INTO sections VALUES (?, ?, ?, ?, ?, ?)",
            [
                (s.id, s.page_path, s.heading_path, s.title, s.body_md, s.source_url)
                for s in _all_sections(pages)
            ],
        )
        connection.executemany(
            "INSERT INTO chunks VALUES (?, ?, ?, ?, ?)",
            [(c.id, c.section_id, c.ord, c.text, c.token_count) for c in chunks],
        )
        connection.commit()


def write_sections_list(pages: list[ParsedPage], destination: Path = SECTIONS_PATH) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"{section.id}\t{section.heading_path}"
        for section in sorted(_all_sections(pages), key=lambda item: item.id)
    ]
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_ingest(
    list_sections: bool = False, force_embeddings: bool = False
) -> dict[str, float | int | str | bool | tuple[int, int]]:
    _, files = verify_manifest()
    pages, chunks = build_records(files)
    sections = _all_sections(pages)
    if list_sections:
        write_sections_list(pages)
    rebuild_database(pages, chunks, DATABASE_PATH)
    from app.embeddings import build_embeddings

    embedding_stats = build_embeddings(DATABASE_PATH, force=force_embeddings)
    total_tokens = sum(chunk.token_count for chunk in chunks)
    return {
        "pages": len(pages),
        "sections": len(sections),
        "chunks": len(chunks),
        "avg_tokens_per_chunk": total_tokens / len(chunks) if chunks else 0.0,
        "embedded_chunks": embedding_stats.embedded_chunks,
        "embeddings_reused": embedding_stats.reused,
        "embedding_device": embedding_stats.device,
        "embedding_wall_time_seconds": embedding_stats.wall_time_seconds,
        "embedding_matrix_shape": embedding_stats.matrix_shape,
        "embedding_file_size_bytes": embedding_stats.file_size_bytes,
        "embedding_fingerprint": embedding_stats.fingerprint,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list-sections", action="store_true")
    parser.add_argument(
        "--force-embeddings",
        action="store_true",
        help="rebuild embeddings even when the ordered chunk fingerprint matches",
    )
    args = parser.parse_args(argv)
    try:
        stats = run_ingest(list_sections=args.list_sections, force_embeddings=args.force_embeddings)
    except Exception as exc:
        print(f"ingest failed: {exc}", file=sys.stderr)
        return 1
    print(
        "Ingest complete: "
        f"pages={stats['pages']} sections={stats['sections']} chunks={stats['chunks']} "
        f"avg_tokens_per_chunk={stats['avg_tokens_per_chunk']:.1f}"
    )
    print(
        "Embeddings: "
        f"chunks={stats['embedded_chunks']} reused={stats['embeddings_reused']} "
        f"device={stats['embedding_device']} "
        f"wall_time_seconds={stats['embedding_wall_time_seconds']:.2f} "
        f"shape={stats['embedding_matrix_shape']} "
        f"file_size_bytes={stats['embedding_file_size_bytes']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
