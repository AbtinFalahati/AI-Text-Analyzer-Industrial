import tempfile
import unittest
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.cli import main
from ai_text_analyzer.errors import ErrorCode
from ai_text_analyzer.ocr import (
    OCRExtractor,
    SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_DOCUMENT_EXTENSIONS,
    SUPPORTED_OCR_EXTENSIONS,
    OCRError,
)


class OCRExtensionTest(unittest.TestCase):
    def test_supported_image_extensions_defined(self):
        self.assertIn(".png", SUPPORTED_IMAGE_EXTENSIONS)
        self.assertIn(".jpg", SUPPORTED_IMAGE_EXTENSIONS)
        self.assertIn(".jpeg", SUPPORTED_IMAGE_EXTENSIONS)
        self.assertIn(".bmp", SUPPORTED_IMAGE_EXTENSIONS)
        self.assertIn(".tiff", SUPPORTED_IMAGE_EXTENSIONS)
        self.assertIn(".webp", SUPPORTED_IMAGE_EXTENSIONS)

    def test_supported_document_extensions_defined(self):
        self.assertIn(".pdf", SUPPORTED_DOCUMENT_EXTENSIONS)

    def test_supported_ocr_extensions_union(self):
        for ext in SUPPORTED_IMAGE_EXTENSIONS:
            self.assertIn(ext, SUPPORTED_OCR_EXTENSIONS)
        for ext in SUPPORTED_DOCUMENT_EXTENSIONS:
            self.assertIn(ext, SUPPORTED_OCR_EXTENSIONS)

    def test_ocr_extension_count(self):
        total = len(SUPPORTED_IMAGE_EXTENSIONS) + len(SUPPORTED_DOCUMENT_EXTENSIONS)
        self.assertEqual(len(SUPPORTED_OCR_EXTENSIONS), total)


class OCRExtractorTest(unittest.TestCase):
    def test_default_engine_is_auto(self):
        extractor = OCRExtractor()
        self.assertEqual(extractor.engine, "auto")

    def test_custom_engine(self):
        extractor = OCRExtractor(engine="tesseract")
        self.assertEqual(extractor.engine, "tesseract")

    def test_custom_language(self):
        extractor = OCRExtractor(language="ara+eng")
        self.assertEqual(extractor.language, "ara+eng")

    def test_custom_dpi(self):
        extractor = OCRExtractor(dpi=600)
        self.assertEqual(extractor.dpi, 600)

    def test_no_ocr_libraries_available(self):
        extractor = OCRExtractor()
        self.assertFalse(extractor.available)

    def test_pytesseract_not_available(self):
        extractor = OCRExtractor()
        self.assertFalse(extractor.pytesseract_available)

    def test_easyocr_not_available(self):
        extractor = OCRExtractor()
        self.assertFalse(extractor.easyocr_available)

    def test_auto_engine_raises_when_none_available(self):
        extractor = OCRExtractor()
        with self.assertRaises(OCRError) as ctx:
            extractor.extract_text("/nonexistent/file.png")
        self.assertIn("هیچ موتور OCRای", str(ctx.exception))

    def test_tesseract_engine_raises_when_not_available(self):
        extractor = OCRExtractor(engine="tesseract")
        with self.assertRaises(OCRError) as ctx:
            extractor.extract_text("/nonexistent/file.png")
        self.assertIn("Tesseract", str(ctx.exception))

    def test_easyocr_engine_raises_when_not_available(self):
        extractor = OCRExtractor(engine="easyocr")
        with self.assertRaises(OCRError) as ctx:
            extractor.extract_text("/nonexistent/file.png")
        self.assertIn("EasyOCR", str(ctx.exception))

    def test_extract_text_raises_on_missing_file(self):
        extractor = OCRExtractor(engine="tesseract")
        with self.assertRaises(OCRError) as ctx:
            extractor.extract_text("/tmp/nonexistent_file_12345.png")
        self.assertIn("Tesseract", str(ctx.exception))


class OCRErrorCodeTest(unittest.TestCase):
    def test_ocr_error_code_defined(self):
        self.assertEqual(ErrorCode.OCR_FAILED.value, 70)

    def test_ocr_error_contains_code(self):
        error = OCRError("test")
        self.assertEqual(error.code, ErrorCode.OCR_FAILED)
        self.assertEqual(error.code.value, 70)


