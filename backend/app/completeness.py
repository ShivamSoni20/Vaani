"""Deterministic checks for reviewed synthetic reference facts.

Checks establish presence of required facts, not absence of extra claims.
"""

import re
import unicodedata

# Each group is required. Alternatives cover common English and Hindi renderings.
FACTS = {
    "S01": [r"\b6\b|six|chhe|छह|छः"],
    "S02": [r"\b90\b|ninety", r"minutes?|minat|मिनट"],
    "S03": [r"\b5\s*p\.?m\.?|five\s*p\.?m\.?|पाँच बजे"],
    "S04": [r"\b14\b|fourteen|chaudah|चौदह", r"days?|din|दिन"],
    "S05": [r"\b800\b|eight hundred|aath sau|आठ सौ", r"rupees?|rupay[ae]|रुप|₹"],
    "S06": [r"\b48\b|forty.eight|adtalis|अड़तालीस", r"hours?|ghant[ae]|घंट"],
    "H01": [r"\b15\b|fifteen|pandrah|पंद्रह|पन्द्रह", r"minutes?|minat|मिनट"],
    "H02": [r"green|hara|hare|हरा|हरे"],
    "H03": [r"\b4\b|four|chaar|चार"],
    "H04": [r"\b21\b|twenty.one|ikkees|इक्कीस", r"days?|din|दिन"],
    "H05": [r"\b6\b|six|chhe|छह|छः", r"days?|din|दिन", r"before|pehle|पहले"],
    "H06": [r"\b5\b|five|paanch|पाँच|पांच"],
    # All three questions ask for the building only.
    "H07": [r"science|vigyan|विज्ञान", r"building|bhavan|bhawan|भवन"],
    "H08": [r"\b3\b|three|teen|तीन", r"minutes?|minat|मिनट"],
    "H09": [r"closing|samapan|samapn|समापन"],
    "F01": [r"sky|aakash|aakashe|akash|आकाश"],
    "F02": [r"compassion|kindness|dya|daya|दया"],
    "F03": [r"patriotism|desh.?bhakti|desabhakti|देशभक्ति|देशभक्"],
    "F04": [r"\b(3|three|teen)\b|तीन"],
    "F05": [r"rhythm|lay[a]?|लय", r"beauty|saundary[a]?|सौंदर्य|सौन्दर्य"],
    "F06": [r"blow(ing)?|ph?[ou]+n?k|f[uo]+n?k|फूँक|फूंक", r"mouth|mukh|mo?un?h|मुँह|मुंह"],
    "F07": [r"maha.?sagar|महासागर"],
    "F08": [r"bankim|बंकिम", r"chandra|चन्द्र|चंद्र", r"chatt?opadhyay|chatterjee|चट्?ट?ोपाध्याय"],
    "F09": [r"ma+khana?la+l|माखनलाल", r"chaturvedi|चतुर्वेदी"],
    # Frozen synthetic observatory reference facts. One required group per concept.
    "N01": [r"east(ern)?|poo?rav|purab|poorv|purv|पूर्व|पूरब"],
    "N02": [r"\b22\b|twenty[ -]two|ba+i+s|बाईस", r"minutes?|mins?|minat|मिनट"],
    "N03": [r"\b2\b|two|twice|do (ba+r|turns?|mauke)|दो"],
    "N04": [
        r"information|info|suchna|soochna|सूचना",
        r"desk|office|room|counter|kaksh|कक्ष|कमर|डेस्क",
    ],
    "N05": [r"\b12\b|twelve|barah|बारह", r"days?|din|दिन"],
    "N06": [r"wednesdays?|budh[wv]a+r|बुधवार"],
    "N07": [r"red|la+l|लाल"],
    "N08": [r"\b7\b|seven|sa+t|सात"],
    "N09": [r"\b18(th)?\b|eighteen(th)?|atharah|अठारह", r"oct(ober)?|aktubar|अक्टूबर"],
}


def score(case_id, answer, refused=False):
    """Return null for unsupported intents and a strict fact-presence score otherwise."""
    groups = FACTS.get(case_id)
    if groups is None:
        return None
    if refused:
        return False
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in answer)
    return all(
        re.search(rf"(?<![a-z])(?:{pattern})(?![a-z])", text, re.I) is not None
        for pattern in groups
    )
