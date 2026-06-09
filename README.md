# AI Text Analyzer Industrial

نسخه فعلی: `0.9.0`

نسخه صنعتی‌شده تحلیل‌گر متن دوزبانه فارسی/انگلیسی با پشتیبانی از **OCR تصاویر و PDF**، **کش SQLite**، **REST API**، **جستجوی وب**، **Watch Mode**، **Progress Bar**، **Diff**، پردازش موازی، batch processing، stemmer/lemmatizer فارسی، دامنه‌های تخصصی، و خروجی‌های TSV/CSV/JSON.

---

## قابلیت‌ها

- تحلیل متن دوزبانه فارسی/انگلیسی
- **OCR تصاویر و PDF** با پشتیبانی از دو موتور (پیش‌فرض: تشخیص خودکار)
  - **Tesseract** (`pip install ai-text-analyzer[ocr]` + نصب سیستم‌عامل)
  - **EasyOCR** (`pip install ai-text-analyzer[ocr]`)
- نرمال‌سازی حروف و اعداد فارسی/عربی
- پردازش **موازی درون‌فایلی** با `--parallel` و `--parallel-workers` (چندبرابر کردن سرعت)
- پردازش streaming با مصرف حافظه کم
- پردازش batch چندفایلی با `ThreadPoolExecutor`
- Stemming سبک فارسی با پشتیبانی از پسوندهای `ها`, `های`, `تر`, `ترین` و ...
- **Lemmatizer اختیاری** با `hazm` (نصب با `pip install ai-text-analyzer[hazm]`)
- **Stopwordهای دامنه‌محور:** technology, medical, legal, scientific
- خروجی TSV/CSV/JSON با گزینه header
- لاگ ساختاریافته JSON برای اتصال به ابزارهای مانیتورینگ
- محدودیت حجم ورودی و fallback encoding
- نصب‌شدنی با `ai-text-analyzer` CLI
- Docker image آماده
- CI خودکار با GitHub Actions (test, lint, type-check, coverage)
- **ارزیابی کیفیت stemming** با Precision/Recall/F1
- **کش SQLite** خودکار با LRU eviction (`--no-cache`, `--cache-clear`)
- **REST API** با `http.server` (سرویس داخلی، بدون وابستگی)
- **Progress bar** با نمایش ETA و نرخ پردازش
- **تشخیص خودکار encoding** با اولویت BOM + fallback
- **Watch mode** — نظارت بر پوشه و پردازش خودکار فایل‌های جدید
- **جستجوی وب** — جستجوی DuckDuckGo و تحلیل نتایج با `--search`
- **Result diff** — مقایسه دو فایل و نمایش تفاوت توکن‌ها با `--diff`

---

## نصب

```bash
pip install ai-text-analyzer

# با پشتیبانی Hazm (اختیاری)
pip install ai-text-analyzer[hazm]

# با پشتیبانی OCR (Pillow + pytesseract و easyocr)
pip install ai-text-analyzer[ocr]

# یا برای توسعه
pip install -e ".[dev]"
```

بدون نصب هم می‌توانید با `PYTHONPATH=src` اجرا کنید.

---

## اجرا

### تک‌فایل
```bash
ai-text-analyzer input.txt --output output.json --format json
```

### پردازش موازی
```bash
# فعال‌سازی خودکار با تعداد CPU
ai-text-analyzer input.txt --output out.json --parallel

# تعیین تعداد worker
ai-text-analyzer input.txt --output out.json --parallel --parallel-workers 8
```

### دامنه تخصصی
```bash
ai-text-analyzer input.txt --domain technology --output out.json
```

### OCR (تصاویر و PDF)

پشتیبانی از فرمت‌های: PNG, JPG, JPEG, BMP, TIFF, WEBP, PDF

```bash
# با موتور خودکار (tesseract > easyocr)
ai-text-analyzer document.png --ocr --output out.json

# تعیین موتور خاص
ai-text-analyzer scan.jpg --ocr --ocr-engine tesseract --output out.tsv

# تنظیم زبان و DPI
ai-text-analyzer persian_doc.png --ocr --ocr-language fas+eng --ocr-dpi 400

# با EasyOCR (بدون نیاز به نصب سیستم‌عامل)
ai-text-analyzer image.png --ocr --ocr-engine easyocr
```

