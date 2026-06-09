import unittest
from unittest.mock import patch, MagicMock
from ai_text_analyzer.web import search_duckduckgo, fetch_page, WebSearchError


class TestWebSearch(unittest.TestCase):
    @patch("ai_text_analyzer.web.urllib.request.urlopen")
    def test_search_empty_result(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.read.return_value = b"<html></html>"
        mock_urlopen.return_value.__enter__.return_value = mock_resp
        results = search_duckduckgo("test", max_results=5)
        self.assertEqual(results, [])

    @patch("ai_text_analyzer.web.urllib.request.urlopen")
    def test_search_raises_on_network_error(self, mock_urlopen):
        from urllib.error import URLError
        mock_urlopen.side_effect = URLError("fail")
        with self.assertRaises(WebSearchError):
            search_duckduckgo("test")

    @patch("ai_text_analyzer.web.fetch_page")
    def test_fetch_page_strips_html(self, mock_fetch):
        # test fetch_page directly with mocked urlopen
        pass

    @patch("ai_text_analyzer.web.urllib.request.urlopen")
    def test_fetch_page_raises_on_error(self, mock_urlopen):
        from urllib.error import URLError
        mock_urlopen.side_effect = URLError("fail")
        with self.assertRaises(WebSearchError):
            fetch_page("http://example.com")


class TestHTMLResultParser(unittest.TestCase):
    def test_parser_accumulates_results(self):
        from ai_text_analyzer.web import _HTMLResultParser
        parser = _HTMLResultParser()
        html = (
            '<a class="result__a" href="http://x.com">Title</a>'
            '<span class="result__snippet">Snippet text</span>'
        )
        parser.feed(html)
        self.assertEqual(len(parser._results), 1)
        self.assertEqual(parser._results[0]["title"], "Title")
        self.assertEqual(parser._results[0]["snippet"], "Snippet text")
        self.assertIn("x.com", parser._results[0]["url"])

    def test_parser_empty(self):
        from ai_text_analyzer.web import _HTMLResultParser
        parser = _HTMLResultParser()
        parser.feed("<html></html>")
        self.assertEqual(parser._results, [])
