import json
import unittest
from pathlib import Path

from resume_ats_checker.analyze import check, extract_keywords
from resume_ats_checker.report import (
    keywords_text,
    to_json,
    to_markdown,
    to_text,
)

DATA = Path(__file__).resolve().parent.parent / "data"


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        resume = (DATA / "resume-strong.txt").read_text(encoding="utf-8")
        job = (DATA / "job-ai-evaluator.txt").read_text(encoding="utf-8")
        cls.report = check(resume, job)

    def test_text_has_score_and_honest_note(self):
        text = to_text(self.report, "resume-strong.txt", "job-ai-evaluator.txt")
        self.assertIn("/ 100", text)
        self.assertIn("no real tracking system publishes its scoring", text)

    def test_text_names_both_files(self):
        text = to_text(self.report, "a.txt", "b.txt")
        self.assertIn("a.txt against b.txt", text)

    def test_markdown_tables(self):
        text = to_markdown(self.report)
        self.assertIn("| Keywords |", text)
        self.assertIn("## What to do next", text)

    def test_json_round_trip(self):
        data = json.loads(to_json(self.report))
        self.assertAlmostEqual(data["score"], round(self.report.score, 1))

    def test_no_long_dashes(self):
        for text in (to_text(self.report), to_markdown(self.report)):
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)

    def test_keywords_text_explains_weight(self):
        job = (DATA / "job-assistant-qs.txt").read_text(encoding="utf-8")
        text = keywords_text(extract_keywords(job), "job-assistant-qs.txt")
        self.assertIn("quantity surveying", text)
        self.assertIn("Weight comes from", text)


if __name__ == "__main__":
    unittest.main()
