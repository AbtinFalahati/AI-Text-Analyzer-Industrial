from .analyzer import BilingualTextAnalyzer
from .api import serve
from .cache import CacheProvider
from .config import AnalyzerConfig
from .diff import diff_results
from .encoding import detect_encoding
from .models import AnalysisResult, BatchItemResult, BatchResult, OperationResult
from .ocr import OCRError, OCRExtractor, SUPPORTED_OCR_EXTENSIONS
from .progress import ProgressBar
from .watcher import watch_directory
from .web import search_duckduckgo, fetch_page

__all__ = [
    "AnalysisResult",
    "AnalyzerConfig",
    "BilingualTextAnalyzer",
    "BatchItemResult",
    "BatchResult",
    "CacheProvider",
    "OCRError",
    "OCRExtractor",
    "OperationResult",
    "ProgressBar",
    "SUPPORTED_OCR_EXTENSIONS",
    "detect_encoding",
    "diff_results",
    "fetch_page",
    "search_duckduckgo",
    "serve",
    "watch_directory",
]
