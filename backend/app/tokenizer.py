"""Code-aware, Devanagari-safe tokenization for TriQuery BM25."""

from __future__ import annotations

import re
import unicodedata

CAMEL_PARTS = re.compile(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|[A-Z]+|\d+")


def _is_word_character(character: str) -> bool:
    category = unicodedata.category(character)
    return character == "_" or category[0] in {"L", "M", "N"}


def _scan_raw_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    index = 0
    while index < len(text):
        if not _is_word_character(text[index]):
            index += 1
            continue

        start = index
        index += 1
        while index < len(text):
            character = text[index]
            if _is_word_character(character):
                index += 1
                continue
            if (
                character == "."
                and index + 1 < len(text)
                and _is_word_character(text[index + 1])
            ):
                index += 1
                continue
            if character == "(" and index + 1 < len(text) and text[index + 1] == ")":
                index += 2
            break
        tokens.append(text[start:index])
    return tokens


def _identifier_parts(raw_token: str) -> list[str]:
    base = raw_token[:-2] if raw_token.endswith("()") else raw_token
    pieces = re.split(r"[._]+", base)
    parts: list[str] = []
    for piece in pieces:
        if not piece:
            continue
        has_camel_boundary = bool(re.search(r"[a-z][A-Z]", piece))
        if has_camel_boundary:
            parts.extend(match.group(0).lower() for match in CAMEL_PARTS.finditer(piece))
        else:
            parts.append(piece.lower())
    return parts


def tokenize(text: str) -> list[str]:
    """Tokenize text without normalising Hinglish spellings.

    Code-like identifiers are emitted whole in lowercase. Dotted, snake_case,
    function-call, and camelCase identifiers additionally emit their component
    parts. Unicode combining marks remain attached, keeping Devanagari words
    intact. Numbers and alphanumeric error codes are preserved.
    """

    output: list[str] = []
    for raw_token in _scan_raw_tokens(text):
        whole = raw_token.lower()
        output.append(whole)
        code_like = (
            "." in raw_token
            or "_" in raw_token
            or raw_token.endswith("()")
            or bool(re.search(r"[a-z][A-Z]", raw_token))
        )
        if not code_like:
            continue
        for part in _identifier_parts(raw_token):
            if part != whole:
                output.append(part)
    return output

