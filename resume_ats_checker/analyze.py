"""The checker itself: keywords, sections, evidence, basics, score.

The score is out of 100 and every point is accounted for:

- Keyword coverage, 60 points. How much of what the job advert asks
  for, weighted by importance, appears in the resume.
- Sections, 15 points. Summary, experience, skills and education
  headings a parser can find.
- Evidence, 15 points. Bullets with numbers in them, and bullets that
  start with a verb showing work was done.
- Basics, 10 points. Contact details, a sane length, and no formatting
  that tends to break text extraction.

No real applicant tracking system publishes its scoring, and they all
differ. This is a transparent stand-in: useful for spotting gaps, not a
prediction of what any one system will do.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass, field

from .skills import ACTION_VERBS, FILLER, SKILLS, STOPWORDS
from .text import (
    EMAIL_RE,
    PHONE_RE,
    URL_RE,
    bullets,
    count_phrase,
    normalise,
    stem,
    stemmed_tokens,
    tokens,
    word_count,
)

MAX_KEYWORDS = 40
REQUIREMENT_HEADINGS = (
    "requirement", "qualification", "what you", "you will need",
    "must have", "essential", "skills", "experience required",
    "who you are", "about you",
)

SECTION_PATTERNS = {
    "summary": ("summary", "profile", "objective", "about me", "overview"),
    "experience": ("experience", "employment", "work history", "career history"),
    "skills": ("skills", "technical skills", "core competencies", "competencies",
               "tools", "technologies"),
    "education": ("education", "qualifications", "academic"),
    "certifications": ("certification", "certifications", "certificates", "licences",
                       "licenses", "credentials"),
    "languages": ("languages", "language"),
    "projects": ("projects", "portfolio", "selected work"),
}
CORE_SECTIONS = ("summary", "experience", "skills", "education")


@dataclass
class Keyword:
    term: str
    weight: float
    job_count: int
    resume_count: int = 0
    source: str = "known skill"  # or "from the advert"
    matched_as: str = ""

    @property
    def present(self):
        return self.resume_count > 0

    def to_dict(self):
        return {
            "term": self.term,
            "weight": round(self.weight, 2),
            "job_count": self.job_count,
            "resume_count": self.resume_count,
            "present": self.present,
            "source": self.source,
            "matched_as": self.matched_as,
        }


@dataclass
class Report:
    score: float
    keyword_points: float
    section_points: float
    evidence_points: float
    basics_points: float
    keywords: list
    sections_found: list
    sections_missing: list
    checks: list  # (name, passed, detail)
    suggestions: list
    resume_words: int
    job_words: int
    bullet_count: int
    quantified_bullets: int

    @property
    def matched(self):
        return [k for k in self.keywords if k.present]

    @property
    def missing(self):
        return [k for k in self.keywords if not k.present]

    @property
    def coverage(self):
        total = sum(k.weight for k in self.keywords)
        if not total:
            return 0.0
        return sum(k.weight for k in self.matched) / total

    def verdict(self):
        if self.score >= 80:
            return "strong match on paper"
        if self.score >= 65:
            return "decent match, some gaps worth closing"
        if self.score >= 50:
            return "partial match, the advert asks for things the resume does not show"
        return "weak match, rethink whether this role fits before applying"

    def to_dict(self):
        return {
            "score": round(self.score, 1),
            "verdict": self.verdict(),
            "points": {
                "keywords": round(self.keyword_points, 1),
                "sections": round(self.section_points, 1),
                "evidence": round(self.evidence_points, 1),
                "basics": round(self.basics_points, 1),
            },
            "keyword_coverage": round(self.coverage, 3),
            "keywords": [k.to_dict() for k in self.keywords],
            "missing_keywords": [k.term for k in self.missing],
            "sections_found": self.sections_found,
            "sections_missing": self.sections_missing,
            "checks": [
                {"name": name, "passed": passed, "detail": detail}
                for name, passed, detail in self.checks
            ],
            "suggestions": self.suggestions,
            "resume_words": self.resume_words,
            "job_words": self.job_words,
            "bullets": self.bullet_count,
            "quantified_bullets": self.quantified_bullets,
        }


def _requirement_lines(job_text):
    """Lines under a requirements-style heading, until the next heading."""
    lines = job_text.splitlines()
    wanted = []
    inside = False
    for line in lines:
        stripped = line.strip().lstrip("#").strip()
        low = stripped.lower()
        is_heading = bool(stripped) and len(stripped) <= 60 and (
            line.lstrip().startswith("#")
            or stripped.endswith(":")
            or stripped.isupper()
        )
        if is_heading:
            inside = any(h in low for h in REQUIREMENT_HEADINGS)
            continue
        if inside:
            wanted.append(line)
    return "\n".join(wanted)


def extract_keywords(job_text):
    """Pull the terms worth matching out of a job advert.

    Two passes. Known skills from skills.py, matched with their
    aliases, carry full weight. Then frequent content words and word
    pairs the list does not know, at lower weight, so an advert asking
    for something unusual still shows up. Terms under a requirements
    heading and terms the advert repeats count for more.
    """
    if word_count(job_text) < 20:
        raise ValueError("job description is too short to read keywords from")

    requirement_text = _requirement_lines(job_text)
    keywords = []
    covered_stems = set()

    for canonical, aliases in SKILLS.items():
        forms = [canonical] + aliases
        job_count = sum(count_phrase(job_text, form) for form in forms)
        if job_count == 0:
            continue
        in_requirements = sum(
            count_phrase(requirement_text, form) for form in forms
        )
        weight = 2.0 + min(math.log2(job_count + 1), 2.0)
        if in_requirements:
            weight += 1.0
        keywords.append(
            Keyword(term=canonical, weight=weight, job_count=job_count)
        )
        for form in forms:
            covered_stems.update(stem(t) for t in tokens(form))

    # Frequency pass for terms the skill list does not know.
    stems = stemmed_tokens(job_text)
    content = [
        s for s in stems
        if len(s) > 2 and s not in STOPWORDS and s not in FILLER
        and stem(s) not in covered_stems and not s.isdigit()
    ]
    singles = Counter(content)
    pairs = Counter(
        (a, b) for a, b in zip(stems, stems[1:])
        if a in singles and b in singles
    )
    req_stems = set(stemmed_tokens(requirement_text))

    discovered = []
    for (a, b), count in pairs.items():
        if count >= 2:
            weight = 1.2 + min(math.log2(count), 1.5)
            if a in req_stems or b in req_stems:
                weight += 0.5
            discovered.append(
                Keyword(term=f"{a} {b}", weight=weight, job_count=count,
                        source="from the advert")
            )
    paired = {word for kw in discovered for word in kw.term.split()}
    for word, count in singles.items():
        if count >= 3 and word not in paired:
            weight = 0.8 + min(math.log2(count), 1.5)
            if word in req_stems:
                weight += 0.5
            discovered.append(
                Keyword(term=word, weight=weight, job_count=count,
                        source="from the advert")
            )

    keywords.extend(discovered)
    keywords.sort(key=lambda k: (-k.weight, k.term))
    return keywords[:MAX_KEYWORDS]


def match_keywords(keywords, resume_text):
    """Count each keyword in the resume, aliases included."""
    resume_stems = Counter(stemmed_tokens(resume_text))
    for keyword in keywords:
        if keyword.source == "known skill":
            best_form, best_count, total = "", 0, 0
            for form in [keyword.term] + SKILLS.get(keyword.term, []):
                count = count_phrase(resume_text, form)
                total += count
                if count > best_count:
                    best_form, best_count = form, count
            keyword.resume_count = total
            keyword.matched_as = best_form if total else ""
        else:
            parts = keyword.term.split()
            if len(parts) == 1:
                keyword.resume_count = resume_stems.get(stem(parts[0]), 0)
            else:
                keyword.resume_count = count_phrase(resume_text, keyword.term)
            keyword.matched_as = keyword.term if keyword.resume_count else ""
    return keywords


def find_sections(resume_text):
    found = []
    for line in resume_text.splitlines():
        stripped = line.strip().lstrip("#").strip().rstrip(":").lower()
        if not stripped or len(stripped) > 50:
            continue
        for section, names in SECTION_PATTERNS.items():
            if section in found:
                continue
            if any(stripped == name or stripped.startswith(name + " ")
                   or stripped.endswith(" " + name) for name in names):
                found.append(section)
    return found


def _evidence(resume_text):
    lines = bullets(resume_text)
    quantified = sum(1 for b in lines if re.search(r"\d", b))
    verb_led = 0
    for line in lines:
        words = tokens(line)
        if words and (words[0] in ACTION_VERBS or stem(words[0]) in ACTION_VERBS):
            verb_led += 1
    if not lines:
        return 0.0, 0, 0, 0
    quantified_points = 10.0 * min(quantified / max(len(lines) * 0.5, 1), 1.0)
    verb_points = 5.0 * min(verb_led / max(len(lines) * 0.7, 1), 1.0)
    return quantified_points + verb_points, len(lines), quantified, verb_led


def _basics(resume_text):
    checks = []
    points = 0.0
    words = word_count(resume_text)

    has_email = bool(EMAIL_RE.search(resume_text))
    checks.append(("email address", has_email,
                   "found" if has_email else "no email address found"))
    points += 2.0 if has_email else 0.0

    has_phone = bool(PHONE_RE.search(resume_text))
    checks.append(("phone number", has_phone,
                   "found" if has_phone else "no phone number found"))
    points += 1.5 if has_phone else 0.0

    has_link = bool(URL_RE.search(resume_text)) or "linkedin" in normalise(resume_text)
    checks.append(("profile link", has_link,
                   "found" if has_link else "no LinkedIn or portfolio link found"))
    points += 1.5 if has_link else 0.0

    if 300 <= words <= 1000:
        length_ok, detail, length_points = True, f"{words} words, a good length", 2.5
    elif 200 <= words < 300 or 1000 < words <= 1300:
        length_ok = False
        detail = f"{words} words, workable but aim for 300 to 1000"
        length_points = 1.25
    else:
        length_ok = False
        detail = f"{words} words, well outside the usual 300 to 1000"
        length_points = 0.0
    checks.append(("length", length_ok, detail))
    points += length_points

    risks = []
    pipe_lines = [ln for ln in resume_text.splitlines() if ln.count("|") >= 2]
    if len(pipe_lines) >= 2:
        risks.append("table rows, tables often scramble in parsers")
    if "![" in resume_text:
        risks.append("embedded images, parsers cannot read text in images")
    if "\t" in resume_text:
        risks.append("tab characters, a sign of column layout")
    caps_words = [w for w in resume_text.split() if len(w) > 3 and w.isupper()]
    if word_count(resume_text) and len(caps_words) / max(words, 1) > 0.08:
        risks.append("a lot of ALL CAPS text")
    checks.append(("plain formatting", not risks,
                   "; ".join(risks) if risks else "nothing that usually breaks parsers"))
    points += 2.5 if not risks else max(2.5 - 1.25 * len(risks), 0.0)

    return points, checks


def check(resume_text, job_text):
    """Run the full check and return a Report."""
    if word_count(resume_text) < 30:
        raise ValueError("resume is too short to check, under 30 words")

    keywords = match_keywords(extract_keywords(job_text), resume_text)
    total_weight = sum(k.weight for k in keywords)
    matched_weight = sum(k.weight for k in keywords if k.present)
    keyword_points = 60.0 * (matched_weight / total_weight if total_weight else 0.0)

    sections = find_sections(resume_text)
    missing_sections = [s for s in CORE_SECTIONS if s not in sections]
    section_points = 15.0 * (len(CORE_SECTIONS) - len(missing_sections)) / len(CORE_SECTIONS)

    evidence_points, bullet_count, quantified, verb_led = _evidence(resume_text)
    basics_points, checks = _basics(resume_text)

    score = keyword_points + section_points + evidence_points + basics_points

    suggestions = []
    missing = [k for k in keywords if not k.present]
    if missing:
        top = ", ".join(k.term for k in missing[:6])
        suggestions.append(
            f"The advert asks for these and the resume never says them: {top}. "
            "Add the ones that are true of you, in the words the advert uses. "
            "Leave out anything you cannot back up in an interview."
        )
    for section in missing_sections:
        suggestions.append(
            f"No {section} heading a parser can find. Add a plain heading "
            f"that says {section.capitalize()}."
        )
    if bullet_count == 0:
        suggestions.append(
            "No bullet points found. Bullets under each role are easier for "
            "both parsers and people to scan than paragraphs."
        )
    elif quantified < bullet_count * 0.5:
        suggestions.append(
            f"Only {quantified} of {bullet_count} bullets carry a number. "
            "Add the size of the work where you honestly can: amounts, "
            "counts, percentages, time saved."
        )
    if bullet_count and verb_led < bullet_count * 0.7:
        suggestions.append(
            "Start more bullets with a verb that shows the work: built, "
            "priced, reduced, reviewed. It reads as evidence, not duties."
        )
    stuffed = [k for k in keywords if k.resume_count >= 8]
    if stuffed:
        names = ", ".join(k.term for k in stuffed)
        suggestions.append(
            f"These terms appear 8 or more times: {names}. That reads as "
            "keyword stuffing to a person, even if a parser likes it."
        )
    for name, passed, detail in checks:
        if not passed and name in ("email address", "phone number", "profile link"):
            suggestions.append(f"Missing {name}: {detail}.")
    if not suggestions:
        suggestions.append(
            "Nothing obvious to fix. Read it once as a person would, "
            "because a person still makes the final call."
        )

    return Report(
        score=score,
        keyword_points=keyword_points,
        section_points=section_points,
        evidence_points=evidence_points,
        basics_points=basics_points,
        keywords=keywords,
        sections_found=sections,
        sections_missing=missing_sections,
        checks=checks,
        suggestions=suggestions,
        resume_words=word_count(resume_text),
        job_words=word_count(job_text),
        bullet_count=bullet_count,
        quantified_bullets=quantified,
    )
