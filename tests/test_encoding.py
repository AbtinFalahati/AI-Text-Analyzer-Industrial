import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer.encoding import detect_encoding


class TestDetectEncoding(unittest.TestCase):
    def test_detect_utf8(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("سلام hello world")
            path = f.name
        try:
            enc = detect_encoding(path)
            self.assertEqual(enc, "utf-8")
        finally:
            Path(path).unlink(missing_ok=True)

    def test_detect_utf8_bom(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"\xef\xbb\xbf\xd8\xb3\xd9\x84\xd8\xa7\xd9\x85")
            path = f.name
        try:
            enc = detect_encoding(path)
            self.assertEqual(enc, "utf-8-sig")
        finally:
            Path(path).unlink(missing_ok=True)

    def test_detect_cp1256(self):
        raw = bytes([0xc7, 0xe1, 0xed, 0xda])
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(raw)
            path = f.name
        try:
            enc = detect_encoding(path)
            self.assertEqual(enc, "cp1256")
        finally:
            Path(path).unlink(missing_ok=True)

    def test_detect_empty_file_returns_utf8(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            path = f.name
        try:
            enc = detect_encoding(path)
            self.assertEqual(enc, "utf-8")
        finally:
            Path(path).unlink(missing_ok=True)

    def test_detect_utf16_le_bom(self):
        text = "hello".encode("utf-16-le")
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"\xff\xfe" + text)
            path = f.name
        try:
            enc = detect_encoding(path)
            self.assertEqual(enc, "utf-16-le")
        finally:
            Path(path).unlink(missing_ok=True)
