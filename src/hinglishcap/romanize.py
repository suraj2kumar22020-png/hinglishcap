"""Devanagari -> natural Roman Hinglish conversion.

No external dependencies. Latin/English tokens, numbers and punctuation
pass through unchanged, so code-switched speech ("video mein subscribe
karo") keeps its English words exactly as spoken.
"""
from __future__ import annotations

import re
import unicodedata

# Common words whose creator-style Roman spelling differs from a strict
# phonetic transliteration. Keys are Devanagari, values Roman Hinglish.
OVERRIDES = {
    "है": "hai", "हैं": "hain", "नहीं": "nahi", "क्या": "kya",
    "में": "mein", "मैं": "main", "भी": "bhi", "और": "aur",
    "अच्छा": "achha", "अच्छी": "achhi", "बहुत": "bahut",
    "दोस्तों": "doston", "दोस्त": "dost", "करो": "karo",
    "करना": "karna", "होगा": "hoga", "हो": "ho", "तो": "to",
    "ये": "ye", "यह": "yeh", "वो": "wo", "वह": "wah",
    "कैसे": "kaise", "क्यों": "kyun", "कब": "kab", "कहाँ": "kahan",
    "अभी": "abhi", "फिर": "phir", "सब": "sab", "लोग": "log",
    "बात": "baat", "आज": "aaj", "कल": "kal", "नाम": "naam",
    "काम": "kaam", "देखो": "dekho", "सुनो": "suno",
    "बताओ": "batao", "जानते": "jaante", "चाहिए": "chahiye",
    "मुझे": "mujhe", "तुम": "tum", "आप": "aap", "हम": "hum",
    "मेरा": "mera", "मेरी": "meri", "तेरा": "tera",
    "इस": "is", "उस": "us", "एक": "ek", "दो": "do",
    "तीन": "teen", "चार": "chaar", "पाँच": "paanch",
    "ठीक": "theek", "सही": "sahi", "गलत": "galat",
    "धन्यवाद": "dhanyavaad", "नमस्ते": "namaste",
    "कृपया": "kripya", "ज़रूर": "zaroor", "जरूर": "zaroor",
    "शुरू": "shuru", "खत्म": "khatm", "पूरा": "poora",
    "थोड़ा": "thoda", "ज़्यादा": "zyada", "ज्यादा": "zyada",
    "कुछ": "kuchh", "कभी": "kabhi", "हमें": "humein",
    "उन्हें": "unhein", "इन्हें": "inhein", "किसी": "kisi",
    "ऐसा": "aisa", "वैसा": "waisa", "जैसा": "jaisa",
    "रहा": "raha", "रही": "rahi", "रहे": "rahe",
    "गया": "gaya", "गई": "gayi", "आया": "aaya",
    "दिया": "diya", "लिया": "liya", "किया": "kiya",
    "हुआ": "hua", "बनाएंगे": "banayenge", "कैसा": "kaisa",
    "लगा": "laga", "बनाना": "banana", "देखना": "dekhna", "हुई": "hui", "हुए": "hue",
}

_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "ऑ": "o", "ऍ": "e",
}
_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॉ": "o", "ॅ": "e",
}
_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h",
    # nukta forms (precomposed)
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "d",
    "ढ़": "dh", "फ़": "f",
}
_HALANT = "्"
_NUKTA = "़"
_ANUSVARA = "ं"
_CHANDRABINDU = "ँ"
_VISARGA = "ः"
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _romanize_word(word: str) -> str:
    if word in OVERRIDES:
        return OVERRIDES[word]
    if not any("\u0900" <= ch <= "\u097f" for ch in word):
        return word  # Latin / English / number token: untouched

    out: list[str] = []
    i = 0
    n = len(word)
    # Track whether last emitted syllable ended in inherent 'a' so we can
    # apply final-schwa deletion (किताब -> kitaab, not kitaaba).
    last_inherent = False
    while i < n:
        ch = word[i]
        # consonant + optional nukta
        pair = word[i:i + 2]
        if pair in _CONSONANTS:
            base, step = _CONSONANTS[pair], 2
        elif ch in _CONSONANTS:
            base, step = _CONSONANTS[ch], 1
            if i + 1 < n and word[i + 1] == _NUKTA:
                nukta_map = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z",
                             "ड": "d", "ढ": "dh", "फ": "f"}
                base = nukta_map.get(ch, base)
                step = 2
        else:
            base, step = None, 1

        if base is not None:
            i += step
            if i < n and word[i] == _HALANT:
                out.append(base)
                last_inherent = False
                i += 1
            elif i < n and word[i] in _MATRAS:
                out.append(base + _MATRAS[word[i]])
                last_inherent = False
                i += 1
            else:
                out.append(base + "a")
                last_inherent = True
            continue
        if ch in _VOWELS:
            out.append(_VOWELS[ch])
            last_inherent = False
            i += 1
            continue
        if ch in (_ANUSVARA, _CHANDRABINDU):
            nxt = word[i + 1] if i + 1 < n else ""
            out.append("m" if nxt in "पफबभम" else "n")
            last_inherent = False
            i += 1
            continue
        if ch == _VISARGA:
            out.append("h")
            last_inherent = False
            i += 1
            continue
        if ch == "।":
            out.append(".")
            i += 1
            continue
        out.append(ch)
        last_inherent = False
        i += 1

    result = "".join(out)
    # Final schwa deletion: drop trailing inherent 'a' when the word has
    # another vowel before it (राम -> ram, समय -> samay). Keep it for
    # short words like न (na) handled by overrides mostly.
    if last_inherent and result.endswith("a") and len(result) > 2:
        stem = result[:-1]
        if any(v in stem for v in "aeiou"):
            result = stem
    return result


_TOKEN_RE = re.compile(r"([\s,;:!?।\"'()\[\]{}—–\-/]+)")


def devanagari_to_roman(text: str) -> str:
    """Convert Devanagari text to Roman Hinglish, preserving English."""
    text = unicodedata.normalize("NFC", text).translate(_DIGITS)
    parts = _TOKEN_RE.split(text)
    return "".join(
        part if _TOKEN_RE.fullmatch(part or " ") else _romanize_word(part)
        for part in parts
    )


def contains_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)
