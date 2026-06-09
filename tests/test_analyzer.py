import json
import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.errors import EmptyInputError, ErrorCode, InvalidConfigError


class BilingualTextAnalyzerTest(unittest.TestCase):
    def test_normalizes_persian_characters_and_digits(self):
        analyzer = BilingualTextAnalyzer()

        result = dict(analyzer.analyze("كتاب ۱۲۳ كاربردي يک كتاب").tokens)

        self.assertEqual(result["کتاب"], 2)
        self.assertEqual(result["123"], 1)
        self.assertIn("کاربردی", result)

    def test_stopwords_are_normalized_before_filtering(self):
        analyzer = BilingualTextAnalyzer()

        with self.assertRaises(EmptyInputError):
            analyzer.analyze("آن آن")

    def test_empty_after_tokenization_returns_error(self):
        analyzer = BilingualTextAnalyzer()

        result = analyzer.analyze_safe("!!! ؟؟؟")

        self.assertFalse(result.success)
        self.assertEqual(result.code, ErrorCode.EMPTY_INPUT.value)

    def test_top_n_limits_result(self):
        analyzer = BilingualTextAnalyzer(AnalyzerConfig(top_n=2))

        result = analyzer.analyze("alpha alpha beta beta gamma")

        self.assertEqual(result.tokens, [("alpha", 2), ("beta", 2)])

    def test_min_frequency_can_remove_all_tokens(self):
        analyzer = BilingualTextAnalyzer(AnalyzerConfig(min_freq=3))

        with self.assertRaises(EmptyInputError):
            analyzer.analyze("alpha beta")

    def test_custom_stopwords_file(self):
        with tempfile.TemporaryDirectory() as directory:
            stopwords = Path(directory) / "stopwords.txt"
            stopwords.write_text("custom\n", encoding="utf-8")
            analyzer = BilingualTextAnalyzer(
                AnalyzerConfig(stopwords_path=str(stopwords)),
            )

            result = dict(analyzer.analyze("custom useful useful").tokens)

            self.assertNotIn("custom", result)
            self.assertEqual(result["useful"], 2)

    def test_optional_persian_stemming_merges_common_suffixes(self):
        analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(enable_persian_stemming=True),
        )

        result = dict(analyzer.analyze("کتاب کتاب‌ها کتابهای صنعتی‌تر").tokens)

        self.assertEqual(result["کتاب"], 3)
        self.assertEqual(result["صنعتی"], 1)

    def test_json_export_contains_summary_and_tokens(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output.json"
            analyzer = BilingualTextAnalyzer(
                AnalyzerConfig(output_path=str(output), output_format="json"),
            )

            result = analyzer.process_text("سلام سلام project")

            self.assertTrue(result.success)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["total_unique_tokens"], 2)
            self.assertGreater(payload["summary"]["bytes_read"], 0)
            self.assertEqual(payload["tokens"][0], {"token": "سلام", "count": 2})

    def test_streaming_file_analysis_matches_in_memory_analysis(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            input_path.write_text("سلام سلام project\nآن آن\nclean project\n", encoding="utf-8")
            streaming = BilingualTextAnalyzer(AnalyzerConfig(stream_files=True))
            in_memory = BilingualTextAnalyzer(AnalyzerConfig(stream_files=False))

            streaming_result = streaming.analyze_file(str(input_path))
            in_memory_result = in_memory.analyze_file(str(input_path))

            self.assertEqual(streaming_result.tokens, in_memory_result.tokens)
            self.assertEqual(streaming_result.total_tokens, in_memory_result.total_tokens)
            self.assertEqual(streaming_result.source_lines, 3)
            self.assertGreater(streaming_result.bytes_read, 0)

    def test_file_analysis_falls_back_to_alternate_encoding(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            input_path.write_text("سلام سلام project", encoding="cp1256")
            analyzer = BilingualTextAnalyzer(
                AnalyzerConfig(
                    encoding="utf-8",
                    fallback_encodings=("cp1256",),
                    stream_files=True,
                ),
            )

            result = dict(analyzer.analyze_file(str(input_path)).tokens)

            self.assertEqual(result["سلام"], 2)
            self.assertEqual(result["project"], 1)

    def test_csv_export_with_header(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output.csv"
            analyzer = BilingualTextAnalyzer(
                AnalyzerConfig(
                    output_path=str(output),
                    output_format="csv",
                    include_header=True,
                ),
            )

            result = analyzer.process_text("سلام project")

            self.assertTrue(result.success)
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "token,count\nproject,1\nسلام,1\n",
            )

    def test_invalid_config_raises(self):
        with self.assertRaises(InvalidConfigError):
            BilingualTextAnalyzer(AnalyzerConfig(min_token_len=0))


if __name__ == "__main__":
    unittest.main()
