"""Local evidence tools. The caller owns the library lock and any answer generation."""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Self
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app import library
from app.guardrails import blocked_pages

Query = Annotated[str, Field(min_length=1, max_length=500)]


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchInput(Arguments):
    query: Query
    document_id: UUID | None = None
    limit: int = Field(default=5, ge=1, le=5, strict=True)


class SummaryInput(Arguments):
    document_id: UUID


class PageInput(SummaryInput):
    page: int = Field(ge=1, strict=True)


class ComparisonInput(Arguments):
    query: Query
    document_ids: list[UUID] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def distinct(self) -> Self:
        if self.document_ids[0] == self.document_ids[1]:
            raise ValueError("Choose two different documents.")
        return self


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    document_id: str = Field(pattern="^[a-f0-9]{32}$")
    name: str
    page: int = Field(ge=1)
    text: str


class Chunk(Page):
    id: str
    start: int = Field(ge=0)
    end: int
    score: float | None
    bm25: float | None
    dense: float | None

    @model_validator(mode="after")
    def valid_offsets(self) -> Self:
        if self.end - self.start != len(self.text) or not self.text.strip():
            raise ValueError("Invalid passage offsets.")
        return self


def search_documents(query: str, document_id: UUID | None = None, limit: int = 5) -> list[dict]:
    return library.retrieve(query, document_id.hex if document_id else None)[:limit]


def _document(document_id: UUID) -> tuple[str, list[str]]:
    directory = library.ROOT / document_id.hex
    try:
        meta = json.loads((directory / "meta.json").read_text(encoding="utf8"))
        return meta["name"], library._pages(directory)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Document unavailable.") from exc


def fetch_page(document_id: UUID, page: int) -> dict:
    name, pages = _document(document_id)
    if not 1 <= page <= len(pages):
        raise HTTPException(404, "Page unavailable.")
    text = pages[page - 1]
    if blocked_pages([text]):
        raise HTTPException(403, "This page was excluded by document screening.")
    return dict(document_id=document_id.hex, name=name, page=page, text=text)


def _sample(indices: Sequence[int]) -> list[int]:
    """Choose at most five positions, including both ends."""
    if len(indices) <= 5:
        return list(indices)
    return [indices[round(i * (len(indices) - 1) / 4)] for i in range(5)]


def summarize_document(document_id: UUID) -> list[dict]:
    """Select page-spanning evidence without fabricating similarity scores."""
    name, pages = _document(document_id)
    blocked = blocked_pages(pages)
    # Revisit the chunk iterator instead of storing all chunks of a large file.
    first_per_page = {}
    count = 0
    for row in library.chunks(document_id.hex, pages, blocked):
        first_per_page.setdefault(row["page"], count)
        count += 1
    selected = set(_sample(list(first_per_page.values())))
    # Also cover the end and interior of long documents with very few pages.
    for index in reversed(_sample(range(count))):
        if len(selected) == 5:
            break
        selected.add(index)
    return [
        dict(row, name=name, score=None, bm25=None, dense=None)
        for i, row in enumerate(library.chunks(document_id.hex, pages, blocked))
        if i in selected
    ]


def compare_documents(query: str, document_ids: list[UUID]) -> list[dict]:
    """Interleave per-document rankings. A comparison needs evidence from both sides."""
    left, right = (search_documents(query, doc) for doc in document_ids)
    return [row for pair in zip(left, right, strict=False) for row in pair][:5]


@dataclass(frozen=True)
class Tool:
    input_model: type[Arguments]
    output: TypeAdapter
    execute: Callable[..., dict | list[dict]]

    def __call__(self, **kwargs) -> dict | list[dict]:
        args = self.input_model.model_validate(kwargs)
        result = self.execute(**args.model_dump())
        return self.output.dump_python(self.output.validate_python(result))


_CHUNKS = TypeAdapter(list[Chunk])
TOOLS = {
    "search_documents": Tool(SearchInput, _CHUNKS, search_documents),
    "fetch_page": Tool(PageInput, TypeAdapter(Page), fetch_page),
    "summarize_document": Tool(SummaryInput, _CHUNKS, summarize_document),
    "compare_documents": Tool(ComparisonInput, _CHUNKS, compare_documents),
}


def call(name: str, **kwargs) -> dict | list[dict]:
    if name not in TOOLS:
        raise ValueError("Unknown document tool.")
    return TOOLS[name](**kwargs)
