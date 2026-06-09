from typing import Any

from .models import AnalysisResult


def diff_results(
    result_a: AnalysisResult,
    result_b: AnalysisResult,
) -> dict[str, Any]:
    dict_a = dict(result_a.tokens)
    dict_b = dict(result_b.tokens)

    all_tokens = set(dict_a.keys()) | set(dict_b.keys())

    only_in_a: list[tuple[str, int]] = []
    only_in_b: list[tuple[str, int]] = []
    changed: list[tuple[str, int, int, int]] = []

    for token in sorted(all_tokens):
        count_a = dict_a.get(token, 0)
        count_b = dict_b.get(token, 0)

        if count_a > 0 and count_b == 0:
            only_in_a.append((token, count_a))
        elif count_b > 0 and count_a == 0:
            only_in_b.append((token, count_b))
        elif count_a != count_b:
            changed.append((token, count_a, count_b, count_b - count_a))

    return {
        "summary": {
            "total_a": result_a.total_tokens,
            "total_b": result_b.total_tokens,
            "unique_a": result_a.total_unique_tokens,
            "unique_b": result_b.total_unique_tokens,
            "shared": len(all_tokens) - len(only_in_a) - len(only_in_b),
            "only_in_a": len(only_in_a),
            "only_in_b": len(only_in_b),
            "changed": len(changed),
        },
        "only_in_first": only_in_a,
        "only_in_second": only_in_b,
        "changed": [
            {
                "token": t,
                "count_first": ca,
                "count_second": cb,
                "diff": d,
            }
            for t, ca, cb, d in changed
        ],
    }
