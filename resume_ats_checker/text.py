"""Plain text helpers: normalising, counting, finding phrases.

Everything here works on plain text or Markdown. That is deliberate.
Most applicant tracking systems read a resume by pulling text out of it,
so checking the text is checking roughly what the system sees.
"""

import re
import unicodedata

WORD_RE = re.compile(r"[a-z0-9][a-z0-9+#./-]*")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s-]?)?(?:\d[\s-]?){7,14}\d")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s)]+", re.IGNORECASE)
BULLET_RE = re.compile(r"^\s*(?:[-*+•·]|\d+[.)])\s+(.*\S)\s*$")


def normalise(text):
    """Lowercase, fold accents and curly punctuation, tidy whitespace."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    replacements = {
        "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u00a0": " ",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.lower()


def tokens(text):
    """Word tokens from normalised text, punctuation trimmed off."""
    out = []
    for raw in WORD_RE.findall(normalise(text)):
        token = raw.strip("./-")
        if token:
            out.append(token)
    return out


def stem(word):
    """Very light stemming so plurals and verb endings still match.

    This is not a real stemmer. It only folds the endings that turn up
    constantly between a job advert and a resume: estimates/estimating,
    reports/reporting, skills/skill. Short words are left alone, and so
    are words where folding would do damage, like "business".
    """
    w = word
    if len(w) <= 3:
        return w
    if w.endswith("'s"):
        w = w[:-2]
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("ing") and len(w) > 5:
        w = w[:-3]
        if w.endswith("e"):
            pass
        elif len(w) > 3 and w[-1] == w[-2]:
            w = w[:-1]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
        if len(w) > 3 and w[-1] == w[-2]:
            w = w[:-1]
    elif w.endswith("es") and len(w) > 4 and not w.endswith("ss"):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    return w


def stemmed_tokens(text):
    return [stem(t) for t in tokens(text)]


def count_phrase(text, phrase):
    """How many times a phrase appears, on word boundaries.

    Hyphens and spaces are treated as the same separator, so
    "take-off" matches "take off". A trailing plural s on the last word
    also matches, so "variation order" matches "variation orders".
    """
    haystack = " " + re.sub(r"[^a-z0-9+#]+", " ", normalise(text)) + " "
    needle = re.sub(r"[^a-z0-9+#]+", " ", normalise(phrase)).strip()
    if not needle:
        return 0
    pattern = r"(?<!\S)" + re.escape(needle).replace(r"\ ", r"\s+") + r"s?(?!\S)"
    return len(re.findall(pattern, haystack))


def bullets(text):
    """The text of every bullet line, marker stripped."""
    found = []
    for line in text.splitlines():
        match = BULLET_RE.match(line)
        if match:
            found.append(match.group(1).strip())
    return found


def word_count(text):
    return len(tokens(text))


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    return [p.strip() for p in parts if len(p.strip()) > 1]
