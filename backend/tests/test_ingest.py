"""Tests for MDX parsing and section identity."""

from pathlib import Path

from app.ingest import _split_long_section, parse_mdx_page


def test_page_intro_hierarchy_and_duplicate_heading_slugs(tmp_path: Path) -> None:
    guide_root = tmp_path / "guides"
    page = guide_root / "auth" / "passwords.mdx"
    page.parent.mkdir(parents=True)
    page.write_text(
        "---\ntitle: Password help\ndescription: Help\n---\n"
        "Intro text.\n## Reset password\nReset instructions.\n"
        "### Email\nEmail instructions.\n## Reset password\nMore instructions.\n",
        encoding="utf-8",
    )

    parsed = parse_mdx_page(page, guide_root)

    assert [section.id for section in parsed.sections] == [
        "supabase/auth/passwords#passwords",
        "supabase/auth/passwords#reset-password",
        "supabase/auth/passwords#email",
        "supabase/auth/passwords#reset-password-2",
    ]
    assert parsed.sections[0].title == "Password help"
    assert parsed.sections[2].heading_path == "Password help > Reset password > Email"


def test_chunking_overlaps_without_splitting_fenced_code(tmp_path: Path) -> None:
    from app.ingest import Section

    body = ("intro words here\n\n" * 180) + "```ts\n" + ("const x = 1;\n" * 80) + "```\n"
    section = Section("supabase/a#b", "a", "A > B", "B", body, "https://example.test")

    chunks = _split_long_section(section, target_tokens=100, overlap=20)

    assert len(chunks) > 1
    assert all(chunk.section_id == section.id for chunk in chunks)
    assert all(chunk.token_count == len(chunk.text.split()) for chunk in chunks)
    code_chunks = [chunk for chunk in chunks if "```ts" in chunk.text]
    assert len(code_chunks) == 1
    assert code_chunks[0].text.count("```") == 2

