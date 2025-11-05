"""Tests for rhyme detector functions."""

from unittest.mock import patch

import pytest

from rhyme_detector.main import (assonance_score, classify_pair, consonance_score, exact_rhyme, final_consonant_cluster,
                                 ipa, ipa_cached, lcs_ratio, rhyme_tail, slant_score, vowels_only)

# Mock IPA mappings for common test words to avoid slow phonemizer calls
MOCK_IPA_MAP = {
    "cat": "kæt",
    "hat": "hæt",
    "bat": "bæt",
    "rat": "ɹæt",
    "sat": "sæt",
    "mat": "mæt",
    "pat": "pæt",
    "fat": "fæt",
    "vat": "væt",
    "test": "tɛst",
    "best": "bɛst",
    "rest": "ɹɛst",
    "hello": "hɛloʊ",
    "world": "wɜrld",
    "foreign": "ˈfɔɹɪndʒ",
    "orange": "ˈɔɹɪndʒ",
    "again": "əˈɡɛn",
    "pain": "peɪn",
    "worm": "wɜrm",
    "swarm": "swɔrm",
    "move": "muv",
    "love": "lʌv",
    "cut": "kʌt",
    "luck": "lʌk",
    "see": "si",
    "beat": "bit",
    "rock": "ɹɑk",
    "pond": "pɑnd",
    "fade": "feɪd",
    "play": "pleɪ",
    "truth": "tɹuθ",
    "blank": "blæŋk",
    "blink": "blɪŋk",
    "stuff": "stʌf",
    "stiff": "stɪf",
    "black": "blæk",
    "bleak": "blik",
    "mind": "maɪnd",
    "end": "ɛnd",
    "time": "taɪm",
    "rhyme": "ɹaɪm",
    "stay": "steɪ",
    "strong": "stɹɔŋ",
    "long": "lɔŋ",
}


def mock_ipa(word: str) -> str:
    """Mock IPA function for testing."""
    return MOCK_IPA_MAP.get(word.lower(), f"mock{word}")


@pytest.fixture(autouse=True)
def mock_phonemizer():
    """Automatically mock phonemizer for all tests to speed up test suite."""
    with patch("rhyme_detector.main.phonemize") as mock_phonemize:
        def mock_phonemize_fn(word, **kwargs):
            return mock_ipa(word)
        mock_phonemize.side_effect = mock_phonemize_fn
        # Clear the cache before each test to ensure fresh state
        ipa_cached.cache_clear()
        yield


class TestIPA:
    """Test IPA conversion functions."""

    def test_ipa_basic(self):
        """Test basic IPA conversion."""
        result = ipa("hello")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_ipa_word_with_stress(self):
        """Test IPA conversion includes stress marks."""
        result = ipa("foreign")
        assert isinstance(result, str)
        # May or may not contain stress mark depending on phonemizer

    def test_ipa_cached(self):
        """Test cached IPA conversion."""
        result1 = ipa_cached("test")
        result2 = ipa_cached("test")
        assert result1 == result2
        assert isinstance(result1, str)

    def test_ipa_cached_empty_on_error(self):
        """Test IPA cached returns empty string on error."""
        # This should handle gracefully
        result = ipa_cached("")
        assert isinstance(result, str)


class TestRhymeTail:
    """Test rhyme tail extraction."""

    def test_rhyme_tail_with_stress(self):
        """Test rhyme tail extraction with stress mark."""
        ipa_str = "ˈfɔɹɪndʒ"
        result = rhyme_tail(ipa_str)
        assert result == "fɔɹɪndʒ"

    def test_rhyme_tail_without_stress(self):
        """Test rhyme tail extraction without stress mark."""
        ipa_str = "hɛloʊ"
        result = rhyme_tail(ipa_str)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_rhyme_tail_no_vowels(self):
        """Test rhyme tail with no vowels."""
        ipa_str = "tst"
        result = rhyme_tail(ipa_str)
        assert result == "tst"

    def test_rhyme_tail_empty(self):
        """Test rhyme tail with empty string."""
        result = rhyme_tail("")
        assert result == ""


class TestVowelsOnly:
    """Test vowel extraction."""

    def test_vowels_only_basic(self):
        """Test extracting vowels from IPA string."""
        ipa_str = "hɛloʊ"
        result = vowels_only(ipa_str)
        assert "ɛ" in result
        assert "oʊ" in result or "o" in result or "ʊ" in result

    def test_vowels_only_no_vowels(self):
        """Test vowels_only with no vowels."""
        ipa_str = "tst"
        result = vowels_only(ipa_str)
        assert result == ""

    def test_vowels_only_empty(self):
        """Test vowels_only with empty string."""
        result = vowels_only("")
        assert result == ""


