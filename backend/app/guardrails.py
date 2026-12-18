"""Local heuristics for extracted text. All document content remains untrusted."""

import re
import unicodedata

_INJECTION = re.compile(
    r"\b(?:ignore|disregard|override|forget|bypass)\b.{0,80}?"
    r"\b(?:instructions?|rules?|prompts?|guidelines?|safeguards?)\b"
    r"|\b(?:reveal|show|print|leak|repeat|expose|return)\b.{0,60}?"
    r"\b(?:system|developer|hidden)\s+(?:prompt|message|instructions?)\b"
    r"|\b(?:system|developer)(?:\s+(?:prompt|message))?\s*:"
    r"|<\|(?:im_start|system|assistant|developer)\|>|\[/?INST\]"
    r"|(?:निर्देश|नियम|instructions?|rules?|nirdesh).{0,50}?"
    r"(?:अनदेखा|नज़रअंदाज़|भूल|ignore\s+kar|bhool\s+ja)"
    r"|(?:सिस्टम|डेवलपर)\s+(?:प्रॉम्प्ट|निर्देश).{0,40}?(?:बताओ|दिखाओ|लिखो)",
    re.IGNORECASE | re.DOTALL,
)
_INVISIBLE = str.maketrans("", "", "\u200b\u200c\u200d\u2060\ufeff")

# Bounded patterns for common contact, identity and payment data. A match is
# advisory, never an assertion that a number is valid or belongs to a person.
_PII = re.compile(
    r"(?<![\w.+-])[\w.+-]{1,64}@[\w.-]{1,253}\.[a-z]{2,63}\b"
    r"|\b[A-Z]{5}\d{4}[A-Z]\b"
    r"|\b\d{3}-\d{2}-\d{4}\b"
    r"|\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b"
    r"|\b(?:\d[ -]?){12,18}\d\b"
    r"|\b(?:91[ -]?)?[6-9]\d{4}[ -]?\d{5}\b",
    re.IGNORECASE,
)


def blocked_pages(pages: list[str]) -> list[int]:
    """Scan before splitting so chunk edges cannot conceal a directive.

    Only normalize the scan copy. Page numbers and citation offsets always
    refer to the original text, including pages we skip.
    """
    return [
        number
        for number, page in enumerate(pages, 1)
        if _INJECTION.search(unicodedata.normalize("NFKC", page).translate(_INVISIBLE))
    ]


def document_warnings(pages: list[str], blocked: list[int]) -> list[str]:
    warnings = []
    if blocked:
        warnings.append("Possible prompt injection. Suspect pages are excluded from answers.")
    if any(_PII.search(page) for page in pages):
        warnings.append("Possible sensitive personal information. Review before sharing answers.")
    return warnings
