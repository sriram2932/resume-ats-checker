import unittest
from pathlib import Path

from resume_ats_checker.analyze import (
    check,
    extract_keywords,
    find_sections,
    match_keywords,
)

DATA = Path(__file__).resolve().parent.parent / "data"

JOB = """Data Analyst (sample)

We need a data analyst who knows Python and SQL. Python is essential
for the automation work, and SQL is used every day.

Requirements:
- Python and SQL, used daily
- Excel for reporting
- Attention to detail
"""

RESUME = """Sample Person
sample@example.com | +65 9000 0000 | https://www.linkedin.com/in/sample

Summary
Data analyst with 3 years of Python and SQL work.

Experience
Analyst, sample company, 2022 to present
- Automated 12 weekly reports in Python, saving 6 hours a week
- Wrote SQL queries over 400000 rows for monthly reporting
- Checked 98% of records before each release

Skills
Python, SQL, Excel, attention to detail

Education
Diploma in a relevant field, sample school, 2021

I am available immediately and happy to do a trial task. References
are available on request and work samples can be shared on request.
My full history is on my profile link above for anyone who wants it.
""" + ("Extra honest detail about the work and the team. " * 12)


class TestExtractKeywords(unittest.TestCase):
    def test_known_skills_found(self):
        terms = [k.term for k in extract_keywords(JOB)]
        self.assertIn("python", terms)
        self.assertIn("sql", terms)
        self.assertIn("excel", terms)

    def test_alias_counts_towards_skill(self):
        job = ("We need BOQ pricing and more BOQ work. BOQ experience is "
               "essential for this quantity surveying role in construction, "
               "working with subcontractors and consultants every week.")
        keywords = {k.term: k for k in extract_keywords(job)}
        self.assertIn("bill of quantities", keywords)
        self.assertEqual(keywords["bill of quantities"].job_count, 3)

    def test_repeated_term_weighs_more(self):
        keywords = {k.term: k for k in extract_keywords(JOB)}
        self.assertGreater(keywords["python"].weight, keywords["excel"].weight)

    def test_requirements_heading_boosts_weight(self):
        plain = ("We use Excel sometimes. The role covers many other "
                 "things across the whole wider business team here, "
                 "including meetings, site visits and weekly updates "
                 "for managers in several different departments.")
        listed = ("The role covers many things across the wider business, "
                  "including meetings, site visits and weekly updates for "
                  "managers in several departments.\n\n"
                  "Requirements:\n- Excel\n- Careful work every single day")
        plain_w = {k.term: k.weight for k in extract_keywords(plain)}
        listed_w = {k.term: k.weight for k in extract_keywords(listed)}
        self.assertGreater(listed_w["excel"], plain_w["excel"])

    def test_unknown_term_picked_up_by_frequency(self):
        job = ("You will maintain the zorblax register. Zorblax entries "
               "are checked weekly and zorblax reports go to management. "
               "Zorblax accuracy matters more than speed in this role.")
        terms = [k.term for k in extract_keywords(job)]
        self.assertTrue(any("zorblax" in term for term in terms))

    def test_filler_not_a_keyword(self):
        terms = [k.term for k in extract_keywords(JOB)]
        self.assertNotIn("experience", terms)
        self.assertNotIn("role", terms)

    def test_short_job_rejected(self):
        with self.assertRaises(ValueError):
            extract_keywords("Python needed.")

    def test_sorted_by_weight(self):
        weights = [k.weight for k in extract_keywords(JOB)]
        self.assertEqual(weights, sorted(weights, reverse=True))


class TestMatchKeywords(unittest.TestCase):
    def test_alias_match_recorded(self):
        job = ("BOQ pricing is the core of this role. BOQ work every day, "
               "plus tender support for the wider commercial team here, "
               "with monthly reports for managers and consultants.")
        keywords = match_keywords(
            extract_keywords(job),
            "I prepared bills of quantities for 4 blocks over 2 years.",
        )
        boq = [k for k in keywords if k.term == "bill of quantities"][0]
        self.assertTrue(boq.present)
        self.assertEqual(boq.matched_as, "bills of quantities")

    def test_missing_keyword_not_present(self):
        keywords = match_keywords(extract_keywords(JOB), "I only know Word.")
        python = [k for k in keywords if k.term == "python"][0]
        self.assertFalse(python.present)
        self.assertEqual(python.resume_count, 0)


class TestSections(unittest.TestCase):
    def test_core_sections_found(self):
        found = find_sections(RESUME)
        for section in ("summary", "experience", "skills", "education"):
            self.assertIn(section, found)

    def test_markdown_headings(self):
        found = find_sections("## Experience\nWork\n## Skills\nPython")
        self.assertIn("experience", found)
        self.assertIn("skills", found)

    def test_no_sections(self):
        self.assertEqual(find_sections("just some prose about work"), [])


class TestCheck(unittest.TestCase):
    def test_strong_resume_scores_high(self):
        report = check(RESUME, JOB)
        self.assertGreater(report.score, 80)
        self.assertEqual(report.sections_missing, [])

    def test_score_parts_add_up(self):
        report = check(RESUME, JOB)
        total = (report.keyword_points + report.section_points
                 + report.evidence_points + report.basics_points)
        self.assertAlmostEqual(report.score, total, places=6)
        self.assertLessEqual(report.score, 100)

    def test_weak_resume_scores_low(self):
        weak = (DATA / "resume-weak.txt").read_text(encoding="utf-8")
        job = (DATA / "job-ai-evaluator.txt").read_text(encoding="utf-8")
        report = check(weak, job)
        self.assertLess(report.score, 25)
        self.assertTrue(report.missing)

    def test_sample_strong_beats_sample_weak(self):
        job = (DATA / "job-ai-evaluator.txt").read_text(encoding="utf-8")
        strong = check((DATA / "resume-strong.txt").read_text(encoding="utf-8"), job)
        weak = check((DATA / "resume-weak.txt").read_text(encoding="utf-8"), job)
        self.assertGreater(strong.score, weak.score + 50)

    def test_missing_suggestion_is_honest(self):
        report = check(RESUME, JOB)
        joined = " ".join(report.suggestions)
        if report.missing:
            self.assertIn("cannot back up", joined)

    def test_keyword_stuffing_flagged(self):
        stuffed = RESUME + "\n" + ("Python " * 10)
        report = check(stuffed, JOB)
        self.assertTrue(any("stuffing" in s for s in report.suggestions))

    def test_short_resume_rejected(self):
        with self.assertRaises(ValueError):
            check("Too short.", JOB)

    def test_to_dict_shape(self):
        data = check(RESUME, JOB).to_dict()
        for key in ("score", "verdict", "points", "keywords",
                    "missing_keywords", "suggestions", "checks"):
            self.assertIn(key, data)


if __name__ == "__main__":
    unittest.main()
