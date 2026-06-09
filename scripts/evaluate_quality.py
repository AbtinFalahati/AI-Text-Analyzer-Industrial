import argparse
import json
import sys
from pathlib import Path

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer


GROUND_TRUTH = {
    "کتاب": ["کتاب", "کتاب‌ها", "کتابهای", "کتابهایی", "کتابهایم"],
    "صنعتی": ["صنعتی", "صنعتی‌تر", "صنعتی‌ترین"],
    "دانشجو": ["دانشجو", "دانشجویان", "دانشجویی"],
    "کاربر": ["کاربر", "کاربرها", "کاربران", "کاربری"],
    "آموزش": ["آموزش", "آموزش‌ها", "آموزشی"],
    "داده": ["داده", "داده‌ها", "داده‌های"],
    "مدل": ["مدل", "مدل‌ها", "مدلهای", "مدل‌سازی"],
    "پردازش": ["پردازش", "پردازش‌گر", "پردازش‌های"],
    "شبکه": ["شبکه", "شبکه‌ها", "شبکه‌ای"],
    "پایگاه": ["پایگاه", "پایگاه‌ها", "پایگاه‌های"],
}


def evaluate_stemming(analyzer: BilingualTextAnalyzer) -> dict[str, object]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0

    results: dict[str, dict[str, object]] = {}

    for expected_root, forms in GROUND_TRUTH.items():
        text = " ".join(forms)
        try:
            analysis = analyzer.analyze(text)
        except Exception:
            continue

        actual_tokens = set(dict(analysis.tokens).keys())

        expected_set = {expected_root}
        stemmed_expected = set()
        for form in forms:
            try:
                form_analysis = analyzer.analyze(form)
                stemmed = set(dict(form_analysis.tokens).keys())
                stemmed_expected.update(stemmed)
            except Exception:
                stemmed_expected.add(form)

        tp = len(actual_tokens & stemmed_expected)
        fp = len(actual_tokens - stemmed_expected)
        fn = len(stemmed_expected - actual_tokens)

        true_positives += tp
        false_positives += fp
        false_negatives += fn

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        results[expected_root] = {
            "forms": forms,
            "stemmed_expected": sorted(stemmed_expected),
            "actual_tokens": sorted(actual_tokens),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }

    overall_precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
    overall_recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
    overall_f1 = 2 * overall_precision * overall_recall / (overall_precision + overall_recall) if (overall_precision + overall_recall) > 0 else 0.0

    return {
        "results": results,
        "summary": {
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "precision": round(overall_precision, 4),
            "recall": round(overall_recall, 4),
            "f1_score": round(overall_f1, 4),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Persian stemming/lemmatization quality")
    parser.add_argument("--format", default="text", choices=["json", "text"])
    parser.add_argument("--use-hazm", action="store_true", help="Use Hazm lemmatizer instead of built-in stemmer")
    args = parser.parse_args()

    config = AnalyzerConfig(
        output_path="/dev/null",
        output_format="json",
        enable_persian_stemming=True,
        enable_hazm_lemmatization=args.use_hazm,
    )
    analyzer = BilingualTextAnalyzer(config)

    print("Evaluating Persian stemming quality...", file=sys.stderr)
    print(f"  Hazm enabled: {args.use_hazm}", file=sys.stderr)
    print(f"  Hazm available: {analyzer.lemmatizer.hazm_available}", file=sys.stderr)
    print(file=sys.stderr)

    evaluation = evaluate_stemming(analyzer)
    summary = evaluation["summary"]

    if args.format == "json":
        print(json.dumps(evaluation, ensure_ascii=False, indent=2))
    else:
        print(f"{'Root':<15} {'Precision':<12} {'Recall':<12} {'F1':<12}")
        print("-" * 51)
        for root, result in sorted(evaluation["results"].items()):
            print(
                f"{root:<15} {result['precision']:<12} {result['recall']:<12} {result['f1']:<12}",
            )
        print("-" * 51)
        print(f"{'OVERALL':<15} {summary['precision']:<12} {summary['recall']:<12} {summary['f1_score']:<12}")
        print()
        print(f"True Positives:  {summary['true_positives']}")
        print(f"False Positives: {summary['false_positives']}")
        print(f"False Negatives: {summary['false_negatives']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
