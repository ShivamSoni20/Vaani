"""Find Romanized terms in Hindi passages already returned by hybrid search."""

import re
from itertools import pairwise

# Coarse consonant keys tolerate missing vowel lengths and implicit schwas.
# They select passages only. A match cannot establish a fact.
_GROUPS = {
    "k": "कखक़ख़",
    "g": "गघग़",
    "ch": "चछ",
    "j": "जझज़",
    "t": "टठतथ",
    "d": "डढदधड़ढ़",
    "n": "ङञणनंँ",
    "p": "पफफ़",
    "b": "बभ",
    "m": "म",
    "y": "य",
    "r": "र",
    "l": "लळ",
    "v": "व",
    "s": "शषस",
    "h": "ह",
}
_ROMAN = {c: key for key, letters in _GROUPS.items() for c in letters}

_LETTERS = dict(
    zip(
        "कखगघचछजझटठडढणतथदधनपफबभमयरलवशषसह",
        [
            "k",
            "kh",
            "g",
            "gh",
            "ch",
            "chh",
            "j",
            "jh",
            "t",
            "th",
            "d",
            "dh",
            "n",
            "t",
            "th",
            "d",
            "dh",
            "n",
            "p",
            "ph",
            "b",
            "bh",
            "m",
            "y",
            "r",
            "l",
            "v",
            "sh",
            "sh",
            "s",
            "h",
        ],
        strict=True,
    )
)
_VOWELS = dict(zip("ािीुूेैोौ्", ["a", "i", "i", "u", "u", "e", "ai", "o", "au", "_"], strict=True))


def roman_field(value):
    """Romanize simple Hindi fields. Decline unfamiliar marks or ambiguous clusters."""
    words = []
    for word in value.split():
        syllables = []
        for char in word:
            if char in _LETTERS:
                syllables.append((_LETTERS[char], None))
            elif char in _VOWELS and syllables and syllables[-1][1] is None:
                syllables[-1] = (syllables[-1][0], _VOWELS[char])
            else:
                return None
        parts = []
        for i, (letter, vowel) in enumerate(syllables):
            if vowel is None:
                # Drop the final schwa, and medial schwa before a stressed
                # syllable when the preceding consonant carries a vowel.
                final = i == len(syllables) - 1
                medial = (
                    not final
                    and i > 0
                    and syllables[i - 1][1] != "_"
                    and syllables[i + 1][1] not in (None, "_")
                )
                vowel = "" if final or medial else "a"
            parts.append(letter + ("" if vowel == "_" else vowel))
        words.append("".join(parts).capitalize())
    return " ".join(words) or None


def roman_sentence(sentence):
    """Keep a selected short Hindi sentence intact, including names and digits."""
    vowels = dict(
        zip("अआइईउऊएऐओऔ", ["a", "aa", "i", "ee", "u", "oo", "e", "ai", "o", "au"], strict=True)
    )
    marks = {"ं": "n", "ँ": "n", "।": "."}
    result = []
    parts = re.findall(r"[क-हािीुूेैोौ्]+|.", sentence)
    for i, part in enumerate(parts):
        following = parts[i + 1] if i + 1 < len(parts) else ""
        if part[0] in _LETTERS:
            rendered = roman_field(part)
            if not rendered:
                return None
            text = rendered.lower()
            if part[-1] in _LETTERS and (following in vowels or following in ("ं", "ँ")):
                text += "a"
            if part.endswith("े") and following == "ं":
                text += "i"
            result.append(text)
        elif part in vowels or part in marks:
            result.append(vowels.get(part) or marks[part])
        elif part.isdecimal():
            result.append(str(int(part)))
        elif part.isascii():
            result.append(part)
        else:
            return None
    text = "".join(result).strip()
    return text[:1].upper() + text[1:] if text else None


def keys(text):
    result = set()
    for token in re.findall(r"[a-z]+|[\u0900-\u0963]+", text.casefold()):
        if token.isascii():
            key = re.sub(r"([kgjtdpbs])h", r"\1", token.replace("w", "v"))
            key = re.sub("[aeiou]", "", key)
        else:
            key = "".join(_ROMAN.get(c, "") for c in token)
        if len(key) >= 3 and len(set(key)) >= 3:
            result.add(key)
    return result


def multiline(text):
    return sum(bool(re.search("[ऄ-ह]", line)) for line in text.splitlines()) >= 5


def matches(question, rows):
    """Return the strongest cross-script overlap, breaking ties by dense similarity."""
    terms = keys(question)
    scored = []
    for row in rows:
        if row["dense"] is None or not multiline(row["text"]):
            continue
        common = terms & keys(" ".join(re.findall(r"[\u0900-\u0963]+", row["text"])))
        if common:
            scored.append((sum(map(len, common)), row["dense"], row))
    if not scored:
        return None

    # Prefer a requested table over a passing mention of the same term in prose.
    def priority(item):
        overlap, dense, row = item
        table = re.search(r"\b(matching|match|table)\b", question, re.I) and is_table(row["text"])
        return bool(table), overlap, not is_table(row["text"]), dense

    return max(scored, key=priority)[2]


def compact(text):
    return " ".join(text.split())


def with_antecedent(passage, sentences):
    """A pronoun introducing an explanation may need the preceding definition."""
    result = []
    for sentence in sentences:
        if result and re.match(r"^(?:यह|वह|इसे|इसका|इसकी|उसका|उसकी)\s", sentence):
            pos = passage.find(sentence)
            start = passage.rfind(result[-1], 0, pos)
            if start >= 0 and not passage[start + len(result[-1]) : pos].strip():
                result[-1] = passage[start : pos + len(sentence)]
                continue
        result.append(sentence)
    return result


