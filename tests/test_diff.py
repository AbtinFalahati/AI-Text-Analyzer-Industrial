import unittest
from ai_text_analyzer.models import AnalysisResult
from ai_text_analyzer.diff import diff_results
class TestDiffResults(unittest.TestCase):
    def setUp(self):
        self.result_a = AnalysisResult(
            tokens=[("hello", 3), ("world", 2), ("foo", 1)],
            total_tokens=6,
            source_lines=10,
            bytes_read=100,
        )
        self.result_b = AnalysisResult(
            tokens=[("hello", 3), ("world", 1), ("bar", 2)],
            total_tokens=6,
            source_lines=10,
            bytes_read=100,
        )

    def test_diff_identical(self):
        diff = diff_results(self.result_a, self.result_a)
        self.assertEqual(diff["summary"]["shared"], 3)
        self.assertEqual(diff["summary"]["only_in_a"], 0)
        self.assertEqual(diff["summary"]["only_in_b"], 0)
        self.assertEqual(diff["summary"]["changed"], 0)

    def test_diff_only_in_first(self):
        diff = diff_results(self.result_a, self.result_b)
        only_a = {t for t, _ in diff["only_in_first"]}
        self.assertIn("foo", only_a)

    def test_diff_only_in_second(self):
        diff = diff_results(self.result_a, self.result_b)
        only_b = {t for t, _ in diff["only_in_second"]}
        self.assertIn("bar", only_b)

    def test_diff_changed_tokens(self):
        diff = diff_results(self.result_a, self.result_b)
        changed = {c["token"]: c for c in diff["changed"]}
        self.assertIn("world", changed)
        self.assertEqual(changed["world"]["diff"], -1)

    def test_diff_both_empty(self):
        empty_a = AnalysisResult(tokens=[], total_tokens=0, source_lines=0, bytes_read=0)
        empty_b = AnalysisResult(tokens=[], total_tokens=0, source_lines=0, bytes_read=0)
        diff = diff_results(empty_a, empty_b)
        self.assertEqual(diff["summary"]["shared"], 0)
        self.assertEqual(diff["summary"]["only_in_a"], 0)
        self.assertEqual(diff["summary"]["only_in_b"], 0)
        self.assertEqual(diff["summary"]["changed"], 0)
