import io
import json
import logging
import unittest

from ai_text_analyzer.logging_utils import (
    JsonFormatter,
    configure_logging,
    set_correlation_id,
    get_correlation_id,
    safe_payload,
    timed,
)


class CorrelationIdTest(unittest.TestCase):
    def test_set_and_get(self):
        cid = set_correlation_id("abc123")
        self.assertEqual(get_correlation_id(), "abc123")
        self.assertEqual(cid, "abc123")

    def test_auto_generated(self):
        cid = set_correlation_id()
        self.assertEqual(len(cid), 12)
        self.assertEqual(get_correlation_id(), cid)

    def test_thread_isolation(self):
        set_correlation_id("main")
        results: list[str] = []

        import threading
        def worker() -> None:
            cid = set_correlation_id()
            results.append((get_correlation_id(), cid))

        t = threading.Thread(target=worker)
        t.start()
        t.join()

        self.assertEqual(get_correlation_id(), "main")
        self.assertNotEqual(results[0][0], "main")


class SafePayloadTest(unittest.TestCase):
    def test_redacts_password(self):
        result = safe_payload({"password": "secret123"})
        self.assertEqual(result["password"], "***REDACTED***")

    def test_redacts_api_key(self):
        result = safe_payload({"api_key": "sk-123456"})
        self.assertEqual(result["api_key"], "***REDACTED***")

    def test_redacts_api_key_in_composite_name(self):
        result = safe_payload({"my_api_key": "sk-123"})
        self.assertEqual(result["my_api_key"], "***REDACTED***")

    def test_passes_safe_fields(self):
        result = safe_payload({"input_path": "/data/file.txt", "count": 42})
        self.assertEqual(result["input_path"], "/data/file.txt")
        self.assertEqual(result["count"], 42)

    def test_bytes_placeholder(self):
        result = safe_payload({"data": b"hello"})
        self.assertEqual(result["data"], "<5 bytes>")


class JsonFormatterTest(unittest.TestCase):
    def setUp(self):
        self.formatter = JsonFormatter()
        self.logger = logging.getLogger("test_json_formatter")
        self.logger.setLevel(logging.DEBUG)
        self.stream = io.StringIO()
        handler = logging.StreamHandler(self.stream)
        handler.setFormatter(self.formatter)
        self.logger.handlers = []
        self.logger.addHandler(handler)

    def get_last_json(self) -> dict:
        output = self.stream.getvalue()
        return json.loads(output.strip().splitlines()[-1])

    def test_basic_format(self):
        self.logger.info("test message")
        data = self.get_last_json()
        self.assertEqual(data["level"], "INFO")
        self.assertEqual(data["message"], "test message")
        self.assertEqual(data["logger"], "test_json_formatter")

    def test_timestamp_included(self):
        self.logger.info("msg")
        data = self.get_last_json()
        self.assertIn("timestamp", data)

    def test_payload_included(self):
        self.logger.info("msg", extra={"payload": {"tokens": 42}})
        data = self.get_last_json()
        self.assertEqual(data["tokens"], 42)

    def test_reserved_keys_protected(self):
        self.logger.info("original", extra={"payload": {"message": "override"}})
        data = self.get_last_json()
        self.assertEqual(data["message"], "original")

    def test_correlation_id_included(self):
        set_correlation_id("corr123")
        self.logger.info("msg")
        data = self.get_last_json()
        self.assertEqual(data["correlation_id"], "corr123")

    def test_sensitive_data_redacted_in_logs(self):
        self.logger.info("login", extra={"payload": {"password": "hunter2"}})
        data = self.get_last_json()
        self.assertEqual(data["password"], "***REDACTED***")


class TimedContextTest(unittest.TestCase):
    def test_timed_logs_elapsed(self):
        logger = logging.getLogger("test_timed")
        logger.setLevel(logging.DEBUG)
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(JsonFormatter())
        logger.handlers = []
        logger.addHandler(handler)

        with timed(logger, "test_event", payload={"key": "value"}):
            pass

        output = stream.getvalue()
        self.assertIn("test_event", output)
        data = json.loads(output.strip())
        self.assertEqual(data["event"], "test_event")
        self.assertEqual(data["status"], "ok")
        self.assertIn("elapsed_seconds", data)
        self.assertEqual(data["key"], "value")


class ConfigureLoggingTest(unittest.TestCase):
    def test_json_logs_with_correlation(self):
        configure_logging("DEBUG", json_logs=True, correlation_id=True)
        root = logging.getLogger()
        self.assertEqual(len(root.handlers), 1)

    def test_text_logs(self):
        configure_logging("INFO", json_logs=False)
        root = logging.getLogger()
        self.assertEqual(len(root.handlers), 1)
        self.assertFalse(hasattr(root.filters, "correlation_id"))


if __name__ == "__main__":
    unittest.main()
