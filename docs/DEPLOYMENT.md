# Deployment Readiness

این سند اجرای پروژه در محیط‌های قابل تکرار را پوشش می‌دهد.

## Docker

ساخت image:

```bash
docker build -t ai-text-analyzer:0.3.0 .
```

اجرای تحلیل روی فایل محلی:

```bash
docker run --rm \
  -v "$PWD/tests/fixtures:/data:ro" \
  -v "$PWD:/out" \
  ai-text-analyzer:0.3.0 \
  /data/mixed_fa_en.txt --output /out/output.json --format json --json-logs
```

## CI

فایل `.github/workflows/ci.yml` روی push و pull request اجرا می‌شود و این کنترل‌ها را انجام می‌دهد:

- اجرای تست‌ها روی Python 3.10، 3.11 و 3.12
- lint با `ruff`
- type-check با `mypy`
- گزارش coverage با حداقل پوشش ۸۰٪

## Quality Commands

```bash
python3 -m pip install -e ".[dev]"
ruff check .
mypy
coverage run -m unittest discover -s tests -v
coverage report
```

## Operational Run

پردازش batch با ثبت خطاهای هر فایل:

```bash
ai-text-analyzer /data/input --batch --output /data/output --format json --batch-error-log /data/errors.jsonl
```

محدود کردن حجم ورودی و استفاده از fallback encoding:

```bash
ai-text-analyzer /data/input.txt --output /data/output.json --format json --max-input-bytes 104857600 --fallback-encoding cp1256
```

## Versioning

نسخه فعلی پروژه `0.3.0` است و نشان‌دهنده تکمیل فاز آماده‌سازی استقرار است.
