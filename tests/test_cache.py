import json
import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.cache import CacheProvider, _file_fingerprint, _config_fingerprint
from ai_text_analyzer.cli import main
from ai_text_analyzer.models import AnalysisResult


class CacheProviderTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cache = CacheProvider(
            cache_dir=self.temp_dir.name,
            max_entries=100,
        )

    def tearDown(self):
        self.cache.close()
        self.temp_dir.cleanup()

    def test_cache_miss_on_new_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            result = self.cache.get(path, AnalyzerConfig())
            self.assertIsNone(result)

    def test_cache_hit_after_set(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            result = AnalysisResult(
                tokens=[("hello", 1), ("world", 1)],
                total_tokens=2,
                source_lines=1,
                bytes_read=11,
            )
            self.cache.set(path, AnalyzerConfig(), result)

            cached = self.cache.get(path, AnalyzerConfig())
            self.assertIsNotNone(cached)
            self.assertEqual(cached.tokens, result.tokens)
            self.assertEqual(cached.total_tokens, result.total_tokens)

    def test_cache_miss_on_config_change(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            result = AnalysisResult(
                tokens=[("hello", 1), ("world", 1)],
                total_tokens=2,
                source_lines=1,
                bytes_read=11,
            )
            self.cache.set(path, AnalyzerConfig(), result)

            cached = self.cache.get(path, AnalyzerConfig(min_freq=100))
            self.assertIsNone(cached)

    def test_invalidate_removes_entry(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            result = AnalysisResult(
                tokens=[("hello", 1)],
                total_tokens=1,
                source_lines=1,
                bytes_read=11,
            )
            self.cache.set(path, AnalyzerConfig(), result)

            removed = self.cache.invalidate(str(path))
            self.assertGreater(removed, 0)

            cached = self.cache.get(path, AnalyzerConfig())
            self.assertIsNone(cached)

    def test_clear_removes_all(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(5):
                path = Path(d) / f"file_{i}.txt"
                path.write_text(f"hello {i}", encoding="utf-8")
                result = AnalysisResult(
                    tokens=[("hello", 1)],
                    total_tokens=1,
                    source_lines=1,
                    bytes_read=5,
                )
                self.cache.set(path, AnalyzerConfig(), result)

            removed = self.cache.clear()
            self.assertEqual(removed, 5)

            stats = self.cache.stats()
            self.assertEqual(stats["total_entries"], 0)

    def test_stats(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            result = AnalysisResult(
                tokens=[("hello", 1), ("world", 1)],
                total_tokens=2,
                source_lines=1,
                bytes_read=11,
            )
            self.cache.set(path, AnalyzerConfig(), result)

            stats = self.cache.stats()
            self.assertEqual(stats["total_entries"], 1)
            self.assertGreater(stats["total_hits"], 0)
            self.assertGreater(stats["total_size_bytes"], 0)

    def test_eviction(self):
        with tempfile.TemporaryDirectory() as d:
            small_cache = CacheProvider(
                cache_dir=Path(d) / "cache",
                max_entries=3,
            )
            for i in range(5):
                path = Path(d) / f"file_{i}.txt"
                path.write_text(f"hello {i}", encoding="utf-8")
                result = AnalysisResult(
                    tokens=[("hello", 1)],
                    total_tokens=1,
                    source_lines=1,
                    bytes_read=5,
                )
                small_cache.set(path, AnalyzerConfig(), result)

            stats = small_cache.stats()
            self.assertLessEqual(stats["total_entries"], 3)
            small_cache.close()


class FileFingerprintTest(unittest.TestCase):
    def test_same_file_same_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            fp1 = _file_fingerprint(path)
            fp2 = _file_fingerprint(path)
            self.assertEqual(fp1, fp2)

    def test_different_file_different_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = Path(d) / "a.txt"
            p2 = Path(d) / "b.txt"
            p1.write_text("hello", encoding="utf-8")
            p2.write_text("world", encoding="utf-8")

            self.assertNotEqual(_file_fingerprint(p1), _file_fingerprint(p2))


class ConfigFingerprintTest(unittest.TestCase):
    def test_same_config_same_fingerprint(self):
        fp1 = _config_fingerprint(AnalyzerConfig())
        fp2 = _config_fingerprint(AnalyzerConfig())
        self.assertEqual(fp1, fp2)

    def test_different_config_different_fingerprint(self):
        fp1 = _config_fingerprint(AnalyzerConfig(min_freq=1))
        fp2 = _config_fingerprint(AnalyzerConfig(min_freq=10))
        self.assertNotEqual(fp1, fp2)


class AnalyzerCacheIntegrationTest(unittest.TestCase):
    def test_cache_hits_on_second_call(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world سلام", encoding="utf-8")

            config = AnalyzerConfig(cache_enabled=True, cache_dir=d)
            a1 = BilingualTextAnalyzer(config)
            r1 = a1.analyze_file(str(path))

            a2 = BilingualTextAnalyzer(config)
            r2 = a2.analyze_file(str(path))

            self.assertEqual(r1.tokens, r2.tokens)
            self.assertEqual(r1.total_tokens, r2.total_tokens)

    def test_no_cache_when_disabled(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.txt"
            path.write_text("hello world", encoding="utf-8")

            config = AnalyzerConfig(cache_enabled=False)
            analyzer = BilingualTextAnalyzer(config)
            result = analyzer.analyze_file(str(path))
            self.assertGreater(result.total_tokens, 0)

    def test_cache_config_validation(self):
        config = AnalyzerConfig(cache_max_entries=0)
        with self.assertRaises(Exception):
            config.validate()


class CacheCLITest(unittest.TestCase):
    def test_cli_no_cache(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.txt"
            out = Path(d) / "output.json"
            path.write_text("hello world", encoding="utf-8")

            code = main([
                str(path),
                "--output", str(out),
                "--format", "json",
                "--no-cache",
            ])
            self.assertEqual(code, 0)

    def test_cli_cache_clear(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.txt"
            out = Path(d) / "output.json"
            path.write_text("hello world", encoding="utf-8")

            code = main([
                str(path),
                "--output", str(out),
                "--format", "json",
                "--cache-clear",
            ])
            self.assertEqual(code, 0)

    def test_cli_cache_max(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.txt"
            out = Path(d) / "output.tsv"
            path.write_text("hello world", encoding="utf-8")

            code = main([
                str(path),
                "--output", str(out),
                "--cache-max", "500",
            ])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