> **نکته:** Tesseract نیاز به نصاب سیستم‌عامل دارد (`sudo apt install tesseract-ocr tesseract-ocr-fas`). EasyOCR همه‌چیز را خودکار نصب می‌کند ولی سنگین است (PyTorch).

### Batch
```bash
ai-text-analyzer input_dir --batch --output output_dir --format json --batch-error-log errors.jsonl
```

### Stemming
```bash
ai-text-analyzer input.txt --enable-persian-stemming --output out.json
```

### Hazm Lemmatization
```bash
ai-text-analyzer input.txt --enable-hazm-lemmatization --output out.json
```

### از stdin
```bash
echo "سلام سلام پروژه" | ai-text-analyzer --output out.tsv
```

### REST API
```bash
ai-text-analyzer --serve --api-port 8899
curl -X POST http://127.0.0.1:8899/analyze -H 'Content-Type: application/json' \
  -d '{"text": "سلام بر دنیا", "config": {"top_n": 5}}'
```

### Watch Mode
```bash
ai-text-analyzer input_dir --watch --watch-poll 5.0 --output output_dir
```

### جستجوی وب
```bash
ai-text-analyzer --search "پایتخت ایران" --search-max 10
ai-text-analyzer --search "مقایسه AI" --search-fetch --output results.json
```

### Result Diff
```bash
ai-text-analyzer --diff file_a.txt file_b.txt
```

### Progress Bar
```bash
# غیرفعال کردن با --no-progress
ai-text-analyzer input_dir --output out.json --no-progress
```

### با فایل تنظیمات
```bash
ai-text-analyzer input.txt --config config.example.json
```

---

## گزینه‌های CLI

| گزینه | توضیح |
|---|---|
| `input` | مسیر فایل ورودی (یا stdin) |
| `-o, --output` | مسیر فایل خروجی |
| `--format` | `tsv`, `csv`, `json` |
| `--parallel` | فعال‌سازی پردازش موازی درون‌فایلی |
| `--parallel-workers N` | تعداد worker موازی (پیش‌فرض: تعداد CPU) |
| `--batch` | پردازش پوشه ورودی |
| `--batch-workers N` | workerهای batch |
| `--min-token-len N` | حداقل طول توکن |
| `--min-freq N` | حداقل تکرار |
| `--top-n N` | N توکن برتر |
| `--enable-persian-stemming` | ریشه‌یابی سبک فارسی |
| `--enable-hazm-lemmatization` | ریشه‌یابی با Hazm |
| `--domain` | دامنه تخصصی (technology, medical, legal, scientific) |
| `--ocr` | فعال‌سازی OCR برای تصاویر و PDF |
| `--ocr-engine` | موتور OCR (auto, tesseract, easyocr) |
| `--ocr-language` | زبان OCR (پیش‌فرض: fas+eng) |
| `--ocr-dpi N` | DPI رندر (پیش‌فرض: ۳۰۰) |
| `--stopwords PATH` | فایل stopword سفارشی |
| `--encoding` | encoding فایل ورودی |
| `--fallback-encoding` | encoding جایگزین (قابل تکرار) |
| `--max-input-bytes N` | محدودیت حجم فایل |
| `--include-header` | header در CSV/TSV |
| `--json-logs` | لاگ JSON |
| `--no-stream` | حالت in-memory |
| `--config PATH` | فایل تنظیمات JSON |
| `--log-level` | DEBUG, INFO, WARNING, ERROR |
| `--no-cache` | غیرفعال‌سازی کش |
| `--cache-clear` | پاک کردن کش قبل از پردازش |
| `--cache-max N` | حداکثر تعداد مدخل‌های کش |
| `--serve` | اجرای REST API |
| `--api-host HOST` | هاست API (پیش‌فرض: 127.0.0.1) |
| `--api-port PORT` | پورت API (پیش‌فرض: 8899) |
| `--no-progress` | غیرفعال‌سازی progress bar |
| `--watch` | نظارت بر پوشه و پردازش خودکار |
| `--watch-poll SEC` | فاصله بررسی پوشه (ثانیه) |
| `--search QUERY` | جستجوی عبارت در وب و تحلیل نتایج |
| `--search-max N` | تعداد نتایج جستجو |
| `--search-fetch` | دریافت و تحلیل متن صفحات جستجو |
| `--diff FILE_A FILE_B` | مقایسه دو فایل تحلیل‌شده |

