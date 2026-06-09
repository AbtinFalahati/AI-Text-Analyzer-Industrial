import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .cache import CacheProvider
from .config import AnalyzerConfig
from .encoding import detect_encoding
from .errors import (
    AnalyzerError,
    EmptyInputError,
    ErrorCode,
    InputFileNotFoundError,
    InputReadError,
    InputTooLargeError,
)
from .exporters import export_result
from .lemmatizer import PersianLemmatizer
from .logging_utils import timed
from .models import AnalysisResult, OperationResult
from .normalizer import PersianEnglishNormalizer
from .ocr import OCRError, OCRExtractor, SUPPORTED_OCR_EXTENSIONS
from .stopwords import StopwordProvider
from .tokenizer import RegexTokenizer


logger = logging.getLogger("ai_text_analyzer.analyzer")


class BilingualTextAnalyzer:
    def __init__(self, config: AnalyzerConfig | None = None):
        if config is None:
            config = AnalyzerConfig()
        config.validate()
        self.config = config
        self.normalizer = PersianEnglishNormalizer()
        self.tokenizer = RegexTokenizer()
        self.stopwords = StopwordProvider(
            self.normalizer,
            self.tokenizer,
        ).load(config.stopwords_path, domain=config.domain)
        self.lemmatizer = PersianLemmatizer(
            use_hazm=config.enable_hazm_lemmatization,
        )
        self.cache: CacheProvider | None = None
        if config.cache_enabled:
            self.cache = CacheProvider(
                cache_dir=config.cache_dir,
                max_entries=config.cache_max_entries,
            )

    def analyze(self, text: str, source_lines: int = 0) -> AnalysisResult:
        if not text.strip():
            raise EmptyInputError()

        with timed(logger, "analyze", payload={
            "source_lines": source_lines,
            "text_bytes": len(text.encode(self.config.encoding, errors="ignore")),
        }):
            if self.config.parallel_workers > 1 and source_lines > 1:
                counts, total_tokens = self._count_text_parallel(text)
            else:
                counts, total_tokens = self._count_text(text)
            return self._result_from_counts(
                counts,
                total_tokens=total_tokens,
                source_lines=source_lines,
                bytes_read=len(text.encode(self.config.encoding, errors="ignore")),
            )

    def _candidate_encodings(self, path: str | Path | None = None) -> list[str]:
        encodings: list[str] = []
        if path is not None and self.config.encoding == "utf-8":
            try:
                detected = detect_encoding(path)
                if detected.lower() != "utf-8":
                    encodings.append(detected)
            except Exception:
                pass
        for encoding in (self.config.encoding, *self.config.fallback_encodings):
            normalized_encoding = encoding.lower()
            if normalized_encoding not in {
                existing.lower()
                for existing in encodings
            }:
                encodings.append(encoding)
        return encodings

    def _count_text(self, text: str) -> tuple[Counter[str], int]:
        normalized = self.normalizer.normalize(text)
        tokens = self.tokenizer.tokenize(normalized)
        filtered = [
            self._normalize_token(token)
            for token in tokens
            if len(token) >= self.config.min_token_len
            and token not in self.stopwords
        ]

        if not filtered:
            raise EmptyInputError("پس از نرمال‌سازی، توکن معتبری برای تحلیل پیدا نشد.")

        return Counter(filtered), len(filtered)

    def _count_text_chunk(self, chunk: str) -> tuple[Counter[str], int]:
        normalized = self.normalizer.normalize(chunk)
        tokens = self.tokenizer.tokenize(normalized)
        filtered = [
            self._normalize_token(token)
            for token in tokens
            if len(token) >= self.config.min_token_len
            and token not in self.stopwords
        ]
        return Counter(filtered), len(filtered)

    def _count_text_parallel(self, text: str) -> tuple[Counter[str], int]:
        lines = text.splitlines()
        if len(lines) < self.config.parallel_workers:
            return self._count_text(text)

        n_workers = min(self.config.parallel_workers, len(lines))
        chunks: list[str] = []
        chunk_size = max(1, len(lines) // n_workers)
        for i in range(0, len(lines), chunk_size):
            chunks.append("\n".join(lines[i:i + chunk_size]))

        logger.info(
            "parallel_start",
            extra={
                "payload": {
                    "total_lines": len(lines),
                    "chunks": len(chunks),
                    "workers": n_workers,
                    "chunk_size": chunk_size,
                },
            },
        )

        total_counts: Counter[str] = Counter()
        total_filtered = 0
        completed = 0
        with ThreadPoolExecutor(max_workers=n_workers) as executor:
            futures = [executor.submit(self._count_text_chunk, chunk) for chunk in chunks]
            for future in futures:
                chunk_counts, chunk_total = future.result()
                total_counts.update(chunk_counts)
                total_filtered += chunk_total
                completed += 1

        logger.info(
            "parallel_done",
            extra={
                "payload": {
                    "total_lines": len(lines),
                    "chunks": len(chunks),
                    "completed_chunks": completed,
                    "total_tokens": total_filtered,
                },
            },
        )

        if not total_counts:
            raise EmptyInputError("پس از نرمال‌سازی، توکن معتبری برای تحلیل پیدا نشد.")
        return total_counts, total_filtered

    def _normalize_token(self, token: str) -> str:
        if not self.config.enable_persian_stemming:
            return token
        return self.lemmatizer.lemmatize(token)

    def _result_from_counts(
        self,
        counts: Counter[str],
        total_tokens: int,
        source_lines: int = 0,
        bytes_read: int = 0,
    ) -> AnalysisResult:
        items = [
            (token, count)
            for token, count in counts.items()
            if count >= self.config.min_freq
        ]
        items.sort(key=lambda item: (-item[1], item[0]))

        if self.config.top_n is not None:
            items = items[:self.config.top_n]

        if not items:
            raise EmptyInputError("پس از اعمال حداقل تکرار، توکن معتبری باقی نماند.")

        return AnalysisResult(
            tokens=items,
            total_tokens=total_tokens,
            source_lines=source_lines,
            bytes_read=bytes_read,
        )

    def _is_ocr_file(self, path: Path) -> bool:
        return path.suffix.lower() in SUPPORTED_OCR_EXTENSIONS

    def _analyze_ocr_file(self, path: Path) -> AnalysisResult:
        file_size = path.stat().st_size
        file_type = path.suffix.lower()
        logger.info(
            "ocr_file_open",
            extra={
                "payload": {
                    "input_path": str(path),
                    "file_size_bytes": file_size,
                    "file_type": file_type,
                    "ocr_engine": self.config.ocr_engine,
                    "ocr_language": self.config.ocr_language,
                    "ocr_dpi": self.config.ocr_dpi,
                },
            },
        )

        extractor = OCRExtractor(
            engine=self.config.ocr_engine,
            language=self.config.ocr_language,
            dpi=self.config.ocr_dpi,
        )
        with timed(logger, "ocr_extract", payload={
            "input_path": str(path),
            "file_type": file_type,
            "file_size_bytes": file_size,
        }):
            text = extractor.extract_text(path)

        if not text:
            logger.warning(
                "ocr_empty",
                extra={"payload": {"input_path": str(path), "file_type": file_type}},
            )

        logger.info(
            "ocr_extracted",
            extra={
                "payload": {
                    "input_path": str(path),
                    "text_length": len(text),
                    "text_lines": len(text.splitlines()),
                },
            },
        )

        result = self.analyze(text, source_lines=len(text.splitlines()))
        return AnalysisResult(
            tokens=result.tokens,
            total_tokens=result.total_tokens,
            source_lines=result.source_lines,
            bytes_read=file_size,
        )

    def analyze_file(self, input_path: str) -> AnalysisResult:
        path = Path(input_path)
        if not path.exists():
            raise InputFileNotFoundError(str(path))
        if not path.is_file():
            raise InputReadError(str(path), "مسیر ورودی فایل نیست.")
        self._validate_file_size(path)

        is_ocr = self._is_ocr_file(path)
        if is_ocr and not self.config.ocr_enabled:
            raise InputReadError(
                str(path),
                "این فایل تصویری/PDF است. برای پردازش از --ocr استفاده کنید.",
            )

        if is_ocr and self.config.ocr_enabled:
            return self._analyze_ocr_file(path)

        if self.cache is not None:
            cached = self.cache.get(path, self.config)
            if cached is not None:
                return cached

        result = self._analyze_text_file(path)

        if self.cache is not None:
            self.cache.set(path, self.config, result)

        return result

    def _analyze_text_file(self, path: Path) -> AnalysisResult:
        file_size = path.stat().st_size
        logger.info(
            "file_open",
            extra={
                "payload": {
                    "input_path": str(path),
                    "file_size_bytes": file_size,
                    "streaming": self.config.stream_files,
                    "encoding": self.config.encoding,
                    "parallel_workers": self.config.parallel_workers,
                },
            },
        )

        if self.config.stream_files:
            return self.analyze_file_streaming(path)
        return self.analyze_file_in_memory(path)

    def _validate_file_size(self, path: Path) -> None:
        if self.config.max_input_bytes is None:
            return
        try:
            size = path.stat().st_size
        except OSError as error:
            raise InputReadError(str(path), str(error)) from error
        if size > self.config.max_input_bytes:
            raise InputTooLargeError(str(path), size, self.config.max_input_bytes)

    def analyze_file_in_memory(self, path: Path) -> AnalysisResult:
        last_error: UnicodeError | None = None
        for encoding in self._candidate_encodings(path):
            try:
                text = path.read_text(encoding=encoding)
            except UnicodeError as error:
                logger.warning(
                    "encoding_fallback",
                    extra={
                        "payload": {
                            "input_path": str(path),
                            "failed_encoding": encoding,
                            "error": str(error),
                        },
                    },
                )
                last_error = error
                continue
            except OSError as error:
                raise InputReadError(str(path), str(error)) from error

            result = self.analyze(text, source_lines=len(text.splitlines()))
            return AnalysisResult(
                tokens=result.tokens,
                total_tokens=result.total_tokens,
                source_lines=result.source_lines,
                bytes_read=len(text.encode(encoding, errors="ignore")),
            )

        if last_error is not None:
            raise InputReadError(str(path), str(last_error)) from last_error
        raise InputReadError(str(path), "هیچ encoding قابل استفاده‌ای پیدا نشد.")

    def _count_file_streaming_with_encoding(
        self,
        path: Path,
        encoding: str,
    ) -> AnalysisResult:
        counts: Counter[str] = Counter()
        total_tokens = 0
        source_lines = 0
        bytes_read = 0

        workers = self.config.parallel_workers if self.config.parallel_workers > 1 else 1

        try:
            with path.open("r", encoding=encoding) as input_file:
                if workers == 1:
                    for line in input_file:
                        source_lines += 1
                        bytes_read += len(line.encode(encoding, errors="ignore"))
                        try:
                            line_counts, line_token_count = self._count_text(line)
                        except EmptyInputError:
                            continue
                        counts.update(line_counts)
                        total_tokens += line_token_count
                else:
                    logger.info(
                        "parallel_streaming_start",
                        extra={
                            "payload": {
                                "workers": workers,
                                "encoding": encoding,
                                "buffer_size": 500,
                            },
                        },
                    )
                    with ThreadPoolExecutor(max_workers=workers) as executor:
                        line_buffer: list[str] = []
                        futures = []
                        for line in input_file:
                            source_lines += 1
                            bytes_read += len(line.encode(encoding, errors="ignore"))
                            line_buffer.append(line)
                            if len(line_buffer) >= 500:
                                chunk = "\n".join(line_buffer)
                                futures.append(executor.submit(self._count_text_chunk, chunk))
                                line_buffer = []
                        if line_buffer:
                            chunk = "\n".join(line_buffer)
                            futures.append(executor.submit(self._count_text_chunk, chunk))
                        completed = 0
                        for future in futures:
                            try:
                                chunk_counts, chunk_total = future.result()
                                counts.update(chunk_counts)
                                total_tokens += chunk_total
                                completed += 1
                            except EmptyInputError:
                                continue
                        logger.info(
                            "parallel_streaming_done",
                            extra={
                                "payload": {
                                    "batches": len(futures),
                                    "completed": completed,
                                    "total_tokens": total_tokens,
                                    "source_lines": source_lines,
                                },
                            },
                        )
        except OSError as error:
            raise InputReadError(str(path), str(error)) from error

        if not counts:
            raise EmptyInputError("پس از نرمال‌سازی، توکن معتبری برای تحلیل پیدا نشد.")

        return self._result_from_counts(
            counts,
            total_tokens=total_tokens,
            source_lines=source_lines,
            bytes_read=bytes_read,
        )

    def analyze_file_streaming(self, path: Path) -> AnalysisResult:
        last_error: UnicodeError | None = None
        for encoding in self._candidate_encodings(path):
            try:
                return self._count_file_streaming_with_encoding(path, encoding)
            except UnicodeError as error:
                logger.warning(
                    "encoding_fallback",
                    extra={
                        "payload": {
                            "input_path": str(path),
                            "failed_encoding": encoding,
                            "error": str(error),
                        },
                    },
                )
                last_error = error
                continue
        if last_error is not None:
            raise InputReadError(str(path), str(last_error)) from last_error
        raise InputReadError(str(path), "هیچ encoding قابل استفاده‌ای پیدا نشد.")

    def export(self, result: AnalysisResult) -> None:
        export_result(
            result,
            self.config.output_path,
            self.config.output_format,
            self.config.include_header,
        )

    def analyze_safe(self, text: str) -> OperationResult:
        try:
            result = self.analyze(text, source_lines=len(text.splitlines()))
            return OperationResult(True, 0, "پردازش موفقیت‌آمیز بود.", result)
        except AnalyzerError as error:
            return OperationResult(False, error.code.value, str(error))
        except Exception as error:
            return OperationResult(
                False,
                ErrorCode.UNEXPECTED_ERROR.value,
                f"خطای پیش‌بینی‌نشده: {error}",
            )

    def process_text(self, text: str) -> OperationResult:
        result = self.analyze_safe(text)
        if not result.success or result.data is None:
            return result
        try:
            self.export(result.data)
            return result
        except AnalyzerError as error:
            return OperationResult(False, error.code.value, str(error))
        except Exception as error:
            return OperationResult(
                False,
                ErrorCode.UNEXPECTED_ERROR.value,
                f"خطای پیش‌بینی‌نشده: {error}",
            )

    def process_file(self, input_path: str) -> OperationResult:
        try:
            result = self.analyze_file(input_path)
            self.export(result)
            return OperationResult(True, 0, "پردازش موفقیت‌آمیز بود.", result)
        except AnalyzerError as error:
            return OperationResult(False, error.code.value, str(error))
        except Exception as error:
            return OperationResult(
                False,
                ErrorCode.UNEXPECTED_ERROR.value,
                f"خطای پیش‌بینی‌نشده: {error}",
            )
