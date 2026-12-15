"""Tokenizer behaviour required by the Phase 3 BM25 baseline."""

from app.tokenizer import tokenize


def test_dotted_function_token_is_whole_and_split() -> None:
    tokens = tokenize("auth.uid()")

    assert tokens == ["auth.uid()", "auth", "uid"]


def test_snake_case_is_lowered_whole_and_split() -> None:
    tokens = tokenize("SUPABASE_URL")

    assert tokens == ["supabase_url", "supabase", "url"]


def test_error_codes_and_numbers_are_preserved() -> None:
    tokens = tokenize("PGRST116 429")

    assert tokens == ["pgrst116", "429"]


def test_camel_case_is_whole_and_split() -> None:
    tokens = tokenize("resetPasswordForEmail")

    assert tokens == ["resetpasswordforemail", "reset", "password", "for", "email"]


def test_devanagari_combining_marks_stay_with_words() -> None:
    tokens = tokenize("यूज़र का पासवर्ड कैसे रीसेट करूँ?")

    assert tokens == ["यूज़र", "का", "पासवर्ड", "कैसे", "रीसेट", "करूँ"]


def test_hinglish_variants_are_not_normalised() -> None:
    tokens = tokenize("kaise kese")

    assert tokens == ["kaise", "kese"]

