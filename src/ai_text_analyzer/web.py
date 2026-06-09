import html.parser
import logging
import urllib.parse
import urllib.request
from typing import Any

from .errors import AnalyzerError, ErrorCode

logger = logging.getLogger("ai_text_analyzer.web")


class WebSearchError(AnalyzerError):
    def __init__(self, message: str = "خطا در جستجوی وب.") -> None:
        super().__init__(ErrorCode.WEB_SEARCH_FAILED, message)


class _HTMLResultParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._results: list[dict[str, str]] = []
        self._in_title = False
        self._in_snippet = False
        self._current: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "a" and "result__a" in (attrs_dict.get("class", "") or ""):
            self._in_title = True
            self._current = {"title": "", "url": attrs_dict.get("href", ""), "snippet": ""}
        elif tag == "a" and self._current:
            href = attrs_dict.get("href", "")
            if href and not self._current["url"]:
                self._current["url"] = href
        elif tag == "span" and "result__snippet" in (attrs_dict.get("class", "") or ""):
            self._in_snippet = True
            if not self._current:
                self._current = {"title": "", "url": "", "snippet": ""}

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_title:
            self._in_title = False
        elif tag == "span" and self._in_snippet:
            self._in_snippet = False
            if self._current.get("title") or self._current.get("snippet"):
                self._results.append(self._current)
            self._current = {}

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._current["title"] += data
        elif self._in_snippet and "snippet" in self._current:
            self._current["snippet"] += data


_DUCK_URL = "https://lite.duckduckgo.com/lite/"


def search_duckduckgo(query: str, max_results: int = 5) -> list[dict[str, str]]:
    data = urllib.parse.urlencode({"q": query}).encode()
    req = urllib.request.Request(
        _DUCK_URL,
        data=data,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; AI-Text-Analyzer/1.0)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html_content = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError) as e:
        raise WebSearchError(f"خطا در ارتباط با سرویس جستجو: {e}") from e

    parser = _HTMLResultParser()
    parser.feed(html_content)
    results = parser._results[:max_results]

    if not results:
        logger.warning(
            "web_search_empty",
            extra={"payload": {"query": query}},
        )

    return results


def fetch_page(url: str, max_chars: int = 10000) -> str:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AI-Text-Analyzer/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError) as e:
        raise WebSearchError(f"خطا در دریافت صفحه: {e}") from e

    import re
    text = re.sub(r"<[^>]+>", " ", content)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]
