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
    "प्यार": "pyar", "दिल": "dil", "ज़िंदगी": "zindagi", "दुनिया": "duniya",
    "पानी": "paani", "खाना": "khaana", "जाना": "jaana", "आना": "aana",
    "करता": "karta", "करती": "karti", "समझ": "samajh", "समझना": "samajhna",
    "सोच": "soch", "सोचना": "sochna", "जानता": "jaanta", "बोलो": "bolo",
    "बोलना": "bolna", "कहो": "kaho", "कहना": "kehna", "लेकिन": "lekin",
    "क्योंकि": "kyunki", "मगर": "magar", "वाला": "waala", "वाली": "waali",
    "अंदर": "andar", "बाहर": "baahar", "ऊपर": "upar", "नीचे": "neeche",
    "आगे": "aage", "पीछे": "peeche", "साथ": "saath", "बिना": "bina",
    "पता": "pata", "जल्दी": "jaldi", "धीरे": "dheere", "अब": "ab",
    "यहाँ": "yahan", "वहाँ": "wahan", "कौन": "kaun", "चीज़": "cheez",
    "बंद": "band", "अच्छे": "achhe", "बुरा": "bura", "मुश्किल": "mushkil",
    "आसान": "aasaan", "सच": "sach", "झूठ": "jhooth", "सपना": "sapna",
    "रात": "raat", "सुबह": "subah", "शाम": "shaam", "घर": "ghar",
    "शहर": "shehar", "रास्ता": "raasta", "गाड़ी": "gaadi", "मतलब": "matlab",
    "बिल्कुल": "bilkul", "शायद": "shayad", "खुश": "khush",
    "क्षत्रिय": "kshatriya", "क्षमा": "kshama", "अक्षर": "akshar",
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
# Common consonant clusters romanized the way creators write them. Keys are the
# Devanagari sequence consonant + halant + consonant, so a lookup happens only on
# an explicit virama, never inside a normal CV sequence.
_CONJUNCTS = {
    "ज" + _HALANT + "ञ": "gy", "क" + _HALANT + "ष": "ksh",
    "त" + _HALANT + "र": "tr", "श" + _HALANT + "र": "shr",
    "द" + _HALANT + "य": "dy", "द" + _HALANT + "व": "dv",
    "द" + _HALANT + "ध": "ddh", "द" + _HALANT + "म": "dm",
    "ह" + _HALANT + "म": "hm", "ह" + _HALANT + "न": "hn",
    "ट" + _HALANT + "ट": "tt", "ड" + _HALANT + "ड": "dd",
    "क" + _HALANT + "क": "kk", "च" + _HALANT + "च": "chch",
    "त" + _HALANT + "त": "tt", "प" + _HALANT + "त": "pt",
    "स" + _HALANT + "त": "st", "स" + _HALANT + "प": "sp",
    "स" + _HALANT + "क": "sk", "ष" + _HALANT + "ट": "sht",
    "ष" + _HALANT + "ठ": "shth", "न" + _HALANT + "य": "ny",
    "न" + _HALANT + "द": "nd", "म" + _HALANT + "ब": "mb",
    "म" + _HALANT + "प": "mp", "न" + _HALANT + "त": "nt",
    "र" + _HALANT + "म": "rm", "र" + _HALANT + "ग": "rg",
    "र" + _HALANT + "च": "rch", "र" + _HALANT + "ट": "rt",
    "र" + _HALANT + "ड": "rd", "र" + _HALANT + "त": "rt",
    "र" + _HALANT + "द": "rd", "र" + _HALANT + "ध": "rdh",
    "र" + _HALANT + "न": "rn", "र" + _HALANT + "प": "rp",
    "र" + _HALANT + "ब": "rb", "र" + _HALANT + "य": "ry",
    "र" + _HALANT + "व": "rv", "र" + _HALANT + "ष": "rsh",
    "र" + _HALANT + "ह": "rh", "ल" + _HALANT + "क": "lk",
    "ल" + _HALANT + "प": "lp", "ल" + _HALANT + "ल": "ll",
    "ल" + _HALANT + "म": "lm",
}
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
                conj_key = ch + _HALANT + (word[i + 1] if i + 1 < n else "")
                if conj_key in _CONJUNCTS:
                    out.append(_CONJUNCTS[conj_key])
                    last_inherent = False
                    i += 2
                    if i < n and word[i] in _MATRAS:
                        out.append(_MATRAS[word[i]])
                        i += 1
                    continue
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
    # ZWJ / ZWNJ shape conjuncts visually; they carry no sound of their own.
    text = text.replace("\u200d", "").replace("\u200c", "")
    parts = _TOKEN_RE.split(text)
    return "".join(
        part if _TOKEN_RE.fullmatch(part or " ") else _romanize_word(part)
        for part in parts
    )


def contains_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)
