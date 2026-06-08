# Changelog

## 0.9.0

- Added REST API server (`api.py`) via `--serve` with `GET /health`, `GET /stats`, `POST /analyze`.
- Added progress bar (`progress.py`) via `--no-progress`.
- Added auto-detect encoding (`encoding.py`): BOM + heuristic decode with fallback.
- Added directory watch mode (`watcher.py`) via `--watch`.
- Added web search (`web.py`) via `--search` — DuckDuckGo lite, no API key needed.
- Added result diff (`diff.py`) via `--diff FILE_A FILE_B` — compare two files' token counts.
- Added `--search-max`, `--search-fetch`, `--api-host`, `--api-port`, `--watch-poll` CLI flags.
- CLI auto-detects directory input and processes all files with progress bar.
- Added 11 tests: web search parser, diff comparison, error handling.
- Updated version to 0.9.0.

## 0.8.0

- Added SQLite-backed `CacheProvider` (`cache.py`) for automatic result caching.
- Cache key = SHA256(config fingerprint + file fingerprint) — detects file/content changes.
- LRU eviction with configurable `cache_max_entries` (default: 1000).
- Added `--no-cache`, `--cache-clear`, `--cache-max` CLI flags.
- Added `cache_enabled`, `cache_max_entries`, `cache_dir` to `AnalyzerConfig`.
- Cache integrates transparently with `analyze_file()` — hit = instant result.
- Added 17 cache tests: hit/miss, invalidation, eviction, stats, CLI integration.
- Updated README with Phase 6 (API & Cache), 7 (UX), 8 (Web Search & Diff) roadmap.
- Total tests: 134 → 151.

## 0.7.0

- Added OCR support for images and PDFs via `--ocr` (`ocr.py` module).
- Dual engine support: Tesseract (via `pytesseract`) and EasyOCR with auto-detect.
- Added `--ocr-engine`, `--ocr-language`, `--ocr-dpi` CLI flags.
- Added `OCRExtractor` with graceful fallback when libraries are unavailable.
- Added `OCRError` and `ErrorCode.OCR_FAILED` (70) error code.
- Added `ocr` optional dependency group in `pyproject.toml`.
- Updated `AnalyzerConfig` with OCR fields (`ocr_enabled`, `ocr_engine`, `ocr_language`, `ocr_dpi`).
- Added 30 OCR tests covering extensions, engine detection, analyzer routing, CLI flags, and error handling.
- **Upgraded production logging:**
  - `CorrelationIdFilter` for request tracing across threads via `set_correlation_id()`
  - `timed()` context manager for structured operation timing with `elapsed_seconds`
  - `safe_payload()` for automatic redaction of passwords/secrets/keys in logs
  - Log sampling support via `set_sampling_rate(logger, rate)` for high-throughput events
  - JSON stack trace capture via standard `logging.exception()` / `exc_info=True`
  - CLI now generates a correlation ID per invocation and logs structured startup events
- **Added real stress tests:**
  - 100k-line file processing (source_lines=100000)
  - Huge single-line file stress
  - File with mostly empty lines (2000 blanks + 1 content)
  - Memory limit enforcement
  - 10k repeated same word stability
  - Unicode edge cases (null chars, emoji, surrogates)
  - 20x rapid same-file repeatability
  - BOM, CP1256, and mojibake encoding handling
  - CLI with all flags combined (parallel + stemming + domain + top-n + json-logs)
  - Batch mixed success/failure with workers=3
- Total tests: 103 → 134 (31 new)

## 0.6.0

- Added parallel intra-file processing with `--parallel` and `--parallel-workers` CLI flags.
- Lines are chunked and processed with `ThreadPoolExecutor` for parallel token counting.
- Streaming mode now uses parallel line batching when `--parallel` is enabled.
- Sequential (default) and parallel outputs are guaranteed identical.
- Added 8 parallel processing tests covering CLI, in-memory, streaming, and edge cases.

## 0.5.0

- Added `PersianLemmatizer` module with optional Hazm integration (`lemmatizer.py`).
- Added `--enable-hazm-lemmatization` CLI flag for Hazm-based lemmatization.
- Added domain-specific stopwords for technology, medical, legal, and scientific domains.
- Added `--domain` CLI flag and `AnalyzerConfig.domain` for domain-specific filtering.
- Added quality evaluation framework (`scripts/evaluate_quality.py`) with precision/recall/F1.
- Added comprehensive stemming edge case tests (24 new tests).
- Added `hazm` as optional dependency in `pyproject.toml`.
- Achieved 1.0 precision, 1.0 recall, 1.0 F1 on ground truth stemming dataset.

## 0.4.0

- Fixed JsonFormatter bug where extra payload "message" key overwrote the log message.
- Fixed ZWNJ (نیم‌فاصله) handling: now preserved for compound word tokenization.
- Added automatic loading of built-in stopword files (`stopwords/fa.txt`, `stopwords/en.txt`).
- Added `__main__.py` and `py.typed` marker for PEP 561 compliance.
- Added comprehensive batch and stress tests (summarize_batch, empty dir, stdin, encoding).
- Added `scripts/generate_large_file.py` for generating large test files.
- Improved benchmark script with warm-up iterations and statistical reporting.
- Added production logging (file open, encoding fallback detection).
- Enhanced Persian stemming with additional suffixes.
- Added Persian evaluation fixture dataset.

## 0.3.0

- Added Dockerfile and `.dockerignore` for repeatable container execution.
- Added GitHub Actions CI for tests, lint, type-check and coverage.
- Added development quality tooling configuration for `ruff`, `mypy` and `coverage`.
- Added deployment documentation in `docs/DEPLOYMENT.md`.
- Synced README and delivery notes with the completed deployment-readiness phase.

## 0.2.0

- Added streaming file analysis for lower memory usage.
- Added `--no-stream` for in-memory file processing.
- Added JSON logs with `--json-logs`.
- Added `bytes_read` to JSON summary output.
- Added a simple benchmark script.

## 0.1.0

- Converted the project to a standard `src/` based Python package.
- Added CLI entry point `ai-text-analyzer`.
- Added TSV, CSV and JSON exporters.
- Added analyzer, normalizer, tokenizer, stopword, config and error modules.
- Added unit tests for analyzer, exporter and CLI behavior.
