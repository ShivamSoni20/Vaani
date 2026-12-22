"""Localize unit words on verified claims without converting values or editing sources."""

import re

# Singular Hindi, plural Hindi, singular Roman Hindi, plural Roman Hindi.
_UNITS = {
    "second": ("सेकंड", "सेकंड", "second", "second"),
    "minute": ("मिनट", "मिनट", "minat", "minat"),
    "hour": ("घंटा", "घंटे", "ghanta", "ghante"),
    "day": ("दिन", "दिन", "din", "din"),
    "week": ("हफ़्ता", "हफ़्ते", "hafta", "hafte"),
    "month": ("महीना", "महीने", "mahina", "mahine"),
    "year": ("साल", "साल", "saal", "saal"),
    "rupee": ("रुपया", "रुपये", "rupaya", "rupaye"),
    "percent": ("प्रतिशत", "प्रतिशत", "pratishat", "pratishat"),
    "kilogram": ("किलोग्राम", "किलोग्राम", "kilogram", "kilogram"),
    "gram": ("ग्राम", "ग्राम", "gram", "gram"),
    "liter": ("लीटर", "लीटर", "litre", "litre"),
    "kilometer": ("किलोमीटर", "किलोमीटर", "kilometre", "kilometre"),
    "meter": ("मीटर", "मीटर", "metre", "metre"),
}
_ALIASES = {
    "hr": "hour",
    "min": "minute",
    "sec": "second",
    "litre": "liter",
    "kilometre": "kilometer",
    "metre": "meter",
}
_VALUE_UNIT = re.compile(
    r"(?<![\w.])(?P<value>\d+(?:[.,]\d+)*)[ \t\u00a0]*(?P<unit>"
    + "|".join(_UNITS | _ALIASES)
    + r")s?\b(?![-/]\w)",
    re.IGNORECASE,
)


def render_units(text: str, style: str) -> str:
    """Change only numeric unit phrases. Preserve digits, clock times and technical symbols."""
    if style not in ("Hindi", "Hinglish"):
        return text

    def replace(match: re.Match) -> str:
        value, unit = match["value"], match["unit"].lower()
        forms = _UNITS[_ALIASES.get(unit, unit)]
        singular = bool(re.fullmatch(r"0*1(?:\.0+)?", value) or value == "१")
        index = (0 if style == "Hindi" else 2) + (0 if singular else 1)
        return f"{value} {forms[index]}"

    return _VALUE_UNIT.sub(replace, text)


def render_fragment(text: str, style: str, source: str) -> str:
    """Give short Hindi-derived Hinglish answers a sentence frame."""
    from app.local_llm import hinglish_ok

    text = render_units(text, style)
    if (
        style == "Hinglish"
        and re.search(r"[\u0900-\u097f]", source)
        and len(text.split()) <= 4
        and re.fullmatch(r"[A-Za-z0-9 ]+", text.strip())
        and not hinglish_ok(text)
    ):
        return f"Iska jawab hai “{text.strip()}”."
    return text
