import argparse
from dataclasses import fields
import logging
import sys
from typing import Any

import os

from .analyzer import BilingualTextAnalyzer
from .api import serve
from .batch import process_batch, summarize_batch
from .config import AnalyzerConfig, load_config
from .diff import diff_results
from .encoding import detect_encoding
from .errors import AnalyzerError
from .logging_utils import configure_logging, set_correlation_id, timed
from .progress import ProgressBar
from .watcher import watch_directory
from .web import search_duckduckgo, fetch_page


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="تحلیل‌گر صنعتی متن دوزبانه فارسی/انگلیسی",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="مسیر فایل ورودی؛ در نبود آن stdin خوانده می‌شود",
    )
    parser.add_argument("-c", "--config", help="مسیر فایل تنظیمات JSON")
    parser.add_argument("-o", "--output", help="مسیر فایل خروجی")
    parser.add_argument("--format", choices=["tsv", "csv", "json"], help="فرمت خروجی")
    parser.add_argument(
        "--include-header",
        action="store_true",
        help="افزودن header به CSV/TSV",
    )
    parser.add_argument("--min-token-len", type=int, help="حداقل طول توکن")
    parser.add_argument("--min-freq", type=int, help="حداقل تعداد تکرار توکن")
    parser.add_argument("--top-n", type=int, help="نگهداری فقط N توکن پرتکرار")
    parser.add_argument("--stopwords", help="مسیر فایل stopword سفارشی")
    parser.add_argument("--encoding", help="encoding فایل ورودی")
    parser.add_argument(
        "--fallback-encoding",
        action="append",
        dest="fallback_encodings",
        help="encoding جایگزین در صورت شکست خواندن ورودی؛ قابل تکرار",
    )
    parser.add_argument("--batch", action="store_true", help="پردازش همه فایل‌های یک پوشه")
    parser.add_argument(
        "--batch-workers",
        type=int,
        help="تعداد worker برای پردازش هم‌زمان در batch",
    )
    parser.add_argument("--max-input-bytes", type=int, help="حداکثر حجم هر فایل ورودی")
    parser.add_argument("--batch-error-log", help="مسیر ثبت خطاهای batch در قالب JSON Lines")
    parser.add_argument(
        "--batch-log-successes",
        action="store_true",
        help="ثبت لاگ جداگانه برای فایل‌های موفق batch",
    )
    parser.add_argument(
        "--enable-persian-stemming",
        action="store_true",
        help="فعال‌سازی ریشه‌یابی سبک و اختیاری برای پسوندهای رایج فارسی",
    )
    parser.add_argument(
        "--enable-hazm-lemmatization",
        action="store_true",
        help="فعال‌سازی ریشه‌یابی با Hazm (نیاز به نصب hazm)",
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="فعال‌سازی پردازش موازی درون‌فایلی برای افزایش سرعت",
    )
    parser.add_argument(
        "--parallel-workers",
        type=int,
        default=None,
        help="تعداد worker برای پردازش موازی درون‌فایلی (پیش‌فرض: تعداد CPU)",
    )
    parser.add_argument(
        "--domain",
        choices=["technology", "medical", "legal", "scientific"],
        help="دامنه تخصصی برای بارگذاری stopwordهای مرتبط",
    )
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="فعال‌سازی OCR برای فایل‌های تصویری و PDF",
    )
    parser.add_argument(
        "--ocr-engine",
        choices=["auto", "tesseract", "easyocr"],
        default=None,
        help="موتور OCR (پیش‌فرض: auto - تشخیص خودکار)",
    )
    parser.add_argument(
        "--ocr-language",
        default=None,
        help="زبان‌های OCR (پیش‌فرض: fas+eng)",
    )
    parser.add_argument(
        "--ocr-dpi",
        type=int,
        default=None,
        help="DPI برای رندر تصاویر در OCR (پیش‌فرض: ۳۰۰)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    parser.add_argument("--json-logs", action="store_true", help="ثبت لاگ‌ها در قالب JSON")
    parser.add_argument("--no-stream", action="store_true", help="خواندن کامل فایل در حافظه")
    parser.add_argument("--no-cache", action="store_true", help="غیرفعال‌سازی کش")
    parser.add_argument("--cache-clear", action="store_true", help="پاک کردن کش قبل از پردازش")
    parser.add_argument("--cache-max", type=int, default=None, help="حداکثر تعداد مدخل‌های کش")
    parser.add_argument("--serve", action="store_true", help="اجرای REST API")
    parser.add_argument("--api-host", default="127.0.0.1", help="هاست API (پیش‌فرض: 127.0.0.1)")
    parser.add_argument("--api-port", type=int, default=8899, help="پورت API (پیش‌فرض: 8899)")
    parser.add_argument("--no-progress", action="store_true", help="غیرفعال‌سازی progress bar")
    parser.add_argument("--watch", action="store_true", help="نظارت بر پوشه و پردازش خودکار")
    parser.add_argument("--watch-poll", type=float, default=5.0, help="فاصله بررسی پوشه (ثانیه)")
    parser.add_argument("--search", help="جستجوی عبارت در وب و تحلیل نتایج")
    parser.add_argument("--search-max", type=int, default=5, help="تعداد نتایج جستجو")
    parser.add_argument("--search-fetch", action="store_true", help="دریافت و تحلیل متن صفحات جستجو")
    parser.add_argument("--diff", nargs=2, metavar=("FILE_A", "FILE_B"), help="مقایسه دو فایل تحلیل‌شده")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level, args.json_logs)
    corr_id = set_correlation_id()
    logger = logging.getLogger("ai_text_analyzer.cli")

    logger.info(
        "cli_start",
        extra={
            "payload": {
                "correlation_id": corr_id,
                "input": args.input,
                "batch": args.batch,
                "json_logs": args.json_logs,
            },
        },
    )

    try:
        config = _build_config(args)
        analyzer = BilingualTextAnalyzer(config)
    except AnalyzerError as error:
        logger.error(
            "processing_failed",
            extra={"payload": {"code": error.code.value, "error": str(error)}},
        )
        return error.code.value

    if args.cache_clear and analyzer.cache is not None:
        removed = analyzer.cache.clear()
        logger.info(
            "cache_cleared",
            extra={"payload": {"removed_entries": removed}},
        )

    if args.serve:
        logger.info("api_starting", extra={"payload": {"host": args.api_host, "port": args.api_port}})
        try:
            serve(config, host=args.api_host, port=args.api_port)
        except KeyboardInterrupt:
            pass
        return 0

    if args.batch:
        if not args.input:
            parser.error("--batch به مسیر پوشه ورودی نیاز دارد.")
        try:
            batch_result = process_batch(args.input, config.output_path, config)
        except AnalyzerError as error:
            logger.error(
                "batch_failed",
                extra={"payload": {"code": error.code.value, "error": str(error)}},
            )
            return error.code.value
        else:
            summary = {
                **summarize_batch(batch_result),
                "code": 0 if batch_result.failure_count == 0 else 1,
                "output_path": config.output_path,
                "output_format": config.output_format,
            }
            logger.info("batch_completed", extra={"payload": summary})
            return 0 if batch_result.failure_count == 0 else 1

    if args.watch:
        watch_dir = args.input or "."
        out_dir = config.output_path
        logger.info("watch_mode", extra={"payload": {"input_dir": watch_dir, "poll": args.watch_poll}})
        watch_directory(watch_dir, config, poll_interval=args.watch_poll, output_dir=out_dir)
        return 0

    if args.search:
        query = args.search
        logger.info("web_search", extra={"payload": {"query": query, "max_results": args.search_max}})
        try:
            results = search_duckduckgo(query, max_results=args.search_max)
        except AnalyzerError as e:
            logger.error("web_search_failed", extra={"payload": {"error": str(e)}})
            return e.code.value

        if not results:
            logger.warning("web_search_no_results")
            return 0

        combined_text = f"جستجو: {query}\n\n"
        for i, r in enumerate(results, 1):
            combined_text += f"{i}. {r.get('title', '')}\n{r.get('snippet', '')}\n\n"
            if args.search_fetch and r.get("url"):
                try:
                    page_text = fetch_page(r["url"])
                    combined_text += f"[متن کامل: {r['url']}]\n{page_text[:2000]}\n\n"
                except AnalyzerError:
                    pass

        result = analyzer.process_text(combined_text)
        if not result.success:
            logger.error("processing_failed", extra={"payload": {"code": result.code, "error": result.message}})
            return result.code

        _log_success(result.data, config)
        return 0

    if args.diff:
        file_a, file_b = args.diff
        logger.info("diff_start", extra={"payload": {"file_a": file_a, "file_b": file_b}})
        try:
            result_a = analyzer.analyze_file(file_a)
            result_b = analyzer.analyze_file(file_b)
        except AnalyzerError as e:
            logger.error("diff_failed", extra={"payload": {"error": str(e)}})
            return e.code.value

        diff = diff_results(result_a, result_b)
        import json
        print(json.dumps(diff, ensure_ascii=False, indent=2))
        return 0

    if args.input and os.path.isdir(args.input):
        input_dir = args.input
        files = sorted(
            os.path.join(input_dir, f) for f in os.listdir(input_dir)
            if os.path.isfile(os.path.join(input_dir, f))
        )
        if not files:
            logger.warning("no_files_in_directory")
            return 0
        pb = ProgressBar(total=len(files), desc="Processing", enabled=config.progress_enabled)
        last_result = None
        for file_path in files:
            result = analyzer.process_file(file_path)
            pb.update()
            if result.data:
                last_result = result.data
        pb.finish()
        if last_result:
            _log_success(last_result, config)
        return 0

    if args.input:
        result = analyzer.process_file(args.input)
    else:
        result = analyzer.process_text(sys.stdin.read())

    if not result.success:
        logger.error(
            "processing_failed",
            extra={"payload": {"code": result.code, "error": result.message}},
        )
        return result.code

    _log_success(result.data, config)
    return result.code