class AnalyzerOCRDetectionTest(unittest.TestCase):
    def test_analyzer_detects_png_as_ocr_file(self):
        with tempfile.TemporaryDirectory() as directory:
            img_path = Path(directory) / "test.png"
            img_path.write_text("fake png content", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig())
            self.assertTrue(analyzer._is_ocr_file(img_path))

    def test_analyzer_detects_jpg_as_ocr_file(self):
        with tempfile.TemporaryDirectory() as directory:
            img_path = Path(directory) / "photo.jpg"
            img_path.write_text("fake jpg content", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig())
            self.assertTrue(analyzer._is_ocr_file(img_path))

    def test_analyzer_detects_txt_as_non_ocr_file(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            txt_path.write_text("hello", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig())
            self.assertFalse(analyzer._is_ocr_file(txt_path))

    def test_analyzer_detects_pdf_as_ocr_file(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "doc.pdf"
            pdf_path.write_text("fake pdf content", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig())
            self.assertTrue(analyzer._is_ocr_file(pdf_path))

    def test_analyzer_raises_on_image_without_ocr_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            img_path = Path(directory) / "test.png"
            img_path.write_text("fake png", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(ocr_enabled=False))
            with self.assertRaises(Exception) as ctx:
                analyzer.analyze_file(str(img_path))
            self.assertIn("--ocr", str(ctx.exception))

    def test_analyzer_raises_on_pdf_without_ocr_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "doc.pdf"
            pdf_path.write_text("fake pdf", encoding="utf-8")

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(ocr_enabled=False))
            with self.assertRaises(Exception) as ctx:
                analyzer.analyze_file(str(pdf_path))
            self.assertIn("--ocr", str(ctx.exception))

    def test_txt_file_is_unaffected_by_ocr_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            txt_path.write_text("hello world test", encoding="utf-8")
            out_path = Path(directory) / "out.json"

            analyzer = BilingualTextAnalyzer(AnalyzerConfig(
                output_path=str(out_path),
                ocr_enabled=True,
            ))
            result = analyzer.analyze_file(str(txt_path))
            self.assertGreater(result.total_tokens, 0)

    def test_ocr_enabled_config_validation(self):
        config = AnalyzerConfig(ocr_enabled=True, ocr_dpi=50)
        with self.assertRaises(Exception) as ctx:
            config.validate()
        self.assertIn("ocr_dpi", str(ctx.exception))

    def test_ocr_engine_validation(self):
        config = AnalyzerConfig(ocr_enabled=True, ocr_engine="invalid")
        with self.assertRaises(Exception) as ctx:
            config.validate()
        self.assertIn("ocr_engine", str(ctx.exception))


class AnalyzerCLIOCRTest(unittest.TestCase):
    def test_cli_ocr_flag_passes_to_config(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            out_path = Path(directory) / "output.json"
            txt_path.write_text("hello world", encoding="utf-8")

            code = main([
                str(txt_path),
                "--output", str(out_path),
                "--format", "json",
                "--ocr",
            ])
            self.assertEqual(code, 0)

    def test_cli_ocr_engine_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            out_path = Path(directory) / "output.tsv"
            txt_path.write_text("hello world", encoding="utf-8")

            code = main([
                str(txt_path),
                "--output", str(out_path),
                "--ocr",
                "--ocr-engine", "tesseract",
            ])
            self.assertEqual(code, 0)

    def test_cli_ocr_language_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            out_path = Path(directory) / "output.tsv"
            txt_path.write_text("hello world", encoding="utf-8")

            code = main([
                str(txt_path),
                "--output", str(out_path),
                "--ocr",
                "--ocr-language", "ara+eng",
            ])
            self.assertEqual(code, 0)

    def test_cli_ocr_dpi_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            txt_path = Path(directory) / "text.txt"
            out_path = Path(directory) / "output.tsv"
            txt_path.write_text("hello world", encoding="utf-8")

            code = main([
                str(txt_path),
                "--output", str(out_path),
                "--ocr",
                "--ocr-dpi", "600",
            ])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
