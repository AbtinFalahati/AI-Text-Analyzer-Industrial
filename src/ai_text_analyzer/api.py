import json
import logging
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Any

from .analyzer import BilingualTextAnalyzer
from .cache import CacheProvider
from .config import AnalyzerConfig
from .errors import AnalyzerError

logger = logging.getLogger("ai_text_analyzer.api")


class _AnalyzerHandler(BaseHTTPRequestHandler):
    analyzer: BilingualTextAnalyzer | None = None
    config: AnalyzerConfig | None = None

    def log_message(self, fmt, *args):
        logger.debug(fmt, extra={"payload": {"args": args}})

    def _send_json(self, data: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message: str, status: int = 400) -> None:
        self._send_json({"success": False, "error": message}, status)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/health":
            stats = {}
            if self.analyzer and self.analyzer.cache:
                stats = self.analyzer.cache.stats()
            self._send_json({
                "success": True,
                "status": "ok",
                "version": "0.8.0",
                "cache": stats,
            })

        elif path == "/stats":
            if not self.analyzer or not self.analyzer.cache:
                self._send_error_json("کش فعال نیست", 503)
                return
            self._send_json({
                "success": True,
                "data": self.analyzer.cache.stats(),
            })

        else:
            self._send_error_json("مسیر نامعتبر", 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path not in ("/analyze",):
            self._send_error_json("مسیر نامعتبر", 404)
            return

        content_len = int(self.headers.get("Content-Length", 0))
        if content_len == 0:
            self._send_error_json("بدنه درخواست خالی است")
            return

        try:
            body = json.loads(self.rfile.read(content_len))
        except (json.JSONDecodeError, UnicodeError):
            self._send_error_json("JSON نامعتبر")
            return

        text = body.get("text", "")
        if not text.strip():
            self._send_error_json("متن ورودی خالی است")
            return

        config_overrides = body.get("config", {})
        config = self._build_config(config_overrides)

        analyzer = BilingualTextAnalyzer(config)
        result = analyzer.process_text(text)

        if not result.success:
            self._send_json({
                "success": False,
                "code": result.code,
                "message": result.message,
            }, 422)
            return

        data = result.data
        self._send_json({
            "success": True,
            "data": {
                "tokens": [{"token": t, "count": c} for t, c in data.tokens],
                "total_tokens": data.total_tokens,
                "total_unique_tokens": data.total_unique_tokens,
                "source_lines": data.source_lines,
                "bytes_read": data.bytes_read,
            },
        })

    def _build_config(self, overrides: dict[str, Any]) -> AnalyzerConfig:
        base = AnalyzerConfig()
        if self.config:
            base = self.config
        values = {
            field.name: getattr(base, field.name)
            for field in __import__("dataclasses").fields(AnalyzerConfig)
        }
        for key, value in overrides.items():
            if hasattr(AnalyzerConfig, key) and value is not None:
                values[key] = value
        return AnalyzerConfig(**values)


def serve(
    config: AnalyzerConfig,
    host: str = "127.0.0.1",
    port: int = 8899,
) -> None:
    _AnalyzerHandler.config = config
    _AnalyzerHandler.analyzer = BilingualTextAnalyzer(config)
    server = HTTPServer((host, port), _AnalyzerHandler)
    logger.info(
        "api_start",
        extra={"payload": {"host": host, "port": port}},
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("api_shutdown")
        server.server_close()
