import csv
import json
from pathlib import Path

from .errors import ExportError, InvalidOutputFormatError
from .models import AnalysisResult


def export_result(
    result: AnalysisResult,
    output_path: str,
    output_format: str,
    include_header: bool = False,
) -> None:
    try:
        if output_format == "tsv":
            _write_delimited(result, output_path, "\t", include_header)
        elif output_format == "csv":
            _write_delimited(result, output_path, ",", include_header)
        elif output_format == "json":
            _write_json(result, output_path)
        else:
            raise InvalidOutputFormatError(output_format)
    except OSError as error:
        raise ExportError(f"خطا در نوشتن فایل خروجی: {error}") from error


def _write_delimited(
    result: AnalysisResult,
    output_path: str,
    delimiter: str,
    include_header: bool,
) -> None:
    with Path(output_path).open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file, delimiter=delimiter)
        if include_header:
            writer.writerow(["token", "count"])
        writer.writerows(result.tokens)


def _write_json(result: AnalysisResult, output_path: str) -> None:
    payload = {
        "summary": {
            "total_tokens": result.total_tokens,
            "total_unique_tokens": result.total_unique_tokens,
            "source_lines": result.source_lines,
            "bytes_read": result.bytes_read,
        },
        "tokens": [
            {"token": token, "count": count}
            for token, count in result.tokens
        ],
    }
    Path(output_path).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
