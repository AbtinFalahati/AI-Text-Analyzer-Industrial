import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_text_analyzer.cli import main


class CliTest(unittest.TestCase):
    def test_cli_processes_file_to_json(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("سلام سلام industrial project", encoding="utf-8")

            code = main([
                str(input_path),
                "--output",
                str(output_path),
                "--format",
                "json",
            ])

            self.assertEqual(code, 0)
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["total_unique_tokens"], 3)

    def test_cli_returns_error_code_for_missing_file(self):
        code = main(["missing-file.txt"])

        self.assertEqual(code, 40)

    def test_cli_can_emit_json_logs(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("سلام سلام project", encoding="utf-8")
            stderr = io.StringIO()

            with patch("sys.stderr", stderr):
                code = main([
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--format",
                    "json",
                    "--json-logs",
                ])

            self.assertEqual(code, 0)
            log_lines = [
                json.loads(line)
                for line in stderr.getvalue().splitlines()
                if line.strip()
            ]
            last_line = log_lines[-1]
            self.assertEqual(last_line["message"], "processing_succeeded")
            self.assertEqual(last_line["output_format"], "json")

    def test_cli_enables_optional_persian_stemming(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("کتاب کتاب‌ها کتابهای", encoding="utf-8")

            code = main([
                str(input_path),
                "--output",
                str(output_path),
                "--format",
                "json",
                "--enable-persian-stemming",
            ])

            self.assertEqual(code, 0)
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["tokens"][0], {"token": "کتاب", "count": 3})

    def test_cli_batch_processes_directory_and_logs_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            error_log = Path(directory) / "errors.jsonl"
            input_dir.mkdir()
            (input_dir / "one.txt").write_text("سلام سلام project", encoding="utf-8")
            (input_dir / "empty.txt").write_text("!!!", encoding="utf-8")

            code = main([
                str(input_dir),
                "--batch",
                "--output",
                str(output_dir),
                "--format",
                "json",
                "--batch-error-log",
                str(error_log),
            ])

            self.assertEqual(code, 1)
            self.assertTrue((output_dir / "one.json").exists())
            failed = json.loads(error_log.read_text(encoding="utf-8").strip())
            self.assertIn("empty.txt", failed["input_path"])

    def test_cli_batch_logs_successes_when_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            input_dir.mkdir()
            (input_dir / "one.txt").write_text("سلام سلام project", encoding="utf-8")
            stderr = io.StringIO()

            with patch("sys.stderr", stderr):
                code = main([
                    str(input_dir),
                    "--batch",
                    "--output",
                    str(output_dir),
                    "--format",
                    "json",
                    "--json-logs",
                    "--batch-log-successes",
                ])

            self.assertEqual(code, 0)
            log_lines = [
                json.loads(line)
                for line in stderr.getvalue().splitlines()
                if line.strip()
            ]
            batch_messages = [
                line for line in log_lines
                if line["logger"] in ("ai_text_analyzer.batch", "ai_text_analyzer.cli")
            ]
            processed = [
                m for m in batch_messages if m["message"] == "batch_file_processed"
            ]
            completed = [
                m for m in batch_messages if m["message"] == "batch_completed"
            ]
            self.assertEqual(len(processed), 1)
            self.assertEqual(len(completed), 1)
            self.assertEqual(completed[0]["total_bytes_read"], 25)

    def test_cli_batch_uses_configured_workers(self):
        with tempfile.TemporaryDirectory() as directory:
            input_dir = Path(directory) / "input"
            output_dir = Path(directory) / "output"
            input_dir.mkdir()
            (input_dir / "one.txt").write_text("سلام سلام project", encoding="utf-8")
            (input_dir / "two.txt").write_text("alpha alpha beta", encoding="utf-8")

            code = main([
                str(input_dir),
                "--batch",
                "--output",
                str(output_dir),
                "--format",
                "json",
                "--batch-workers",
                "2",
            ])

            self.assertEqual(code, 0)
            self.assertTrue((output_dir / "one.json").exists())
            self.assertTrue((output_dir / "two.json").exists())

    def test_cli_rejects_file_larger_than_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("سلام project", encoding="utf-8")

            code = main([
                str(input_path),
                "--output",
                str(output_path),
                "--format",
                "json",
                "--max-input-bytes",
                "1",
            ])

            self.assertEqual(code, 42)

    def test_cli_accepts_fallback_encoding(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.txt"
            output_path = Path(directory) / "output.json"
            input_path.write_text("سلام سلام project", encoding="cp1256")

            code = main([
                str(input_path),
                "--output",
                str(output_path),
                "--format",
                "json",
                "--fallback-encoding",
                "cp1256",
            ])

            self.assertEqual(code, 0)
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["tokens"][0], {"token": "سلام", "count": 2})


if __name__ == "__main__":
    unittest.main()