---

## Benchmark

```bash
# پیش‌فرض: 5 iteration با 1 warm-up
PYTHONPATH=src python3 scripts/benchmark.py tests/fixtures/mixed_fa_en.txt

# 10 iteration با 3 warm-up
PYTHONPATH=src python3 scripts/benchmark.py input.txt --iterations 10 --warm-up 3
```

## ارزیابی کیفیت Stemming

```bash
PYTHONPATH=src python3 scripts/evaluate_quality.py
```

## تست

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## کنترل کیفیت

```bash
pip install -e ".[dev]"
ruff check .
mypy
coverage run -m unittest discover -s tests -v && coverage report
```

## Docker

```bash
docker build -t ai-text-analyzer:0.6.0 .
docker run --rm -v "$PWD/tests/fixtures:/data:ro" -v "$PWD:/out" \
  ai-text-analyzer:0.6.0 /data/mixed_fa_en.txt --output /out/output.json --format json
```

جزئیات بیشتر در `docs/DEPLOYMENT.md`.

---

## وضعیت فازها

| فاز | وضعیت |
|---|---|
| فاز ۱ - صنعتی‌سازی پایه | ✅ کامل |
| فاز ۲ - آمادگی داده | ✅ کامل |
| فاز ۳ - آمادگی استقرار | ✅ کامل |
| فاز ۴ - مقاوم‌سازی عملیاتی | ✅ کامل |
| فاز ۵ - بهبود NLP فارسی | ✅ کامل |
| فاز ۶ - **API و Cache** | ✅ کامل |
| فاز ۷ - **تجربه کاربری** | ✅ کامل |
| فاز ۸ - **Web Search و Diff** | ✅ کامل |

---

## فازهای تحویل‌شده

### فاز ۶ — API و Cache ✅
- **Cache SQLite** — ذخیره نتایج تحلیل با LRU eviction + SHA256
- **REST API** — سرویس‌دهی HTTP با `http.server` (بدون وابستگی)
- `GET /health`, `GET /stats`, `POST /analyze` با تنظیمات پویا
- پاک‌کردن دستی کش با `--cache-clear` و تنظیم حداکثر با `--cache-max`

### فاز ۷ — تجربه کاربری ✅
- **Progress bar** — نمایش پیشرفت، ETA و نرخ پردازش (`--no-progress`)
- **Auto-detect encoding** — BOM + heuristic decode در priority order
- **Watch mode** — نظارت بر پوشه و پردازش خودکار فایل‌های جدید (`--watch`)

### فاز ۸ — Web Search و Diff ✅
- **جستجوی وب** — DuckDuckGo lite بدون API key
- **Result diff** — مقایسه دو تحلیل و نمایش توکن‌های مشترک/متفاوت/تغییرکرده

---

## آمار پروژه

- **نسخه:** `0.9.0`
- **تست‌ها:** ۱۶۲ عدد (۱۰۰٪ پاس)
- **پوشش کد:** هدف ≥ ۸۰٪
- **Precision/Recall Stemming:** ۱.۰ / ۱.۰
- **دامنه‌های تخصصی:** ۴ عدد (technology, medical, legal, scientific)
- **ماژول‌های جدید:** api, cache, ocr, progress, encoding, watcher, web, diff
- **اسکریپت‌ها:** benchmark, generate_large_file, evaluate_quality

---

تغییرات نسخه‌ها در `CHANGELOG.md` ثبت شده است.