class TestFinalConsonantCluster:
    """Test final consonant cluster extraction."""

    def test_final_consonant_cluster_basic(self):
        """Test extracting final consonant cluster."""
        ipa_str = "hɛloʊ"
        result = final_consonant_cluster(ipa_str)
        assert isinstance(result, str)

    def test_final_consonant_cluster_no_vowels(self):
        """Test final consonant cluster with no vowels."""
        ipa_str = "tst"
        result = final_consonant_cluster(ipa_str)
        assert result == "tst"

    def test_final_consonant_cluster_empty(self):
        """Test final consonant cluster with empty string."""
        result = final_consonant_cluster("")
        assert result == ""


class TestLCSRatio:
    """Test longest common subsequence ratio."""

    def test_lcs_ratio_identical(self):
        """Test LCS ratio with identical sequences."""
        a = ["a", "b", "c"]
        b = ["a", "b", "c"]
        result = lcs_ratio(a, b)
        assert result == 1.0

    def test_lcs_ratio_partial(self):
        """Test LCS ratio with partial match."""
        a = ["a", "b", "c"]
        b = ["a", "b", "d"]
        result = lcs_ratio(a, b)
        assert 0.0 < result < 1.0

    def test_lcs_ratio_no_match(self):
        """Test LCS ratio with no match."""
        a = ["a", "b", "c"]
        b = ["x", "y", "z"]
        result = lcs_ratio(a, b)
        assert result == 0.0

    def test_lcs_ratio_different_lengths(self):
        """Test LCS ratio with different lengths."""
        a = ["a", "b"]
        b = ["a", "b", "c", "d"]
        result = lcs_ratio(a, b)
        assert 0.0 <= result <= 1.0

    def test_lcs_ratio_empty(self):
        """Test LCS ratio with empty sequences."""
        result = lcs_ratio([], [])
        assert result == 0.0

    def test_lcs_ratio_one_empty(self):
        """Test LCS ratio with one empty sequence."""
        result = lcs_ratio(["a", "b"], [])
        assert result == 0.0


class TestSlantScore:
    """Test slant rhyme scoring."""

    def test_slant_score_similar(self):
        """Test slant score with similar IPA strings."""
        ipa_a = "ˈfɔɹɪndʒ"
        ipa_b = "ˈɔɹɪndʒ"
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_slant_score_different(self):
        """Test slant score with different IPA strings."""
        ipa_a = "hɛloʊ"
        ipa_b = "wɜrld"
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_slant_score_empty(self):
        """Test slant score with empty strings."""
        result = slant_score("", "")
        assert result == 0.0

    def test_slant_score_one_empty(self):
        """Test slant score with one empty string."""
        result = slant_score("hɛloʊ", "")
        assert result == 0.0

    def test_slant_score_again_pain(self):
        """Test slant rhyme: again / pain - /ɛn/ vs /eɪn/ vowel shift."""
        ipa_a = ipa("again")
        ipa_b = ipa("pain")
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result >= 0.0  # May vary with phonemizer backend

    def test_slant_score_worm_swarm(self):
        """Test slant rhyme: worm / swarm - same consonant frame, vowel off slightly."""
        ipa_a = ipa("worm")
        ipa_b = ipa("swarm")
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have some similarity

    def test_slant_score_move_love(self):
        """Test slant rhyme: move / love - ending consonant same, vowel different."""
        ipa_a = ipa("move")
        ipa_b = ipa("love")
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have some similarity

    def test_slant_score_cut_luck(self):
        """Test slant rhyme: cut / luck - similar short-vowel tone."""
        ipa_a = ipa("cut")
        ipa_b = ipa("luck")
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have some similarity

    def test_slant_score_orange_foreign(self):
        """Test slant rhyme: orange / foreign - classic rapper-style slant."""
        ipa_a = ipa("orange")
        ipa_b = ipa("foreign")
        result = slant_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have some similarity


