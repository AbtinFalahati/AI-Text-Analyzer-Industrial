import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.cli import main


class ParallelProcessingTest(unittest.TestCase):
    def test_parallel_matches_sequential_small(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            input_path.write_text("سلام سلام project\nhello world\nکتاب کتابها", encoding="utf-8")

            seq = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=1))
            par = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=2))

            seq_result = seq.analyze_file(str(input_path))
            par_result = par.analyze_file(str(input_path))

            self.assertEqual(seq_result.tokens, par_result.tokens)
            self.assertEqual(seq_result.total_tokens, par_result.total_tokens)

    def test_parallel_matches_sequential_large(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "large.txt"
            lines = []
            for i in range(200):
                lines.append(f"hello world test line number {i}")
                lines.append(f"سلام به پروژه هوش مصنوعی شماره {i}")
            input_path.write_text("\n".join(lines), encoding="utf-8")

            seq = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=1))
            par = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=4))

            seq_result = seq.analyze_file(str(input_path))
            par_result = par.analyze_file(str(input_path))

            self.assertEqual(seq_result.tokens, par_result.tokens)
            self.assertEqual(seq_result.total_tokens, par_result.total_tokens)
            self.assertEqual(seq_result.source_lines, par_result.source_lines)

    def test_parallel_with_stemming(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            lines = [f"کتاب کتابها کتابهای صنعتی صنعتی‌تر" for _ in range(100)]
            input_path.write_text("\n".join(lines), encoding="utf-8")

            par = BilingualTextAnalyzer(AnalyzerConfig(
                parallel_workers=4,
                enable_persian_stemming=True,
            ))
            result = dict(par.analyze_file(str(input_path)).tokens)

            self.assertIn("کتاب", result)
            self.assertIn("صنعتی", result)
            self.assertGreaterEqual(result["کتاب"], 200)

    def test_parallel_text_analysis(self):
        text = "hello " * 1000 + "world " * 500 + "سلام " * 300

        seq = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=1))
        par = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=4))

        seq_result = seq.analyze(text, source_lines=1)
        par_result = par.analyze(text, source_lines=1)

        self.assertEqual(dict(seq_result.tokens), dict(par_result.tokens))

    def test_parallel_single_line_falls_back_to_sequential(self):
        text = "hello world سلام پروژه"
        par = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=4))
        result = par.analyze(text, source_lines=1)
        self.assertGreater(result.total_tokens, 0)

    def test_parallel_cli_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("hello\n" * 100, encoding="utf-8")

            code = main([
                str(input_path),
                "--output", str(output_path),
                "--format", "json",
                "--parallel",
                "--parallel-workers", "2",
            ])
            self.assertEqual(code, 0)

    def test_parallel_one_worker_is_sequential(self):
        text = "hello world " * 500
        one = BilingualTextAnalyzer(AnalyzerConfig(parallel_workers=1))
        default = BilingualTextAnalyzer(AnalyzerConfig())

        one_result = one.analyze(text, source_lines=5)
        default_result = default.analyze(text, source_lines=5)

        self.assertEqual(one_result.tokens, default_result.tokens)

    def test_parallel_with_domain_stopwords(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            input_path.write_text(
                "server سرور network شبکه و هوش مصنوعی\n" * 50,
                encoding="utf-8",
            )

            par = BilingualTextAnalyzer(AnalyzerConfig(
                parallel_workers=4,
                domain="technology",
            ))
            result = dict(par.analyze_file(str(input_path)).tokens)

            self.assertNotIn("سرور", result)
            self.assertNotIn("شبکه", result)
            self.assertIn("هوش", result)
            self.assertIn("مصنوعی", result)


if __name__ == "__main__":
    unittest.main()
