import argparse
import json
import math
import time
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer


def _stats(values: list[float]) -> dict[str, float]:
    n = len(values)
    mean = sum(values) / n
    variance = sum((v - mean) ** 2 for v in values) / n
    stddev = math.sqrt(variance)
    sorted_vals = sorted(values)
    median = sorted_vals[n // 2] if n % 2 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
    return {
        "min": round(min(values), 6),
        "max": round(max(values), 6),
        "avg": round(mean, 6),
        "median": round(median, 6),
        "stddev": round(stddev, 6),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark AI text analyzer")
    parser.add_argument("input", help="Path to input file")
    parser.add_argument("--format", default="json", choices=["json", "text"])
    parser.add_argument("--no-stream", action="store_true")
    parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Number of benchmark iterations (default: 5)",
    )
    parser.add_argument(
        "--warm-up",
        type=int,
        default=1,
        help="Warm-up iterations before measuring (default: 1)",
    )
    parser.add_argument(
        "--enable-persian-stemming",
        action="store_true",
        help="Enable light Persian stemming in benchmark",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Batch worker count for batch benchmark mode",
    )
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("--iterations must be at least 1")
    if args.warm_up < 0:
        parser.error("--warm-up must be >= 0")

    input_path = Path(args.input)
    config = AnalyzerConfig(
        output_path="/tmp/ai_text_analyzer_benchmark_output.json",
        output_format="json",
        stream_files=not args.no_stream,
        enable_persian_stemming=args.enable_persian_stemming,
    )
    analyzer = BilingualTextAnalyzer(config)

    file_size_bytes = input_path.stat().st_size
    file_size_mb = file_size_bytes / 1024 / 1024

    result = analyzer.analyze_file(str(input_path))
    baseline = {
        "bytes_read": result.bytes_read,
        "source_lines": result.source_lines,
        "total_tokens": result.total_tokens,
        "total_unique_tokens": result.total_unique_tokens,
        "file_size_mb": round(file_size_mb, 3),
    }

    warm_up = args.warm_up
    print(f"Warming up ({warm_up} iteration(s))...", file=__import__("sys").stderr)
    for _ in range(warm_up):
        analyzer.analyze_file(str(input_path))

    print(f"Benchmarking ({args.iterations} iteration(s))...", file=__import__("sys").stderr)
    elapsed_samples: list[float] = []
    for i in range(args.iterations):
        started_at = time.perf_counter()
        result = analyzer.analyze_file(str(input_path))
        elapsed = time.perf_counter() - started_at
        elapsed_samples.append(elapsed)
        print(f"  Iteration {i + 1}/{args.iterations}: {elapsed:.4f}s", file=__import__("sys").stderr)

    time_stats = _stats(elapsed_samples)
    tokens_per_second = (
        round(result.total_tokens / time_stats["avg"], 2)
        if time_stats["avg"]
        else 0
    )
    mb_per_second = (
        round((result.bytes_read / 1024 / 1024) / time_stats["avg"], 2)
        if time_stats["avg"]
        else 0
    )

    payload: dict[str, object] = {
        "input": str(input_path),
        "file_size_mb": baseline["file_size_mb"],
        "stream_files": not args.no_stream,
        "iterations": args.iterations,
        "warm_up": args.warm_up,
        "enable_persian_stemming": args.enable_persian_stemming,
        "bytes_read": result.bytes_read,
        "source_lines": result.source_lines,
        "total_tokens": result.total_tokens,
        "total_unique_tokens": result.total_unique_tokens,
        "tokens_per_second": tokens_per_second,
        "mb_per_second": mb_per_second,
        "elapsed": time_stats,
        "samples": elapsed_samples,
    }

    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Input: {payload['input']}")
        print(f"File size: {payload['file_size_mb']} MB")
        print(f"Stream: {payload['stream_files']}")
        print(f"Iterations: {payload['iterations']}")
        print(f"Bytes read: {payload['bytes_read']}")
        print(f"Source lines: {payload['source_lines']}")
        print(f"Total tokens: {payload['total_tokens']}")
        print(f"Unique tokens: {payload['total_unique_tokens']}")
        print(f"Tokens/sec: {payload['tokens_per_second']}")
        print(f"MB/sec: {payload['mb_per_second']}")
        print(f"Elapsed (avg): {time_stats['avg']}s")
        print(f"Elapsed (min): {time_stats['min']}s")
        print(f"Elapsed (max): {time_stats['max']}s")
        print(f"Elapsed (stddev): {time_stats['stddev']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
