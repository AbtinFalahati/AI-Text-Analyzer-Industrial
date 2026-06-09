from pathlib import Path

from .normalizer import PersianEnglishNormalizer
from .tokenizer import RegexTokenizer


_BUILTIN_STOPWORDS_DIR = Path(__file__).resolve().parent.parent.parent / "stopwords"


DEFAULT_STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "this", "that", "it",
    "و", "در", "به", "از", "که", "این", "آن", "را", "با", "برای",
    "است", "شد", "می", "یک", "های", "ها",
}


VALID_DOMAINS = frozenset({"technology", "medical", "legal", "scientific"})


class StopwordProvider:
    def __init__(
        self,
        normalizer: PersianEnglishNormalizer,
        tokenizer: RegexTokenizer,
    ) -> None:
        self._normalizer = normalizer
        self._tokenizer = tokenizer

    def load(self, path: str | None = None, domain: str | None = None) -> set[str]:
        words = set(DEFAULT_STOPWORDS)
        try:
            words.update(self._read_stopwords(str(_BUILTIN_STOPWORDS_DIR / "fa.txt")))
            words.update(self._read_stopwords(str(_BUILTIN_STOPWORDS_DIR / "en.txt")))
        except OSError:
            pass
        if domain:
            domain_path = _BUILTIN_STOPWORDS_DIR / "domains" / f"{domain}.txt"
            try:
                words.update(self._read_stopwords(str(domain_path)))
            except OSError:
                pass
        if path:
            words.update(self._read_stopwords(path))
        return self._normalize_words(words)

    def _read_stopwords(self, path: str) -> set[str]:
        stopwords_path = Path(path)
        lines = stopwords_path.read_text(encoding="utf-8").splitlines()
        return {
            line.strip()
            for line in lines
            if line.strip() and not line.strip().startswith("#")
        }

    def _normalize_words(self, words: set[str]) -> set[str]:
        normalized_words: set[str] = set()
        for word in words:
            normalized_words.update(
                self._tokenizer.tokenize(self._normalizer.normalize(word))
            )
        return normalized_words