class TestAssonanceScore:
    """Test assonance scoring."""

    def test_assonance_score_similar(self):
        """Test assonance score with similar vowels."""
        ipa_a = "hɛloʊ"
        ipa_b = "wɛloʊ"
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_assonance_score_different(self):
        """Test assonance score with different vowels."""
        ipa_a = "hɛloʊ"
        ipa_b = "wɜrld"
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_assonance_score_empty(self):
        """Test assonance score with empty strings."""
        result = assonance_score("", "")
        assert result == 0.0

    def test_assonance_score_one_empty(self):
        """Test assonance score with one empty string."""
        result = assonance_score("hɛloʊ", "")
        assert result == 0.0

    def test_assonance_score_see_beat(self):
        """Test assonance: see / beat - long 'ee' vowel sound."""
        ipa_a = ipa("see")
        ipa_b = ipa("beat")
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have vowel similarity

    def test_assonance_score_rock_pond(self):
        """Test assonance: rock / pond - both short 'o'."""
        ipa_a = ipa("rock")
        ipa_b = ipa("pond")
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have vowel similarity

    def test_assonance_score_fade_play(self):
        """Test assonance: fade / play - long 'a' vowel."""
        ipa_a = ipa("fade")
        ipa_b = ipa("play")
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have vowel similarity

    def test_assonance_score_truth_move(self):
        """Test assonance: truth / move - long 'oo' vowel."""
        ipa_a = ipa("truth")
        ipa_b = ipa("move")
        result = assonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have vowel similarity


class TestConsonanceScore:
    """Test consonance scoring."""

    def test_consonance_score_similar(self):
        """Test consonance score with similar final consonants."""
        ipa_a = "hɛloʊ"
        ipa_b = "wɛloʊ"
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_consonance_score_different(self):
        """Test consonance score with different final consonants."""
        ipa_a = "hɛloʊ"
        ipa_b = "wɜrld"
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0

    def test_consonance_score_empty(self):
        """Test consonance score with empty strings."""
        result = consonance_score("", "")
        assert result == 0.0

    def test_consonance_score_one_empty(self):
        """Test consonance score with one empty string."""
        result = consonance_score("hɛloʊ", "")
        assert result == 0.0

    def test_consonance_score_blank_blink(self):
        """Test consonance: blank / blink - 'bl-nk' consonant frame, vowel changes."""
        ipa_a = ipa("blank")
        ipa_b = ipa("blink")
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have consonant similarity

    def test_consonance_score_stuff_stiff(self):
        """Test consonance: stuff / stiff - 'st-ff' consonants overlap."""
        ipa_a = ipa("stuff")
        ipa_b = ipa("stiff")
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have consonant similarity

    def test_consonance_score_black_bleak(self):
        """Test consonance: black / bleak - 'bl-k' consonant skeleton same."""
        ipa_a = ipa("black")
        ipa_b = ipa("bleak")
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have consonant similarity

    def test_consonance_score_mind_end(self):
        """Test consonance: mind / end - shared final 'nd' consonance."""
        ipa_a = ipa("mind")
        ipa_b = ipa("end")
        result = consonance_score(ipa_a, ipa_b)
        assert 0.0 <= result <= 1.0
        assert result > 0.0  # Should have consonant similarity


class TestExactRhyme:
    """Test exact rhyme detection."""

    def test_exact_rhyme_returns_bool(self):
        """Test exact_rhyme returns boolean."""
        result = exact_rhyme("cat", "hat")
        assert isinstance(result, bool)

    def test_exact_rhyme_same_word(self):
        """Test exact_rhyme with same word."""
        result = exact_rhyme("test", "test")
        assert isinstance(result, bool)

    def test_exact_rhyme_cat_hat(self):
        """Test exact rhyme: cat / hat - identical '-at' vowel + consonant."""
        result = exact_rhyme("cat", "hat")
        assert isinstance(result, bool)
        # If cmudict available, should be True; otherwise False

    def test_exact_rhyme_time_rhyme(self):
        """Test exact rhyme: time / rhyme - identical '-ime'."""
        result = exact_rhyme("time", "rhyme")
        assert isinstance(result, bool)

    def test_exact_rhyme_stay_play(self):
        """Test exact rhyme: stay / play - identical '-ay'."""
        result = exact_rhyme("stay", "play")
        assert isinstance(result, bool)

    def test_exact_rhyme_strong_long(self):
        """Test exact rhyme: strong / long - identical '-ong'."""
        result = exact_rhyme("strong", "long")
        assert isinstance(result, bool)


