import unittest
from io import StringIO
from ai_text_analyzer.progress import ProgressBar


class TestProgressBar(unittest.TestCase):
    def test_default_total(self):
        pb = ProgressBar(total=10, desc="Test", enabled=False)
        self.assertEqual(pb.total, 10)
        self.assertEqual(pb._current, 0)

    def test_update_increments(self):
        pb = ProgressBar(total=5, desc="Test", enabled=False)
        pb.update()
        self.assertEqual(pb._current, 1)
        pb.update(3)
        self.assertEqual(pb._current, 4)

    def test_set_overwrites(self):
        pb = ProgressBar(total=10, desc="Test", enabled=False)
        pb.set(7)
        self.assertEqual(pb._current, 7)

    def test_disabled_does_not_draw(self):
        pb = ProgressBar(total=5, desc="Test", enabled=False)
        pb.update()
        pb.finish()

    def test_finish_sets_to_total(self):
        pb = ProgressBar(total=10, desc="Test", enabled=False)
        pb.update(5)
        pb.finish()
        self.assertEqual(pb._current, 10)

    def test_enabled_draws_to_stderr(self):
        import sys
        pb = ProgressBar(total=3, desc="Test", enabled=True)
        old_stderr = sys.stderr
        try:
            sys.stderr = StringIO()
            pb.update()
            pb.finish()
            output = sys.stderr.getvalue()
            self.assertIn("Test", output)
        finally:
            sys.stderr = old_stderr
