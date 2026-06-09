import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.cli import main


class StressFileSizeTest(unittest.TestCase):
    def test_large_file_100k_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "big.txt"
            with input_path.open("w", encoding="utf-8") as f:
                for i in range(100_000):
                    f.write(f"hello world test line number {i}\n")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(stream_files=True))
            t0 = time.perf_counter()
            result = analyzer.analyze_file(str(input_path))
            elapsed = time.perf_counter() - t0

            self.assertGreater(result.total_tokens, 0)
            self.assertEqual(result.source_lines, 100_000)
            self.assertLess(elapsed, 60)

    def test_huge_single_line_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "longline.txt"
            token = "hello" * 1000
            with input_path.open("w", encoding="utf-8") as f:
                f.write(token)

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(stream_files=False))
            result = analyzer.analyze_file(str(input_path))

            self.assertEqual(result.source_lines, 1)
            self.assertGreater(result.total_tokens, 0)

    def test_file_with_mostly_empty_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "mostly_empty.txt"
            with input_path.open("w", encoding="utf-8") as f:
                for _ in range(1000):
                    f.write("\n")
                f.write("hello world\n")
                for _ in range(1000):
                    f.write("\n")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(stream_files=True))
            result = analyzer.analyze_file(str(input_path))

            self.assertGreater(result.total_tokens, 0)
            self.assertEqual(result.source_lines, 2001)

    def test_memory_limit_enforced(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "too_big.txt"
            with input_path.open("w", encoding="utf-8") as f:
                f.write("hello world\n" * 100_000)

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(max_input_bytes=100))
            with self.assertRaises(Exception) as ctx:
                analyzer.analyze_file(str(input_path))
            self.assertIn("بیشتر", str(ctx.exception))


class StressEdgeCaseTest(unittest.TestCase):
    def test_repeated_same_word(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "repeated.txt"
            with input_path.open("w", encoding="utf-8") as f:
                f.write("hello\n" * 10_000)

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(
                stream_files=True,
                min_freq=1,
            ))
            result = analyzer.analyze_file(str(input_path))

            tokens = dict(result.tokens)
            self.assertEqual(tokens.get("hello"), 10_000)

    def test_unicode_edge_cases(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "unicode.txt"
            input_path.write_text(
                "\u0000\u0001\u0002 test \uffff\U0001f600\n"
                "hello world",
                encoding="utf-8",
            )

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(stream_files=False))
            result = analyzer.analyze_file(str(input_path))
            self.assertGreater(result.total_tokens, 0)

    def test_persian_mixed_numbers_and_letters(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "persian_nums.txt"
            with input_path.open("w", encoding="utf-8") as f:
                for _ in range(500):
                    f.write("سلام۱۲۳۴۵ دنیا۶۷۸۹۰ project\n")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(enable_persian_stemming=True))
            result = analyzer.analyze_file(str(input_path))

            self.assertGreater(result.total_tokens, 0)

    def test_rapid_same_file_repeatedly(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "stable.txt"
            input_path.write_text("hello world test\n", encoding="utf-8")

            config = AnalyzerConfig(output_path=str(Path(directory) / "out"))
            results = []
            for _ in range(20):
                analyzer = BilingualTextAnalyzer(config)
                result = analyzer.analyze_file(str(input_path))
                results.append(result.tokens)

            for i in range(1, len(results)):
                self.assertEqual(results[0], results[i])


class StressEncodingTest(unittest.TestCase):
    def test_utf8_bom_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "bom.txt"
            content = "\ufeffhello world\n\ufeffسلام پروژه\n"
            input_path.write_text(content, encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(encoding="utf-8-sig"))
            result = analyzer.analyze_file(str(input_path))
            self.assertGreater(result.total_tokens, 0)

    def test_cp1256_persian_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "cp1256.txt"
            with input_path.open("w", encoding="cp1256") as f:
                f.write("hello world سلام پروژه\n")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(
                encoding="cp1256",
                stream_files=False,
            ))
            result = analyzer.analyze_file(str(input_path))
            self.assertGreater(result.total_tokens, 0)

    def test_mojibake_handling(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "mojibake.txt"
            input_path.write_bytes(b"\xff\xfe\x00\x68\x00\x65\x00\x6c\x00\x6c\x00\x6f")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(stream_files=False))
            with self.assertRaises(Exception):
                analyzer.analyze_file(str(input_path))


class StressCLITest(unittest.TestCase):
    def test_cli_large_output_json(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            out_path = Path(directory) / "output.json"
            with input_path.open("w", encoding="utf-8") as f:
                for i in range(10_000):
                    f.write(f"word{i} text\n")

            code = main([
                str(input_path),
                "--output", str(out_path),
                "--format", "json",
            ])
            self.assertEqual(code, 0)

            with out_path.open(encoding="utf-8") as f:
                data = json.load(f)
            self.assertIn("tokens", data)
            self.assertIn("summary", data)

    def test_cli_with_all_flags_active(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            out_path = Path(directory) / "output.tsv"
            with input_path.open("w", encoding="utf-8") as f:
                for _ in range(500):
                    f.write("hello world project test\n")

            code = main([
                str(input_path),
                "--output", str(out_path),
                "--format", "tsv",
                "--include-header",
                "--min-token-len", "3",
                "--min-freq", "2",
                "--top-n", "10",
                "--parallel",
                "--parallel-workers", "2",
                "--enable-persian-stemming",
                "--domain", "technology",
                "--json-logs",
                "--log-level", "INFO",
            ])
            self.assertEqual(code, 0)

    def test_cli_batch_mixed_success_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            input_dir.mkdir()
            for i in range(10):
                (input_dir / f"good_{i}.txt").write_text(
                    f"hello world file {i}\n", encoding="utf-8",
                )
            (input_dir / "empty.txt").write_text(
                "!!!", encoding="utf-8",
            )

            code = main([
                str(input_dir),
                "--batch",
                "--output", str(output_dir),
                "--format", "json",
                "--batch-workers", "3",
            ])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
