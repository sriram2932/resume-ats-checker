"""Turning a Report into text a person can act on."""

import json


def _bar(points, maximum, width=24):
    filled = round(width * points / maximum) if maximum else 0
    return "#" * filled + "-" * (width - filled)


def to_text(report, resume_name="", job_name=""):
    lines = []
    title = "Resume check"
    if resume_name and job_name:
        title += f": {resume_name} against {job_name}"
    lines.append(title)
    lines.append("=" * len(title))
    lines.append("")
    lines.append(f"Score: {report.score:.1f} / 100 ({report.verdict()})")
    lines.append("")
    rows = [
        ("Keywords", report.keyword_points, 60),
        ("Sections", report.section_points, 15),
        ("Evidence", report.evidence_points, 15),
        ("Basics", report.basics_points, 10),
    ]
    for name, points, maximum in rows:
        lines.append(f"  {name:<10} {_bar(points, maximum)} {points:5.1f} / {maximum}")
    lines.append("")
    lines.append(
        f"Keyword coverage: {len(report.matched)} of {len(report.keywords)} terms, "
        f"{report.coverage:.0%} by weight. "
        f"Resume {report.resume_words} words, advert {report.job_words} words."
    )
    lines.append("")
    if report.missing:
        lines.append("Missing keywords, most important first:")
        for keyword in report.missing:
            lines.append(
                f"  - {keyword.term} (weight {keyword.weight:.1f}, "
                f"advert says it {keyword.job_count} time"
                f"{'s' if keyword.job_count != 1 else ''}, {keyword.source})"
            )
        lines.append("")
    if report.matched:
        lines.append("Matched keywords:")
        for keyword in report.matched:
            as_text = ""
            if keyword.matched_as and keyword.matched_as != keyword.term:
                as_text = f", matched as {keyword.matched_as!r}"
            lines.append(
                f"  - {keyword.term} (resume says it {keyword.resume_count} "
                f"time{'s' if keyword.resume_count != 1 else ''}{as_text})"
            )
        lines.append("")
    lines.append("Sections found: " + (", ".join(report.sections_found) or "none"))
    if report.sections_missing:
        lines.append("Sections missing: " + ", ".join(report.sections_missing))
    lines.append(
        f"Bullets: {report.bullet_count}, with numbers: {report.quantified_bullets}"
    )
    lines.append("")
    lines.append("Basics:")
    for name, passed, detail in report.checks:
        mark = "ok " if passed else "fix"
        lines.append(f"  [{mark}] {name}: {detail}")
    lines.append("")
    lines.append("What to do next:")
    for index, suggestion in enumerate(report.suggestions, 1):
        lines.append(f"  {index}. {suggestion}")
    lines.append("")
    lines.append(
        "Honest note: no real tracking system publishes its scoring. "
        "This score is a transparent stand-in for spotting gaps, "
        "not a promise about any one system."
    )
    return "\n".join(lines) + "\n"


def to_markdown(report, resume_name="", job_name=""):
    lines = ["# Resume check", ""]
    if resume_name and job_name:
        lines.append(f"`{resume_name}` against `{job_name}`")
        lines.append("")
    lines.append(f"**Score: {report.score:.1f} / 100** ({report.verdict()})")
    lines.append("")
    lines.append("| Part | Points |")
    lines.append("| --- | --- |")
    lines.append(f"| Keywords | {report.keyword_points:.1f} / 60 |")
    lines.append(f"| Sections | {report.section_points:.1f} / 15 |")
    lines.append(f"| Evidence | {report.evidence_points:.1f} / 15 |")
    lines.append(f"| Basics | {report.basics_points:.1f} / 10 |")
    lines.append("")
    lines.append(
        f"Keyword coverage: {len(report.matched)} of {len(report.keywords)} "
        f"terms, {report.coverage:.0%} by weight."
    )
    lines.append("")
    if report.missing:
        lines.append("## Missing keywords")
        lines.append("")
        lines.append("| Term | Weight | In advert | Source |")
        lines.append("| --- | --- | --- | --- |")
        for keyword in report.missing:
            lines.append(
                f"| {keyword.term} | {keyword.weight:.1f} | "
                f"{keyword.job_count} | {keyword.source} |"
            )
        lines.append("")
    if report.matched:
        lines.append("## Matched keywords")
        lines.append("")
        lines.append("| Term | In resume | Matched as |")
        lines.append("| --- | --- | --- |")
        for keyword in report.matched:
            lines.append(
                f"| {keyword.term} | {keyword.resume_count} | "
                f"{keyword.matched_as or keyword.term} |"
            )
        lines.append("")
    lines.append("## Basics")
    lines.append("")
    for name, passed, detail in report.checks:
        lines.append(f"- {'OK' if passed else 'Fix'}: {name}, {detail}")
    lines.append("")
    lines.append("## What to do next")
    lines.append("")
    for index, suggestion in enumerate(report.suggestions, 1):
        lines.append(f"{index}. {suggestion}")
    lines.append("")
    lines.append(
        "Honest note: no real tracking system publishes its scoring. "
        "This score is a transparent stand-in for spotting gaps, "
        "not a promise about any one system."
    )
    return "\n".join(lines) + "\n"


def to_json(report):
    return json.dumps(report.to_dict(), indent=2) + "\n"


def keywords_text(keywords, job_name=""):
    lines = []
    title = "Keywords in the advert"
    if job_name:
        title += f": {job_name}"
    lines.append(title)
    lines.append("=" * len(title))
    lines.append("")
    for keyword in keywords:
        lines.append(
            f"  {keyword.weight:4.1f}  {keyword.term} "
            f"(said {keyword.job_count} time"
            f"{'s' if keyword.job_count != 1 else ''}, {keyword.source})"
        )
    lines.append("")
    lines.append(
        "Weight comes from how often the advert says the term, whether "
        "it sits under a requirements heading, and whether it is a known "
        "skill or a term picked up by frequency."
    )
    return "\n".join(lines) + "\n"
