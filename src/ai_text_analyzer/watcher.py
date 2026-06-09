import logging
import time
from pathlib import Path

from .analyzer import BilingualTextAnalyzer
from .config import AnalyzerConfig
from .errors import AnalyzerError

logger = logging.getLogger("ai_text_analyzer.watcher")


def watch_directory(
    input_dir: str,
    config: AnalyzerConfig,
    poll_interval: float = 5.0,
    output_dir: str | None = None,
) -> None:
    in_path = Path(input_dir)
    if not in_path.exists():
        in_path.mkdir(parents=True, exist_ok=True)

    out_path = Path(output_dir) if output_dir else None
    seen: dict[str, float] = {}

    logger.info(
        "watch_start",
        extra={
            "payload": {
                "input_dir": str(in_path),
                "output_dir": str(out_path) if out_path else str(Path(config.output_path).parent),
                "poll_interval": poll_interval,
            },
        },
    )

    while True:
        try:
            _poll(in_path, out_path, config, seen)
        except KeyboardInterrupt:
            logger.info("watch_stopped")
            break
        except Exception as e:
            logger.error("watch_error", extra={"payload": {"error": str(e)}})

        time.sleep(poll_interval)


def _poll(
    in_path: Path,
    out_path: Path | None,
    config: AnalyzerConfig,
    seen: dict[str, float],
) -> None:
    for file_path in sorted(in_path.iterdir()):
        if not file_path.is_file():
            continue
        mtime = file_path.stat().st_mtime
        prev_mtime = seen.get(str(file_path), 0)
        if mtime <= prev_mtime:
            continue

        seen[str(file_path)] = mtime
        logger.info(
            "watch_new_file",
            extra={"payload": {"file": str(file_path)}},
        )

        item_config = config
        if out_path:
            item_config = config.__class__(
                **{
                    f.name: getattr(config, f.name)
                    for f in __import__("dataclasses").fields(AnalyzerConfig)
                    if f.name != "output_path"
                },
                output_path=str(out_path / file_path.name),
            )

        try:
            analyzer = BilingualTextAnalyzer(item_config)
            result = analyzer.process_file(str(file_path))
            if result.success:
                logger.info(
                    "watch_processed",
                    extra={
                        "payload": {
                            "file": str(file_path),
                            "tokens": result.data.total_tokens if result.data else 0,
                        },
                    },
                )
            else:
                logger.error(
                    "watch_failed",
                    extra={
                        "payload": {
                            "file": str(file_path),
                            "error": result.message,
                        },
                    },
                )
        except AnalyzerError as e:
            logger.error(
                "watch_error",
                extra={
                    "payload": {
                        "file": str(file_path),
                        "error": str(e),
                    },
                },
            )
