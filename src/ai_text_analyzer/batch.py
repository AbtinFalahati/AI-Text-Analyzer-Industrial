import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from .analyzer import BilingualTextAnalyzer
from .config import AnalyzerConfig
from .errors import EmptyInputError, InputFileNotFoundError, InputReadError
from .logging_utils import timed
from .models import AnalysisResult, BatchItemResult, BatchResult

logger = logging.getLogger("ai_text_analyzer.batch")


def process_batch(
    input_directory: str,
    output_directory: str,
    config: AnalyzerConfig,
) -> BatchResult:
    input_path = Path(input_directory)
    output_path = Path(output_directory)
    if not input_path.exists():
        raise InputFileNotFoundError(str(input_path))
    if not input_path.is_dir():
        raise InputReadError(str(input_path), "مسیر ورودی batch پوشه نیست.")

    files = sorted(path for path in input_path.iterdir() if path.is_file())
    if not files:
        raise EmptyInputError("پوشه ورودی batch فایل قابل پردازش ندارد.")

    output_path.mkdir(parents=True, exist_ok=True)

    logger.info(
        "batch_start",
        extra={
            "payload": {
                "total_files": len(files),
                "workers": config.batch_workers,
                "output_format": config.output_format,
            },
        },
    )

    with timed(logger, "batch_process", payload={
        "total_files": len(files),
        "workers": config.batch_workers,
    }):
        if config.batch_workers == 1:
            items = [
                _process_batch_item(
                    file_path,
                    output_path / f"{file_path.stem}.{config.output_format}",
                    config,
                )
                for file_path in files
            ]
        else:
            ordered_items: list[BatchItemResult | None] = [None] * len(files)
            with ThreadPoolExecutor(max_workers=config.batch_workers) as executor:
                futures = {
                    executor.submit(
                        _process_batch_item,
                        file_path,
                        output_path / f"{file_path.stem}.{config.output_format}",
                        config,
                    ): index
                    for index, file_path in enumerate(files)
                }
                for future, index in futures.items():
                    ordered_items[index] = future.result()
            items = [
                item
                for item in ordered_items
                if item is not None
            ]

        batch_result = BatchResult(items)

    logger.info(
        "batch_done",
        extra={
            "payload": {
                "total_files": batch_result.total_files,
                "success_count": batch_result.success_count,
                "failure_count": batch_result.failure_count,
            },
        },
    )

    _log_batch_items(batch_result, config.batch_log_successes)
    if config.batch_error_log_path:
        write_batch_error_log(batch_result, config.batch_error_log_path)
    return batch_result


def _process_batch_item(
    file_path: Path,
    output_path: Path,
    config: AnalyzerConfig,
) -> BatchItemResult:
    item_config = replace(config, output_path=str(output_path))
    analyzer = BilingualTextAnalyzer(item_config)
    result = analyzer.process_file(str(file_path))
    return BatchItemResult(
        input_path=str(file_path),
        output_path=str(output_path),
        success=result.success,
        code=result.code,
        message=result.message,
        data=result.data,
    )


def write_batch_error_log(result: BatchResult, output_path: str) -> None:
    failed_items = [item for item in result.items if not item.success]
    payload = [
        {
            "input_path": item.input_path,
            "output_path": item.output_path,
            "code": item.code,
            "message": item.message,
        }
        for item in failed_items
    ]
    Path(output_path).write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in payload),
        encoding="utf-8",
    )


def summarize_batch(result: BatchResult) -> dict[str, int]:
    return {
        "total_files": result.total_files,
        "success_count": result.success_count,
        "failure_count": result.failure_count,
        "total_tokens": sum(
            _token_count(item.data)
            for item in result.items
            if item.success
        ),
        "total_source_lines": sum(
            _source_lines(item.data)
            for item in result.items
            if item.success
        ),
        "total_bytes_read": sum(
            _bytes_read(item.data)
            for item in result.items
            if item.success
        ),
    }


def _token_count(result: AnalysisResult | None) -> int:
    return result.total_tokens if result else 0


def _source_lines(result: AnalysisResult | None) -> int:
    return result.source_lines if result else 0


def _bytes_read(result: AnalysisResult | None) -> int:
    return result.bytes_read if result else 0


def _log_batch_items(result: BatchResult, log_successes: bool) -> None:
    for item in result.items:
        if item.success and not log_successes:
            continue
        payload = {
            "input_path": item.input_path,
            "output_path": item.output_path,
            "code": item.code,
            "success": item.success,
            "item_message": item.message,
            "total_tokens": _token_count(item.data),
            "source_lines": _source_lines(item.data),
            "bytes_read": _bytes_read(item.data),
        }
        if item.success:
            logger.info("batch_file_processed", extra={"payload": payload})
        else:
            logger.error("batch_file_failed", extra={"payload": payload})
