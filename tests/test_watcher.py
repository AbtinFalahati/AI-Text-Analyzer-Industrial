import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer.watcher import _poll
from ai_text_analyzer.config import AnalyzerConfig


class TestWatcher(unittest.TestCase):
    def test_poll_processes_new_file(self):
        config = AnalyzerConfig(stream_files=True, cache_enabled=False, progress_enabled=False)
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = Path(tmpdir) / "input"
            out_path = Path(tmpdir) / "output"
            in_path.mkdir()
            out_path.mkdir()

            # write a test file
            (in_path / "test.txt").write_text("hello world test", encoding="utf-8")

            seen: dict[str, float] = {}
            _poll(in_path, None, config, seen)

            self.assertIn(str(in_path / "test.txt"), seen)
