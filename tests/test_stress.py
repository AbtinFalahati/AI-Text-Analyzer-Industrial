import json
import tempfile
import time
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.batch import process_batch, summarize_batch
from ai_text_analyzer.errors import EmptyInputError, InputFileNotFoundError, InputReadError


def _generate_file(path: Path, num_lines: int, words_per_line: int = 20) -> None:
    persian_pool = [
        "سلام", "دنیا", "پروژه", "هوش", "مصنوعی", "تحلیل", "متن", "صنعتی",
        "کتاب", "دانشگاه", "علوم", "رایانه", "پردازش", "زبان", "طبیعی",
        "داده", "کاوی", "یادگیری", "عمیق", "شبکه",
    ]
    english_pool = [
        "hello", "world", "project", "artificial", "intelligence", "analysis",
        "text", "industrial", "computer", "processing", "language", "natural",
        "data", "mining", "deep", "learning", "neural", "network",
    ]
    import random
    with path.open("w", encoding="utf-8") as f:
        for _ in range(num_lines):
            words: list[str] = []
            for _ in range(words_per_line):
                pool = persian_pool if random.random() < 0.5 else english_pool
                words.append(random.choice(pool))
            f.write(" ".join(words) + "\n")


class StressTest(unittest.TestCase):
    def test_streaming_large_file_vs_in_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "large.txt"
            _generate_file(input_path, num_lines=5000, words_per_line=30)

            streaming = BilingualTextAnalyzer(AnalyzerConfig(stream_files=True))
            in_memory = BilingualTextAnalyzer(AnalyzerConfig(stream_files=False))

            t0 = time.perf_counter()
            streaming_result = streaming.analyze_file(str(input_path))
            streaming_time = time.perf_counter() - t0

            t0 = time.perf_counter()
            in_memory_result = in_memory.analyze_file(str(input_path))
            in_memory_time = time.perf_counter() - t0

            self.assertEqual(streaming_result.tokens, in_memory_result.tokens)
            self.assertEqual(streaming_result.total_tokens, in_memory_result.total_tokens)
            self.assertGreater(streaming_result.bytes_read, 0)
            self.assertGreater(streaming_result.source_lines, 0)

    def test_stress_min_freq_filters_large_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            _generate_file(input_path, num_lines=1000, words_per_line=10)

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(min_freq=10))
            result = analyzer.analyze_file(str(input_path))

            for _, count in result.tokens:
                self.assertGreaterEqual(count, 10, "All tokens should have count >= min_freq")

    def test_stress_top_n_filters_large_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            _generate_file(input_path, num_lines=1000, words_per_line=10)

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(top_n=5))
            result = analyzer.analyze_file(str(input_path))

            self.assertLessEqual(len(result.tokens), 5)

    def test_stress_stemming_large_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            with input_path.open("w", encoding="utf-8") as f:
                for _ in range(500):
                    f.write("کتاب کتاب‌ها کتابهای صنعتی صنعتی‌تر صنعتی‌ترین\n")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(enable_persian_stemming=True))
            result = dict(analyzer.analyze_file(str(input_path)).tokens)

            self.assertEqual(result["کتاب"], 1500)
            self.assertEqual(result["صنعتی"], 1500)


class BatchAdvancedTest(unittest.TestCase):
    def test_summarize_batch_returns_correct_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            input_dir.mkdir()
            (input_dir / "a.txt").write_text("سلام سلام project", encoding="utf-8")
            (input_dir / "b.txt").write_text("alpha alpha beta beta gamma gamma", encoding="utf-8")

            config = AnalyzerConfig(
                output_path=str(output_dir),
                output_format="json",
                batch_workers=1,
            )
            result = process_batch(str(input_dir), str(output_dir), config)
            summary = summarize_batch(result)

            self.assertEqual(summary["total_files"], 2)
            self.assertEqual(summary["success_count"], 2)
            self.assertEqual(summary["failure_count"], 0)
            self.assertGreater(summary["total_tokens"], 0)
            self.assertGreater(summary["total_source_lines"], 0)
            self.assertGreater(summary["total_bytes_read"], 0)

    def test_process_batch_empty_directory_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            input_dir.mkdir()

            config = AnalyzerConfig(output_path=str(output_dir), output_format="json")
            with self.assertRaises(EmptyInputError):
                process_batch(str(input_dir), str(output_dir), config)

    def test_process_batch_nonexistent_directory_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory) / "output"
            config = AnalyzerConfig(output_path=str(output_dir), output_format="json")
            with self.assertRaises(InputFileNotFoundError):
                process_batch("/nonexistent/path", str(output_dir), config)

    def test_process_batch_non_directory_input_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "file.txt"
            output_dir = Path(directory) / "output"
            input_path.write_text("test", encoding="utf-8")

            config = AnalyzerConfig(output_path=str(output_dir), output_format="json")
            with self.assertRaises(InputReadError):
                process_batch(str(input_path), str(output_dir), config)

    def test_process_batch_parallel_matches_sequential(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir1 = Path(directory) / "output1"
            output_dir2 = Path(directory) / "output2"
            input_dir.mkdir()
            for i in range(10):
                (input_dir / f"file_{i}.txt").write_text(
                    f"hello world test file number {i}\nسلام سلام پروژه",
                    encoding="utf-8",
                )

            seq_config = AnalyzerConfig(
                output_path=str(output_dir1),
                output_format="json",
                batch_workers=1,
            )
            par_config = AnalyzerConfig(
                output_path=str(output_dir2),
                output_format="json",
                batch_workers=4,
            )

            seq_result = process_batch(str(input_dir), str(output_dir1), seq_config)
            par_result = process_batch(str(input_dir), str(output_dir2), par_config)

            self.assertEqual(seq_result.success_count, par_result.success_count)
            self.assertEqual(seq_result.failure_count, par_result.failure_count)

    def test_batch_error_log_writes_only_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            error_log = Path(directory) / "errors.jsonl"
            input_dir.mkdir()
            (input_dir / "good.txt").write_text("hello world", encoding="utf-8")

            config = AnalyzerConfig(
                output_path=str(output_dir),
                output_format="json",
                batch_error_log_path=str(error_log),
                batch_workers=1,
            )
            result = process_batch(str(input_dir), str(output_dir), config)

            self.assertEqual(result.success_count, 1)
            self.assertEqual(error_log.read_text(encoding="utf-8").strip(), "")

    def test_batch_error_log_includes_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            error_log = Path(directory) / "errors.jsonl"
            input_dir.mkdir()
            (input_dir / "good.txt").write_text("hello world", encoding="utf-8")
            (input_dir / "empty.txt").write_text("!!!", encoding="utf-8")

            config = AnalyzerConfig(
                output_path=str(output_dir),
                output_format="json",
                batch_error_log_path=str(error_log),
                batch_workers=1,
            )
            result = process_batch(str(input_dir), str(output_dir), config)

            self.assertEqual(result.success_count, 1)
            self.assertEqual(result.failure_count, 1)
            errors = [
                json.loads(line)
                for line in error_log.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(errors), 1)
            self.assertIn("empty.txt", errors[0]["input_path"])


if __name__ == "__main__":
    unittest.main()