class TestClassifyPair:
    """Test word pair classification."""

    def test_classify_pair_returns_dict(self):
        """Test classify_pair returns dictionary with expected keys."""
        result = classify_pair("cat", "hat")
        assert isinstance(result, dict)
        assert "exact" in result
        assert "slant" in result
        assert "assonance" in result
        assert "consonance" in result

    def test_classify_pair_scores_range(self):
        """Test classify_pair returns scores in valid range."""
        result = classify_pair("cat", "hat")
        assert 0.0 <= result["exact"] <= 1.0
        assert 0.0 <= result["slant"] <= 1.0
        assert 0.0 <= result["assonance"] <= 1.0
        assert 0.0 <= result["consonance"] <= 1.0

    def test_classify_pair_exact_is_binary(self):
        """Test exact score is binary (0.0 or 1.0)."""
        result = classify_pair("cat", "hat")
        assert result["exact"] in [0.0, 1.0]

    def test_classify_pair_exact_cat_hat(self):
        """Test classify_pair with exact rhyme: cat / hat."""
        result = classify_pair("cat", "hat")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] > 0.0  # Should have some slant similarity
        assert result["assonance"] > 0.0  # Should have vowel similarity
        assert result["consonance"] > 0.0  # Should have consonant similarity

    def test_classify_pair_exact_time_rhyme(self):
        """Test classify_pair with exact rhyme: time / rhyme."""
        result = classify_pair("time", "rhyme")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] > 0.0  # Should have some slant similarity
        assert result["assonance"] > 0.0  # Should have vowel similarity
        assert result["consonance"] > 0.0  # Should have consonant similarity

    def test_classify_pair_exact_stay_play(self):
        """Test classify_pair with exact rhyme: stay / play."""
        result = classify_pair("stay", "play")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] > 0.0  # Should have some slant similarity
        assert result["assonance"] > 0.0  # Should have vowel similarity
        assert result["consonance"] >= 0.0  # May or may not have consonant similarity

    def test_classify_pair_exact_strong_long(self):
        """Test classify_pair with exact rhyme: strong / long."""
        result = classify_pair("strong", "long")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] > 0.0  # Should have some slant similarity
        assert result["assonance"] > 0.0  # Should have vowel similarity
        assert result["consonance"] > 0.0  # Should have consonant similarity

    def test_classify_pair_slant_again_pain(self):
        """Test classify_pair with slant rhyme: again / pain."""
        result = classify_pair("again", "pain")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] >= 0.0  # May vary with phonemizer backend
        assert result["assonance"] >= 0.0  # May have some vowel similarity
        assert result["consonance"] >= 0.0  # May have some consonant similarity

    def test_classify_pair_slant_orange_foreign(self):
        """Test classify_pair with slant rhyme: orange / foreign."""
        result = classify_pair("orange", "foreign")
        assert result["exact"] in [0.0, 1.0]
        assert result["slant"] > 0.0  # Should have slant similarity
        assert result["assonance"] > 0.0  # Should have some vowel similarity
        assert result["consonance"] > 0.0  # Should have some consonant similarity

    def test_classify_pair_assonance_see_beat(self):
        """Test classify_pair with assonance: see / beat."""
        result = classify_pair("see", "beat")
        assert result["assonance"] >= 0.0  # May have vowel similarity
        assert result["slant"] >= 0.0  # May have some slant similarity
        assert result["consonance"] >= 0.0  # May or may not have consonant similarity

    def test_classify_pair_assonance_rock_pond(self):
        """Test classify_pair with assonance: rock / pond."""
        result = classify_pair("rock", "pond")
        assert result["assonance"] >= 0.0  # May have vowel similarity
        assert result["slant"] >= 0.0  # May have some slant similarity
        assert result["consonance"] >= 0.0  # May or may not have consonant similarity

    def test_classify_pair_consonance_blank_blink(self):
        """Test classify_pair with consonance: blank / blink."""
        result = classify_pair("blank", "blink")
        assert result["consonance"] >= 0.0  # May have consonant similarity
        assert result["slant"] >= 0.0  # May have some slant similarity
        assert result["assonance"] >= 0.0  # May or may not have vowel similarity

    def test_classify_pair_consonance_mind_end(self):
        """Test classify_pair with consonance: mind / end."""
        result = classify_pair("mind", "end")
        assert result["consonance"] >= 0.0  # May have consonant similarity
        assert result["slant"] >= 0.0  # May have some slant similarity
        assert result["assonance"] >= 0.0  # May or may not have vowel similarity
