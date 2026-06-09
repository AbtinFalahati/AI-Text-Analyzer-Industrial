# یادداشت‌های تحویل – تحلیل‌گر متن صنعتی
# Delivery Notes – AI Text Analyzer Industrial

---

## Development Environment / محیط توسعه
- IDE: Visual Studio Code
- Language: Python 3.10+
- Package layout: `src/` based Python package
- Test runner: `unittest`

---

## AI Assistance / همکاری هوش مصنوعی
- The project was developed and refactored with AI assistance plus human review.
- "توسعه پروژه به‌صورت AI-assisted انجام شده و در مراحل مختلف از ترکیبی از مدل‌های هوش مصنوعی برای تحلیل، refactor، تست‌نویسی و مستندسازی استفاده شده است."

---

## Git / Versioning
- Current package version: `0.9.0`
- Stable main branch: `main`

---

## Phase Status / وضعیت فازها

| Phase | Title | Status |
|---|---|---|
| ۱ | Base Industrialization | ✅ Complete |
| ۲ | Data Readiness | ✅ Complete |
| ۳ | Deployment Readiness | ✅ Complete |
| ۴ | Operational Hardening | ✅ Complete |
| ۵ | Persian NLP + OCR | ✅ Complete |
| ۶ | API & Cache | ✅ Complete |
| ۷ | UX (Progress, Encoding, Watch) | ✅ Complete |
| ۸ | Web Search & Diff | ✅ Complete |

---

## Test Statistics / آمار تست
- Total tests: **180**
- Test files: 18
- Pass rate: 100%
- All stdlib, no external dependencies

---

## Key New Modules / ماژول‌های جدید (Phases 6-8)
- `api.py` — REST API via `http.server` (zero dependencies)
- `cache.py` — SQLite cache with LRU eviction
- `progress.py` — ProgressBar with ETA/rate
- `encoding.py` — Auto-detect encoding (BOM + heuristic)
- `watcher.py` — Directory watch mode via polling
- `web.py` — DuckDuckGo search (no API key)
- `diff.py` — Result comparison between two files

---

## Installation on Ubuntu / نصب در اوبونتو
```bash
git clone <repo-url>
cd ai-text-analyzer
pip install -e .

# با پشتیبانی OCR
sudo apt install tesseract-ocr tesseract-ocr-fas
pip install -e ".[ocr]"

# با پشتیبانی Hazm
pip install -e ".[hazm]"

# برای توسعه
pip install -e ".[dev]"
```

---

## CLI Usage Examples
```bash
# Basic
ai-text-analyzer input.txt --output result.json --format json

# REST API
ai-text-analyzer --serve --api-port 8899

# Watch mode
ai-text-analyzer input_dir --watch --watch-poll 5.0

# Web search
ai-text-analyzer --search "پایتخت ایران" --search-max 5

# Result diff
ai-text-analyzer --diff file_a.txt file_b.txt

# With all features
ai-text-analyzer input.txt --parallel --enable-persian-stemming \
  --domain technology --output out.json
```