def is_table(passage):
    return len(re.findall(r"(?m)^[ \t]*\d+\.?(?:\t| *$)", passage)) >= 3


def matching_columns(passage):
    """Separate two lists that both restart at one. Their numbers are not pairings."""
    starts = list(re.finditer(r"(?m)^[ \t]*(\d+)\.\t[ \t]*", passage))
    resets = [i for i, m in enumerate(starts) if m[1] == "1"]
    if len(resets) != 2 or resets[0] or resets[1] < 3:
        return {}
    columns = []
    for group in (starts[: resets[1]], starts[resets[1] :]):
        if any(int(m[1]) != i for i, m in enumerate(group, 1)):
            return {}
        columns.append([compact(passage[m.end() : n.start()]) for m, n in pairwise(group)])
    # The last item of the second column may run into the next section or chunk.
    columns[0].append(compact(passage[starts[resets[1] - 1].end() : starts[resets[1]].start()]))
    last = passage[starts[-1].end() :].partition("।")
    if last[1]:
        columns[1].append(compact(last[0] + "।"))
    return {"terms": columns[0], "possible_definitions": columns[1]}


def blocks(passage):
    """Keep a table with its instructions and isolate signed bylines from verse."""
    parts = re.split(r"(?m)(?=^[ \t]*[—–]\s*[ऄ-ह])", passage)
    if len(parts) > 1:
        return [
            x.strip()
            for part in parts
            for x in re.split(r"(?<=।)\s+|\n(?=[—–])", part)
            if x.strip()
        ]
    # Numbered columns in a PDF can be extracted in column-major order.
    if is_table(passage):
        return [passage.strip()]
    return [s.strip() for s in re.split(r"(?<=[।!?])\s+", passage) if s.strip()]


def asks_why(question):
    return bool(re.search(r"\b(why|kyun|kyon|kyu)\b|क्यों|किस कारण", question, re.I))


def missing_requested_category(question, passage):
    """Require an explicit novel reference for questions asking for a novel."""
    return bool(
        re.search(r"\bnovel\b|उपन्यास", question, re.I)
        and not re.search(r"\bnovel\b|उपन्यास", passage, re.I)
    )


def gives_reason(text):
    return bool(
        re.search(
            r"\b(because|so that|to|for|kyunki|liye|taaki|taki|isliye)\b"
            r"|क्योंकि|ताकि|लिए|लिये|कारण|इसलिए|हेतु",
            text,
            re.I,
        )
    )


def byline(question, passage):
    if not re.search(r"\b(poet|kavi|author|writer)\b|(?:कवि|लेखक)(?=\s|[?।]|$)", question, re.I):
        return None
    if not re.search(r"\b(who|kaun)\b|कौन", question, re.I):
        return None
    names = re.findall(r"(?m)^[ \t]*[—–][ \t]*([ऄ-ॣ]+(?:[ \t]+[ऄ-ॣ]+){1,4})[ \t]*$", passage)
    return names[0] if len(names) == 1 else None


def solved_example(passage):
    """An isolated completed word following a column of spaced letter groups."""
    lines = [line.strip() for line in passage.splitlines() if line.strip()]
    groups = []
    for line in lines:
        words = line.split()
        if len(words) >= 2 and all(re.fullmatch("[ऄ-ह][ा-ौ]?", w) for w in words):
            groups.append(words)
            continue
        if (
            len(groups) >= 3
            and re.fullmatch(r"[\u0900-\u0963]{3,}", line)
            and sorted(re.findall("[ऄ-ह]", line)) == sorted(w[0] for w in groups[0])
        ):
            return line
        groups = []
    return None


def layout_hint(question, passage):
    """Show the reader which part of a column or signature belongs to the question."""
    if name := byline(question, passage):
        return {"heading": compact(" ".join(passage.splitlines()[:2])), "signature": name}
    if re.search(r"\b(word|shabd)\b|शब्द", question, re.I) and (word := solved_example(passage)):
        return {"filled_word_after_letter_groups": word}
    if re.search(r"\b(matching|match)\b|मिलान", question, re.I):
        return matching_columns(passage)
    return {}


def requested_field(question, passage):
    """Only extract a signed name for a matching title or a unique first example."""
    hint = layout_hint(question, passage)
    if "signature" in hint and keys(question) & keys(hint["heading"]):
        return "author", hint["signature"]
    if "filled_word_after_letter_groups" in hint and re.search(
        r"\b(first|pehla)\b|पहला", question, re.I
    ):
        return "word", hint["filled_word_after_letter_groups"]
    return None


def retry_context(question, passage):
    """Keep the closest sentence and an adjacent explanation for a second draft."""
    hint = layout_hint(question, passage)
    if "signature" in hint:
        return hint["heading"] + "\n— " + hint["signature"]
    if "filled_word_after_letter_groups" in hint:
        return hint["filled_word_after_letter_groups"]
    if is_table(passage):
        # A question about a quantity in a matching exercise needs the definition,
        # not the number assigned to that definition in the list.
        return re.sub(r"(?m)^[ \t]*\d+\.[ \t]+", "", passage)
    parts = blocks(passage)
    terms = keys(question)
    overlap = [len(terms & keys(s)) for s in parts]
    if not any(overlap):
        return passage
    index = overlap.index(max(overlap))
    return " ".join(parts[index : index + 2])
