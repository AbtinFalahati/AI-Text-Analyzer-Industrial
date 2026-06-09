import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.cli import main
from ai_text_analyzer.errors import EmptyInputError, InputReadError
from ai_text_analyzer.logging_utils import JsonFormatter, logging


class StdinTest(unittest.TestCase):
    def test_analyzer_accepts_stdin_text(self):
        analyzer = BilingualTextAnalyzer()
        result = analyzer.analyze("سلام سلام project from stdin")
        self.assertEqual(dict(result.tokens)["سلام"], 2)
        self.assertIn("project", dict(result.tokens))

    def test_cli_reads_from_stdin(self):
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "output.json"
            stdin_input = "hello hello world world world"

            with patch("sys.stdin", io.StringIO(stdin_input)):
                code = main([
                    "--output", str(output_path),
                    "--format", "json",
                ])

            self.assertEqual(code, 0)
            import json
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["tokens"][0], {"token": "world", "count": 3})

    def test_analyze_empty_text_raises_error(self):
        analyzer = BilingualTextAnalyzer()
        with self.assertRaises(EmptyInputError):
            analyzer.analyze("")


class EncodingTest(unittest.TestCase):
    def test_encoding_parameter(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("hello world", encoding="utf-8")

            code = main([
                str(input_path),
                "--output", str(output_path),
                "--format", "json",
                "--encoding", "utf-8",
            ])
            self.assertEqual(code, 0)

    def test_all_fallback_encodings_fail_raises_error(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            input_path.write_bytes(b"\xff\xfe\x00\xff")

            analyzer = BilingualTextAnalyzer(
                AnalyzerConfig(encoding="utf-8", fallback_encodings=("ascii",)),
            )
            from ai_text_analyzer.errors import EmptyInputError
            with self.assertRaises((InputReadError, EmptyInputError)):
                analyzer.analyze_file(str(input_path))


class JsonFormatterTest(unittest.TestCase):
    def test_extra_payload_does_not_override_reserved_keys(self):
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname=__file__,
            lineno=10,
            msg="original_message",
            args=(),
            exc_info=None,
        )
        record.__dict__["payload"] = {"message": "overridden", "custom_key": "custom_value"}

        formatter = JsonFormatter()
        output = formatter.format(record)
        import json
        parsed = json.loads(output)

        self.assertEqual(parsed["message"], "original_message")
        self.assertEqual(parsed["logger"], "test_logger")
        self.assertEqual(parsed["level"], "INFO")
        self.assertEqual(parsed["custom_key"], "custom_value")
        self.assertNotIn("overridden", str(parsed))

    def test_reserved_keys_are_always_present(self):
        record = logging.LogRecord(
            name="test",
            level=logging.WARNING,
            pathname=__file__,
            lineno=20,
            msg="warning message",
            args=(),
            exc_info=None,
        )

        formatter = JsonFormatter()
        output = formatter.format(record)
        import json
        parsed = json.loads(output)

        self.assertIn("message", parsed)
        self.assertIn("logger", parsed)
        self.assertIn("level", parsed)

    def test_empty_payload_does_not_cause_error(self):
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=30,
            msg="no payload",
            args=(),
            exc_info=None,
        )

        formatter = JsonFormatter()
        output = formatter.format(record)
        import json
        parsed = json.loads(output)

        self.assertEqual(parsed["message"], "no payload")

    def test_non_dict_payload_is_ignored(self):
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=40,
            msg="string payload",
            args=(),
            exc_info=None,
        )
        record.__dict__["payload"] = "this is not a dict"

        formatter = JsonFormatter()
        output = formatter.format(record)
        import json
        parsed = json.loads(output)

        self.assertEqual(parsed["message"], "string payload")


if __name__ == "__main__":
    unittest.main()
