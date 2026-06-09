import unittest
from io import BytesIO

from ai_text_analyzer.api import _AnalyzerHandler
from ai_text_analyzer.config import AnalyzerConfig


class TestAnalyzerHandler(unittest.TestCase):
    def setUp(self):
        _AnalyzerHandler.config = AnalyzerConfig(stream_files=True, cache_enabled=False, progress_enabled=False)

    def _make_handler(self):
        handler = _AnalyzerHandler.__new__(_AnalyzerHandler)
        handler.config = _AnalyzerHandler.config
        handler.analyzer = None
        handler.path = "/"
        handler.command = "GET"
        handler.headers = {}
        handler.rfile = BytesIO(b"")
        handler.wfile = BytesIO()
        handler.close_connection = True
        handler.request_version = "HTTP/1.0"
        handler.requestline = "GET / HTTP/1.0"
        return handler

    def test_build_config_default(self):
        handler = self._make_handler()
        config = handler._build_config({})
        self.assertIsNotNone(config)
        self.assertTrue(config.stream_files)

    def test_build_config_with_overrides(self):
        handler = self._make_handler()
        config = handler._build_config({"top_n": 10, "min_freq": 3})
        self.assertEqual(config.top_n, 10)
        self.assertEqual(config.min_freq, 3)

    def test_health_response(self):
        handler = self._make_handler()
        handler.path = "/health"
        responses: list = []

        def fake_send_json(data, status=200):
            responses.append((data, status))

        handler._send_json = fake_send_json
        handler.do_GET()
        self.assertTrue(responses)
        data, status = responses[0]
        self.assertTrue(data["success"])
        self.assertEqual(data["status"], "ok")

    def test_unknown_path_returns_404(self):
        handler = self._make_handler()
        handler.path = "/unknown"
        errors: list = []

        def fake_error(msg, status=400):
            errors.append((msg, status))

        handler._send_error_json = fake_error
        handler.do_GET()
        self.assertTrue(errors)
        self.assertEqual(errors[0][1], 404)

    def test_analyze_empty_body(self):
        handler = self._make_handler()
        handler.path = "/analyze"
        handler.command = "POST"
        handler.headers = {"Content-Length": "0"}
        handler.rfile = BytesIO(b"")
        errors: list = []

        def fake_error(msg, status=400):
            errors.append((msg, status))

        handler._send_error_json = fake_error
        handler.do_POST()
        self.assertTrue(errors)
        self.assertEqual(errors[0][1], 400)

    def test_analyze_valid_request(self):
        import json
        handler = self._make_handler()
        handler.path = "/analyze"
        handler.command = "POST"
        body = json.dumps({"text": "hello world"}).encode()
        handler.headers = {"Content-Length": str(len(body))}
        handler.rfile = BytesIO(body)
        responses: list = []

        def fake_send_json(data, status=200):
            responses.append((data, status))

        handler._send_json = fake_send_json
        handler.do_POST()
        self.assertTrue(responses)
        data, status = responses[0]
        self.assertTrue(data["success"])
        self.assertIn("data", data)
