from enum import Enum


class ErrorCode(Enum):
    EMPTY_INPUT = 10
    INVALID_CONFIG = 20
    EXPORT_FAILED = 30
    INPUT_FILE_NOT_FOUND = 40
    INPUT_READ_FAILED = 41
    INPUT_TOO_LARGE = 42
    INVALID_OUTPUT_FORMAT = 50
    CONFIG_READ_FAILED = 60
    OCR_FAILED = 70
    WEB_SEARCH_FAILED = 80
    UNEXPECTED_ERROR = 99


class AnalyzerError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        super().__init__(message)


class EmptyInputError(AnalyzerError):
    def __init__(self, message: str = "ورودی متنی خالی است.") -> None:
        super().__init__(ErrorCode.EMPTY_INPUT, message)


class InvalidConfigError(AnalyzerError):
    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.INVALID_CONFIG, message)


class ExportError(AnalyzerError):
    def __init__(self, message: str = "خطا در نوشتن فایل خروجی.") -> None:
        super().__init__(ErrorCode.EXPORT_FAILED, message)


class InputFileNotFoundError(AnalyzerError):
    def __init__(self, path: str) -> None:
        super().__init__(
            ErrorCode.INPUT_FILE_NOT_FOUND,
            f"فایل ورودی پیدا نشد: {path}",
        )


class InputReadError(AnalyzerError):
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(
            ErrorCode.INPUT_READ_FAILED,
            f"خطا در خواندن فایل ورودی '{path}': {reason}",
        )


class InputTooLargeError(AnalyzerError):
    def __init__(self, path: str, size: int, limit: int) -> None:
        super().__init__(
            ErrorCode.INPUT_TOO_LARGE,
            f"حجم فایل ورودی '{path}' برابر {size} بایت است و از حد {limit} بیشتر است.",
        )


class InvalidOutputFormatError(AnalyzerError):
    def __init__(self, output_format: str) -> None:
        super().__init__(
            ErrorCode.INVALID_OUTPUT_FORMAT,
            f"فرمت خروجی پشتیبانی نمی‌شود: {output_format}",
        )


class ConfigReadError(AnalyzerError):
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(
            ErrorCode.CONFIG_READ_FAILED,
            f"خطا در خواندن فایل تنظیمات '{path}': {reason}",
        )
