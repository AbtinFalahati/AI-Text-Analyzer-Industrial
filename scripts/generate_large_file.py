import argparse
import random
import string
from pathlib import Path


PERSIAN_WORDS = [
    "سلام", "دنیا", "پروژه", "هوش", "مصنوعی", "تحلیل", "متن", "صنعتی",
    "کتاب", "دانشگاه", "علوم", "رایانه", "پردازش", "زبان", "طبیعی",
    "داده", "کاوی", "یادگیری", "عمیق", "شبکه", "عصبی", "الگوریتم",
    "برنامه", "نویسی", "پایتون", "مدل", "آموزش", "دقت", "کارایی",
    "بینایی", "رایانه", "سیستم", "عامل", "هوشمند", "پایگاه", "داده",
]

ENGLISH_WORDS = [
    "hello", "world", "project", "artificial", "intelligence", "analysis",
    "text", "industrial", "book", "university", "science", "computer",
    "processing", "language", "natural", "data", "mining", "deep",
    "learning", "neural", "network", "algorithm", "python", "model",
    "training", "accuracy", "performance", "vision", "system", "agent",
    "smart", "database", "efficient", "robust", "scalable",
]

STOPWORDS = {
    "و", "در", "به", "از", "که", "این", "آن", "را", "با", "برای",
    "است", "شد", "می", "یک", "های", "ها",
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for",
    "is", "are", "was", "were", "be", "this", "that", "it",
}


def generate_line(use_persian: bool, words_per_line: int) -> str:
    word_pool = PERSIAN_WORDS if use_persian else ENGLISH_WORDS
    selected = random.choices(word_pool, k=words_per_line)
    return " ".join(selected)


def generate_mixed_line(words_per_line: int) -> str:
    fa_count = random.randint(1, max(1, words_per_line // 2))
    en_count = words_per_line - fa_count
    fa_words = random.choices(PERSIAN_WORDS, k=fa_count)
    en_words = random.choices(ENGLISH_WORDS, k=en_count)
    combined = fa_words + en_words
    random.shuffle(combined)
    return " ".join(combined)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate large test file for stress testing")
    parser.add_argument("output", help="Path to output file")
    parser.add_argument("--size-mb", type=float, default=100, help="Target file size in MB")
    parser.add_argument("--type", choices=["persian", "english", "mixed"], default="mixed")
    parser.add_argument("--words-per-line", type=int, default=50)
    args = parser.parse_args()

    target_bytes = int(args.size_mb * 1024 * 1024)
    output_path = Path(args.output)

    line_count = 0
    with output_path.open("w", encoding="utf-8") as f:
        while f.tell() < target_bytes:
            if args.type == "persian":
                line = generate_line(True, args.words_per_line)
            elif args.type == "english":
                line = generate_line(False, args.words_per_line)
            else:
                line = generate_mixed_line(args.words_per_line)
            f.write(line + "\n")
            line_count += 1

            if line_count % 100000 == 0:
                written = f.tell()
                print(f"  Written {written / 1024 / 1024:.1f} MB / {args.size_mb} MB ({line_count} lines)")

    actual_mb = output_path.stat().st_size / 1024 / 1024
    print(f"Done: {output_path}")
    print(f"  Size: {actual_mb:.2f} MB")
    print(f"  Lines: {line_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
