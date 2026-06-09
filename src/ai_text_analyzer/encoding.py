import codecs
import logging
from pathlib import Path

logger = logging.getLogger("ai_text_analyzer.encoding")

_BOM_MAP: dict[bytes, str] = {
    b"\xef\xbb\xbf": "utf-8-sig",
    b"\xff\xfe": "utf-16-le",
    b"\xfe\xff": "utf-16-be",
    b"\xff\xfe\x00\x00": "utf-32-le",
    b"\x00\x00\xfe\xff": "utf-32-be",
}

_COMMON_ENCODINGS = [
    "utf-8",
    "utf-8-sig",
    "cp1256",
    "cp1252",
    "iso-8859-6",
    "iso-8859-1",
    "windows-1252",
    "windows-1256",
    "latin-1",
]


def detect_encoding(path: str | Path) -> str:
    file_path = Path(path)
    with file_path.open("rb") as f:
        raw = f.read(8192)

    for bom_bytes, encoding in _BOM_MAP.items():
        if raw.startswith(bom_bytes):
            logger.info(
                "encoding_detected_via_bom",
                extra={"payload": {"file": str(file_path), "encoding": encoding}},
            )
            return encoding

    for enc in _COMMON_ENCODINGS:
        try:
            raw.decode(enc)
            if enc in ("utf-8", "utf-8-sig"):
                try:
                    raw.decode("utf-8")
                    logger.info(
                        "encoding_detected",
                        extra={"payload": {"file": str(file_path), "encoding": enc}},
                    )
                    return enc
                except UnicodeDecodeError:
                    continue
            logger.info(
                "encoding_detected",
                extra={"payload": {"file": str(file_path), "encoding": enc}},
            )
            return enc
        except (UnicodeDecodeError, LookupError):
            continue

    fallback = "utf-8"
    logger.warning(
        "encoding_fallback_to_utf8",
        extra={"payload": {"file": str(file_path)}},
    )
    return fallback
