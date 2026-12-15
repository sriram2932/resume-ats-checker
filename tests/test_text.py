import unittest

from resume_ats_checker.text import (
    bullets,
    count_phrase,
    normalise,
    stem,
    tokens,
    word_count,
)


class TestNormalise(unittest.TestCase):
    def test_lowercase_and_curly_punctuation(self):
        self.assertEqual(normalise("Don’t Stop"), "don't stop")

    def test_accents_folded(self):
        self.assertEqual(normalise("café résumé"), "cafe resume")

    def test_long_dash_folded(self):
        self.assertEqual(normalise("a \u2014 b"), "a - b")


class TestTokens(unittest.TestCase):
    def test_punctuation_trimmed(self):
        self.assertEqual(tokens("Hello, world! (again)"), ["hello", "world", "again"])

    def test_keeps_tech_tokens(self):
        self.assertIn("c++", tokens("I write C++ and C#"))
        self.assertIn("node.js", tokens("Node.js services"))

    def test_word_count(self):
        self.assertEqual(word_count("one two three"), 3)
        self.assertEqual(word_count(""), 0)


class TestStem(unittest.TestCase):
    def test_plurals_fold(self):
        self.assertEqual(stem("skills"), stem("skill"))
        self.assertEqual(stem("reports"), stem("report"))

    def test_ies_becomes_y(self):
        self.assertEqual(stem("companies"), "company")

    def test_ing_and_ed_fold(self):
        self.assertEqual(stem("reporting"), stem("reported"))

    def test_business_not_mangled(self):
        self.assertEqual(stem("business"), "business")

    def test_short_words_untouched(self):
        self.assertEqual(stem("sql"), "sql")
        self.assertEqual(stem("api"), "api")


class TestCountPhrase(unittest.TestCase):
    def test_simple_count(self):
        self.assertEqual(count_phrase("python and python", "python"), 2)

    def test_word_boundaries(self):
        self.assertEqual(count_phrase("pythonic code", "python"), 0)

    def test_plural_matches(self):
        self.assertEqual(count_phrase("variation orders", "variation order"), 1)

    def test_hyphen_space_equivalent(self):
        self.assertEqual(count_phrase("quantity take-off", "quantity take off"), 1)
        self.assertEqual(count_phrase("quantity take off", "quantity take-off"), 1)

    def test_case_insensitive(self):
        self.assertEqual(count_phrase("Excel EXCEL excel", "excel"), 3)

    def test_empty_phrase(self):
        self.assertEqual(count_phrase("anything", ""), 0)


class TestBullets(unittest.TestCase):
    def test_dash_and_star_bullets(self):
        text = "- first\n* second\nplain line\n  - third"
        self.assertEqual(bullets(text), ["first", "second", "third"])

    def test_numbered_bullets(self):
        self.assertEqual(bullets("1. one\n2) two"), ["one", "two"])

    def test_no_bullets(self):
        self.assertEqual(bullets("just a paragraph"), [])


if __name__ == "__main__":
    unittest.main()
