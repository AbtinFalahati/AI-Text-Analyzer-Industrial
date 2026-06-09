import logging
from pathlib import Path

from .errors import AnalyzerError, ErrorCode
from .logging_utils import timed


logger = logging.getLogger("ai_text_analyzer.ocr")

SUPPORTED_IMAGE_EXTENSIONS: set[str] = {
    ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif",
    ".pbm", ".pgm", ".ppm", ".webp",
}
SUPPORTED_DOCUMENT_EXTENSIONS: set[str] = {".pdf"}
SUPPORTED_OCR_EXTENSIONS: set[str] = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_DOCUMENT_EXTENSIONS


class OCRError(AnalyzerError):
    def __init__(self, message: str = "خطا در پردازش OCR.") -> None:
        super().__init__(ErrorCode.OCR_FAILED, message)


class OCRExtractor:
    def __init__(
        self,
        engine: str = "auto",
        language: str = "fas+eng",
        dpi: int = 300,
    ) -> None:
        self.engine = engine
        self.language = language
        self.dpi = dpi
        self._pytesseract: bool | None = None
        self._easyocr: bool | None = None
        self._easyocr_reader = None

    @property
    def pytesseract_available(self) -> bool:
        if self._pytesseract is None:
            try:
                import pytesseract  # noqa: F401
                self._pytesseract = True
            except ImportError:
                self._pytesseract = False
        return self._pytesseract

    @property
    def easyocr_available(self) -> bool:
        if self._easyocr is None:
            try:
                import easyocr  # noqa: F401
                self._easyocr = True
            except ImportError:
                self._easyocr = False
        return self._easyocr

    @property
    def available(self) -> bool:
        if self.engine == "tesseract":
            return self.pytesseract_available
        if self.engine == "easyocr":
            return self.easyocr_available
        return self.pytesseract_available or self.easyocr_available

    def _get_pil_image(self, path: Path) -> "Image":
        try:
            from PIL import Image
        except ImportError as error:
            raise OCRError("Pillow نصب نشده است. برای OCR نیاز به Pillow دارید.") from error

        try:
            return Image.open(path)
        except OSError as error:
            raise OCRError(f"خطا در باز کردن تصویر: {error}") from error

    def _extract_tesseract(self, path: Path) -> str:
        import pytesseract as tess

        image = self._get_pil_image(path)
        lang = self.language.replace("+", "+")
        try:
            text = tess.image_to_string(image, lang=lang)
        except OSError as error:
            raise OCRError(
                f"Tesseract خطا داد. مطمئن شو tesseract روی سیستم نصب هست و زبان {lang} پشتیبانی می‌شه: {error}",
            ) from error
        return text.strip()

    def _extract_easyocr(self, path: str) -> str:
        import easyocr as ocr

        lang_codes = self.language.replace("+", ",").split(",")
        lang_codes = [lc.strip() for lc in lang_codes if lc.strip()]

        if self._easyocr_reader is None:
            logger.info(
                "easyocr_reader_init",
                extra={"payload": {"languages": lang_codes}},
            )
            self._easyocr_reader = ocr.Reader(lang_codes, gpu=False)

        results = self._easyocr_reader.readtext(str(path))
        lines: list[str] = []
        for item in results:
            text: str = item[1]
            lines.append(text)
        return "\n".join(lines).strip()

    def extract_text(self, path: str | Path) -> str:
        file_path = Path(path)

        engine = self.engine
        if engine == "auto":
            if self.pytesseract_available:
                engine = "tesseract"
            elif self.easyocr_available:
                engine = "easyocr"
            else:
                raise OCRError(
                    "هیچ موتور OCRای در دسترس نیست. pytesseract یا easyocr را نصب کنید.",
                )

        logger.info(
            "ocr_engine_selected",
            extra={
                "payload": {
                    "engine": engine,
                    "language": self.language,
                    "dpi": self.dpi,
                    "path": str(file_path),
                },
            },
        )

        if engine == "tesseract":
            if not self.pytesseract_available:
                raise OCRError("موتور Tesseract در دسترس نیست. pytesseract را نصب کنید.")
        elif engine == "easyocr":
            if not self.easyocr_available:
                raise OCRError("موتور EasyOCR در دسترس نیست. easyocr را نصب کنید.")
        elif engine not in ("auto", "tesseract", "easyocr"):
            raise OCRError(f"موتور OCR ناشناخته: {engine}")

        if not file_path.exists():
            raise OCRError(f"فایل پیدا نشد: {file_path}")

        with timed(logger, "ocr_extract_engine", payload={
            "engine": engine,
            "language": self.language,
            "path": str(file_path),
        }):
            if engine == "tesseract":
                text = self._extract_tesseract(file_path)
            elif engine == "easyocr":
                text = self._extract_easyocr(file_path)
            else:
                raise OCRError(f"موتور OCR ناشناخته: {engine}")

        if not text:
            logger.warning(
                "ocr_empty_result",
                extra={"payload": {"path": str(file_path), "engine": engine}},
            )

        return text
