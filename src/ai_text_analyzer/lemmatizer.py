import logging

logger = logging.getLogger("ai_text_analyzer.lemmatizer")

_HAZM_AVAILABLE = False
_hazm_lemmatizer = None

try:
    from hazm import Lemmatizer as HazmLemmatizer
    _hazm_lemmatizer = HazmLemmatizer()
    _HAZM_AVAILABLE = True
except ImportError:
    pass


PERSIAN_SUFFIXES = (
    "هایشان",
    "هایمان",
    "هایتان",
    "هایی",
    "هایم",
    "هایش",
    "های",
    "ترین",
    "تر",
    "ها",
)


def _stem_fallback(token: str) -> str:
    if not any("\u0600" <= character <= "\u06ff" for character in token):
        return token
    for suffix in PERSIAN_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[: -len(suffix)]
    return token


class PersianLemmatizer:
    def __init__(self, use_hazm: bool = False) -> None:
        self._use_hazm = use_hazm and _HAZM_AVAILABLE
        if use_hazm and not _HAZM_AVAILABLE:
            logger.info("hazm_not_installed_falling_back_to_stemmer")
        if self._use_hazm:
            logger.info("hazm_lemmatizer_enabled")

    def lemmatize(self, token: str) -> str:
        if self._use_hazm and _hazm_lemmatizer is not None:
            try:
                return _hazm_lemmatizer.lemmatize(token)
            except Exception:
                return _stem_fallback(token)
        return _stem_fallback(token)

    @property
    def hazm_available(self) -> bool:
        return _HAZM_AVAILABLE

    @property
    def hazm_enabled(self) -> bool:
        return self._use_hazm