def _log_success(data, config) -> None:
    logger = logging.getLogger("ai_text_analyzer.cli")
    summary = {
        "code": 0,
        "output_path": config.output_path,
        "output_format": config.output_format,
        "total_tokens": data.total_tokens,
        "total_unique_tokens": data.total_unique_tokens,
        "source_lines": data.source_lines,
        "bytes_read": data.bytes_read,
    }
    logger.info("processing_succeeded", extra={"payload": summary})


def _build_config(args: argparse.Namespace) -> AnalyzerConfig:
    config = load_config(args.config) if args.config else AnalyzerConfig()
    overrides: dict[str, Any] = {
        "output_path": args.output,
        "output_format": args.format,
        "include_header": True if args.include_header else None,
        "min_token_len": args.min_token_len,
        "min_freq": args.min_freq,
        "top_n": args.top_n,
        "stopwords_path": args.stopwords,
        "encoding": args.encoding,
        "fallback_encodings": (
            tuple(args.fallback_encodings)
            if args.fallback_encodings is not None
            else None
        ),
        "stream_files": False if args.no_stream else None,
        "max_input_bytes": args.max_input_bytes,
        "batch_error_log_path": args.batch_error_log,
        "batch_workers": args.batch_workers,
        "enable_persian_stemming": True if args.enable_persian_stemming else None,
        "enable_hazm_lemmatization": True if args.enable_hazm_lemmatization else None,
        "domain": args.domain,
        "parallel_workers": (
            args.parallel_workers if args.parallel_workers is not None
            else (os.cpu_count() or 4) if args.parallel
            else None
        ),
        "batch_log_successes": True if args.batch_log_successes else None,
        "ocr_enabled": True if args.ocr else None,
        "ocr_engine": args.ocr_engine,
        "ocr_language": args.ocr_language,
        "ocr_dpi": args.ocr_dpi,
        "cache_enabled": False if args.no_cache else None,
        "cache_max_entries": args.cache_max,
        "api_enabled": True if args.serve else None,
        "api_host": args.api_host,
        "api_port": args.api_port,
        "progress_enabled": False if args.no_progress else True if not args.no_progress else None,
        "watch_enabled": True if args.watch else None,
        "watch_poll_interval": args.watch_poll,
    }
    values: dict[str, Any] = {
        field.name: getattr(config, field.name)
        for field in fields(AnalyzerConfig)
    }
    values.update(
        {
            key: value
            for key, value in overrides.items()
            if value is not None
        },
    )
    merged_config = AnalyzerConfig(**values)
    merged_config.validate()
    return merged_config


if __name__ == "__main__":
    sys.exit(main())
