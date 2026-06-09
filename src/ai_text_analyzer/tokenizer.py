import re


class RegexTokenizer:
    def __init__(self) -> None:
        self._token_re = re.compile(r"[A-Za-z0-9\u0600-\u06FF_]+", flags=re.UNICODE)

    def tokenize(self, text: str) -> list[str]:
        return self._token_re.findall(text)
