import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from resume_ats_checker.cli import main

DATA = Path(__file__).resolve().parent.parent / "data"
STRONG = str(DATA / "resume-strong.txt")
WEAK = str(DATA / "resume-weak.txt")
JOB = str(DATA / "job-ai-evaluator.txt")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCli(unittest.TestCase):
    def test_check_text(self):
        code, out, _ = run(["check", STRONG, JOB])
        self.assertEqual(code, 0)
        self.assertIn("Score:", out)
        self.assertIn("Missing keywords", out)

    def test_check_json(self):
        code, out, _ = run(["check", STRONG, JOB, "--format", "json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertGreater(data["score"], 80)

    def test_check_markdown(self):
        code, out, _ = run(["check", STRONG, JOB, "--format", "markdown"])
        self.assertEqual(code, 0)
        self.assertIn("# Resume check", out)

    def test_check_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / "report.md")
            code, out, _ = run(["check", STRONG, JOB,
                                "--format", "markdown", "--out", target])
            self.assertEqual(code, 0)
            self.assertIn("wrote", out)
            self.assertIn("Score:", Path(target).read_text(encoding="utf-8"))

    def test_min_score_pass_and_fail(self):
        code, _, _ = run(["check", STRONG, JOB, "--min-score", "50"])
        self.assertEqual(code, 0)
        code, _, err = run(["check", WEAK, JOB, "--min-score", "50"])
        self.assertEqual(code, 1)
        self.assertIn("below", err)

    def test_keywords_command(self):
        code, out, _ = run(["keywords", JOB])
        self.assertEqual(code, 0)
        self.assertIn("tamil", out)
        self.assertIn("rubric", out)

    def test_keywords_json(self):
        code, out, _ = run(["keywords", JOB, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out))

    def test_rank_orders_best_first(self):
        code, out, _ = run(["rank", JOB, WEAK, STRONG])
        self.assertEqual(code, 0)
        self.assertLess(out.index("resume-strong"), out.index("resume-weak"))

    def test_rank_json(self):
        code, out, _ = run(["rank", JOB, WEAK, STRONG, "--format", "json"])
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(rows[0]["resume"], "resume-strong.txt")

    def test_missing_file_exits(self):
        with self.assertRaises(SystemExit):
            run(["check", "no-such-resume.txt", JOB])

    def test_short_resume_is_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            short = Path(tmp) / "short.txt"
            short.write_text("Too short.", encoding="utf-8")
            code, _, err = run(["check", str(short), JOB])
            self.assertEqual(code, 2)
            self.assertIn("too short", err)


if __name__ == "__main__":
    unittest.main()
