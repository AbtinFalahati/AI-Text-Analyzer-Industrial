import unittest

from ai_text_analyzer import AnalyzerConfig, BilingualTextAnalyzer
from ai_text_analyzer.lemmatizer import PersianLemmatizer, _stem_fallback


class StemmingEdgeCasesTest(unittest.TestCase):
    def setUp(self):
        self.analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(enable_persian_stemming=True),
        )

    def test_short_token_not_stemmed(self):
        result = self.analyzer.analyze("اب not_persian")
        tokens = dict(result.tokens)
        self.assertIn("اب", tokens)

    def test_token_shorter_than_suffix_not_stemmed(self):
        stemmed = _stem_fallback("ها")
        self.assertEqual(stemmed, "ها")

    def test_minimal_token_len_respected(self):
        stemmed = _stem_fallback("تر")
        self.assertEqual(stemmed, "تر")

    def test_non_persian_token_unchanged(self):
        stemmed = _stem_fallback("hello")
        self.assertEqual(stemmed, "hello")

    def test_mixed_persian_english_token(self):
        stemmed = _stem_fallback("helloکتابها")
        self.assertEqual(stemmed, "helloکتاب")

    def test_root_two_chars_not_stemmed(self):
        stemmed = _stem_fallback("پیها")
        self.assertEqual(stemmed, "پیها")

    def test_root_three_chars_is_stemmed(self):
        stemmed = _stem_fallback("آبیها")
        self.assertEqual(stemmed, "آبی")

    def test_persian_token_with_digits(self):
        result = self.analyzer.analyze("کتاب۱۲۳")
        tokens = dict(result.tokens)
        self.assertIn("کتاب123", tokens)

    def test_arabic_characters_normalized_then_stemmed(self):
        result = self.analyzer.analyze("كتابها")
        tokens = dict(result.tokens)
        self.assertIn("کتاب", tokens)

    def test_stem_with_zwnj_compound(self):
        result = self.analyzer.analyze("کتاب‌های")
        tokens = dict(result.tokens)
        self.assertIn("کتاب", tokens)

    def test_stem_empty_after_filtering_raises(self):
        with self.assertRaises(Exception):
            self.analyzer.analyze("های های های")

    def test_stem_merges_across_suffixes(self):
        result = dict(self.analyzer.analyze("کتاب کتابها کتابهای").tokens)
        self.assertIn("کتاب", result)
        self.assertGreaterEqual(result["کتاب"], 3)

    def test_lemmatizer_fallback_no_hazm(self):
        lemmatizer = PersianLemmatizer(use_hazm=True)
        self.assertFalse(lemmatizer.hazm_enabled)
        stemmed = lemmatizer.lemmatize("کتابها")
        self.assertEqual(stemmed, "کتاب")

    def test_multi_suffix_chain(self):
        stemmed = _stem_fallback("کتابهایشان")
        self.assertEqual(stemmed, "کتاب")

    def test_non_persian_suffix_not_stripped(self):
        stemmed = _stem_fallback("helloing")
        self.assertEqual(stemmed, "helloing")

    def test_very_long_persian_word(self):
        word = "صنعتی" + "هایشان" * 5
        stemmed = _stem_fallback(word)
        expected = "صنعتی" + "هایشان" * 4
        self.assertEqual(stemmed, expected)

    def test_stem_with_all_suffixes_from_ground_truth(self):
        forms = ["کاربر", "کاربرها", "کاربران", "کاربری"]
        result = dict(self.analyzer.analyze(" ".join(forms)).tokens)
        self.assertIn("کاربر", result)
        self.assertGreaterEqual(result["کاربر"], 2)

    def test_stem_does_not_remove_root_character(self):
        stemmed = _stem_fallback("یا")
        self.assertEqual(stemmed, "یا")


class DomainStopwordsTest(unittest.TestCase):
    def test_valid_domains_are_defined(self):
        from ai_text_analyzer.stopwords import VALID_DOMAINS
        self.assertIn("technology", VALID_DOMAINS)
        self.assertIn("medical", VALID_DOMAINS)
        self.assertIn("legal", VALID_DOMAINS)
        self.assertIn("scientific", VALID_DOMAINS)

    def test_technology_domain_stopwords_loaded(self):
        analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(domain="technology"),
        )
        self.assertIsNotNone(analyzer.stopwords)

    def test_domain_stopwords_are_filtered(self):
        analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(domain="technology"),
        )
        result = analyzer.analyze("سرور نرم‌افزار و هوش")
        tokens = dict(result.tokens)
        self.assertNotIn("سرور", tokens)
        self.assertNotIn("نرم‌افزار", tokens)
        self.assertIn("هوش", tokens)

    def test_medical_domain_stopwords_loaded(self):
        analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(domain="medical"),
        )
        result = analyzer.analyze("دکتر بیماری و درمان و دارو و مغز")
        tokens = dict(result.tokens)
        for word in ("دکتر", "بیماری", "درمان", "دارو"):
            self.assertNotIn(word, tokens)
        self.assertIn("مغز", tokens)

    def test_invalid_domain_raises_error(self):
        with self.assertRaises(Exception):
            BilingualTextAnalyzer(AnalyzerConfig(domain="invalid_domain"))

    def test_domain_stopwords_dont_block_meaningful_words(self):
        analyzer = BilingualTextAnalyzer(
            AnalyzerConfig(domain="scientific"),
        )
        result = dict(analyzer.analyze("هوش مصنوعی یادگیری عمیق").tokens)
        for word in ("هوش", "مصنوعی", "یادگیری", "عمیق"):
            self.assertIn(word, result)


if __name__ == "__main__":
    unittest.main()
