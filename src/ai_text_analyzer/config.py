import codecs
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from .errors import ConfigReadError, InvalidConfigError
from .ocr import SUPPORTED_OCR_EXTENSIONS
from .stopwords import VALID_DOMAINS

VALID_OCR_ENGINES = {"auto", "tesseract", "easyocr"}


@dataclass(frozen=True)
class AnalyzerConfig:
    min_token_len: int = 2
    min_freq: int = 1
    output_path: str = "output.tsv"
    output_format: str = "tsv"
    stopwords_path: Optional[str] = None
    include_header: bool = False
    top_n: Optional[int] = None
    encoding: str = "utf-8"
    fallback_encodings: tuple[str, ...] = ("utf-8-sig", "cp1256")
    stream_files: bool = True
    max_input_bytes: Optional[int] = None
    batch_error_log_path: Optional[str] = None
    batch_workers: int = 1
    enable_persian_stemming: bool = False
    enable_hazm_lemmatization: bool = False
    domain: str | None = None
    parallel_workers: int = 1
    batch_log_successes: bool = False
    ocr_enabled: bool = False
    ocr_engine: str = "auto"
    ocr_language: str = "fas+eng"
    ocr_dpi: int = 300
    cache_enabled: bool = True
    cache_max_entries: int = 1000
    cache_dir: str | None = None
    api_enabled: bool = False
    api_host: str = "127.0.0.1"
    api_port: int = 8899
    progress_enabled: bool = True
    watch_enabled: bool = False
    watch_poll_interval: float = 5.0

    def validate(self) -> None:
        if self.min_token_len < 1:
            raise InvalidConfigError("min_token_len باید حداقل ۱ باشد.")
        if self.min_freq < 1:
            raise InvalidConfigError("min_freq باید حداقل ۱ باشد.")
        if not self.output_path:
            raise InvalidConfigError("output_path نمی‌تواند خالی باشد.")
        if self.output_format not in {"tsv", "csv", "json"}:
            raise InvalidConfigError("output_format باید یکی از tsv، csv یا json باشد.")
        if self.top_n is not None and self.top_n < 1:
            raise InvalidConfigError("top_n باید حداقل ۱ باشد.")
        if not self.encoding:
            raise InvalidConfigError("encoding نمی‌تواند خالی باشد.")
        self._validate_encoding(self.encoding)
        for encoding in self.fallback_encodings:
            if not encoding:
                raise InvalidConfigError("fallback_encodings نمی‌تواند مقدار خالی داشته باشد.")
            self._validate_encoding(encoding)
        if self.max_input_bytes is not None and self.max_input_bytes < 1:
            raise InvalidConfigError("max_input_bytes باید حداقل ۱ باشد.")
        if self.batch_workers < 1:
            raise InvalidConfigError("batch_workers باید حداقل ۱ باشد.")
        if self.parallel_workers < 1:
            raise InvalidConfigError("parallel_workers باید حداقل ۱ باشد.")
        if self.domain is not None and self.domain not in VALID_DOMAINS:
            raise InvalidConfigError(
                f"domain باید یکی از {sorted(VALID_DOMAINS)} باشد.",
            )
        if self.ocr_enabled and self.ocr_engine not in VALID_OCR_ENGINES:
            raise InvalidConfigError(
                f"ocr_engine باید یکی از {sorted(VALID_OCR_ENGINES)} باشد.",
            )
        if self.ocr_dpi < 72:
            raise InvalidConfigError("ocr_dpi باید حداقل ۷۲ باشد.")
        if self.cache_max_entries < 1:
            raise InvalidConfigError("cache_max_entries باید حداقل ۱ باشد.")

    def _validate_encoding(self, encoding: str) -> None:
        try:
            codecs.lookup(encoding)
        except LookupError as error:
            raise InvalidConfigError(f"encoding پشتیبانی نمی‌شود: {encoding}") from error


def load_config(path: str) -> AnalyzerConfig:
    config_path = Path(path)
    try:
        raw_config: dict[str, Any] = json.loads(
            config_path.read_text(encoding="utf-8"),
        )
    except OSError as error:
        raise ConfigReadError(str(config_path), str(error)) from error
    except json.JSONDecodeError as error:
        raise ConfigReadError(str(config_path), str(error)) from error

    try:
        config = AnalyzerConfig(**raw_config)
    except TypeError as error:
        raise ConfigReadError(str(config_path), str(error)) from error

    config.validate()
    return config
