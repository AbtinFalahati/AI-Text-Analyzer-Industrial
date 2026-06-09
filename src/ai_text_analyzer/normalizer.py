import re


class PersianEnglishNormalizer:
    def __init__(self) -> None:
        self._digit_map = str.maketrans(
            "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
            "01234567890123456789",
        )
        self._replacements = {
            "ي": "ی",
            "ى": "ی",
            "ك": "ک",
            "ة": "ه",
            "أ": "ا",
            "إ": "ا",
            "آ": "ا",
            "ؤ": "و",
            "ئ": "ی",
        }

    def normalize(self, text: str) -> str:
        normalized = text.lower()
        for source, target in self._replacements.items():
            normalized = normalized.replace(source, target)

        normalized = normalized.translate(self._digit_map)
        normalized = re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED]", "", normalized)
        normalized = re.sub(r"\u0640", "", normalized)
        normalized = re.sub(r"[\u200f\u2060\ufeff]", " ", normalized)
        normalized = re.sub(r"\u200c", "", normalized)
        normalized = re.sub(
            r"[-–—/:;,.!؟،()\[\]{}\"'`~@#$%^&*+=|<>\\]+",
            " ",
            normalized,
        )
        return re.sub(r"\s+", " ", normalized).strip()
