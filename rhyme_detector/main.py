"""
Modern rhyme utilities using:
- phonemizer (espeak-ng backend) -> IPA with primary stress
- panphon -> feature-aware distances for slant rhyme
- optional cmudict -> exact rhymes (fast, if available)

CLI:
  python -m rhyme_detector orange foreign
"""


import argparse
import functools
import itertools
import re
from typing import Dict, List, Tuple

import cmudict
import panphon.distance as pnd
from phonemizer import phonemize

_cmu = cmudict.dict()

# IPA vowel characters for English (espeak-ng output)
IPA_VOWEL_CHARS = set("aeiouyɪʊʌɛæɑɒɔəɜɚɐɨʉɵœøʏɞɯ")

# Pattern for finding vowel clusters
IPA_VOWEL_PATTERN = re.compile(f"[{''.join(IPA_VOWEL_CHARS)}]+")


def ipa(word: str) -> str:
    """IPA with primary stress using espeak-ng via phonemizer."""
    # returns e.g. ˈfɔɹɪndʒ for "foreign" (espeak uses ɹ for American 'r')
    return phonemize(
        word,
        language="en-us",
        backend="espeak",
        strip=True,
        preserve_punctuation=False,
        with_stress=True,
        njobs=1,
    )


def rhyme_tail(ipa_str: str) -> str:
    """Slice from primary stress ˈ to end; fallback to last vowel onward."""
    if "ˈ" in ipa_str:
        return ipa_str.split("ˈ", 1)[1]
    # fallback: from last vowel cluster
    m = list(IPA_VOWEL_PATTERN.finditer(ipa_str))
    return ipa_str[m[-1].start():] if m else ipa_str


def vowels_only(ipa_str: str) -> str:
    """Keep just vowel symbols (assonance check helper)."""
    return "".join(ch for ch in ipa_str if ch.lower() in IPA_VOWEL_CHARS)


def final_consonant_cluster(ipa_str: str) -> str:
    """Consonance helper: trailing consonants after last vowel."""
    m = list(IPA_VOWEL_PATTERN.finditer(ipa_str))
    return ipa_str[m[-1].end():] if m else ipa_str


# --- Slant scoring with feature-aware edit distance on rhyme tails ---
_dst = pnd.Distance()


def slant_score(ipa_a: str, ipa_b: str) -> float:
    ta, tb = rhyme_tail(ipa_a), rhyme_tail(ipa_b)
    if not ta or not tb:
        return 0.0
    # Feature-aware distance (lower = closer). Normalize to [0,1].
    d = _dst.weighted_feature_edit_distance(ta, tb)
    # Rough scale by length so similarity is length-agnosticish.
    L = max(len(ta), len(tb))
    return max(0.0, 1.0 - d / (L + 1.0))


def assonance_score(ipa_a: str, ipa_b: str) -> float:
    va, vb = vowels_only(ipa_a), vowels_only(ipa_b)
    return 0.0 if not va or not vb else lcs_ratio(list(va), list(vb))


def consonance_score(ipa_a: str, ipa_b: str) -> float:
    ca, cb = final_consonant_cluster(ipa_a), final_consonant_cluster(ipa_b)
    return 0.0 if not ca or not cb else lcs_ratio(list(ca), list(cb))


def suffix_rhyme_score(ipa_a: str, ipa_b: str) -> float:
    """
    Check for matching endings regardless of stress position.

    :param ipa_a: IPA string for first word
    :type ipa_a: str
    :param ipa_b: IPA string for second word
    :type ipa_b: str
    :return: Score from 0.0 to 1.0 indicating suffix match quality
    :rtype: float
    """
    if not ipa_a or not ipa_b:
        return 0.0

    # Find last vowel onward for both (ignoring stress markers)
    clean_a = ipa_a.replace("ˈ", "").replace("ˌ", "")
    clean_b = ipa_b.replace("ˈ", "").replace("ˌ", "")

    m_a = list(IPA_VOWEL_PATTERN.finditer(clean_a))
    m_b = list(IPA_VOWEL_PATTERN.finditer(clean_b))

    if not m_a or not m_b:
        return 0.0

    suffix_a = clean_a[m_a[-1].start():]
    suffix_b = clean_b[m_b[-1].start():]

    # Check if one suffix ends with the other
    min_len = min(len(suffix_a), len(suffix_b))
    if min_len < 2:  # Need at least 2 chars for meaningful suffix
        return 0.0

    # Compare last N characters where N is the shorter suffix
    if suffix_a[-min_len:] == suffix_b[-min_len:]:
        return min_len / max(len(suffix_a), len(suffix_b))

    # Otherwise use edit distance on suffixes
    d = _dst.weighted_feature_edit_distance(suffix_a, suffix_b)
    L = max(len(suffix_a), len(suffix_b))
    return max(0.0, 1.0 - d / (L + 1.0))


def lcs_ratio(a: List[str], b: List[str]) -> float:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i, j in itertools.product(range(n), range(m)):
        dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    L = dp[n][m]
    return L / max(n, m, 1)


def exact_rhyme(word_a: str, word_b: str) -> bool:
    """Exact CMU rhyme if cmudict is available."""
    if _cmu is None:
        return False

    def rhyming_parts(word: str) -> List[Tuple[str, ...]]:
        prons = _cmu.get(word.lower(), [])
        parts = []
        for p in prons:
            # CMU rhyming part: from last stressed vowel (1) to end
            idx = -1
            for i, ph in enumerate(p):
                if ph[-1] == "1":  # primary stress
                    idx = i
            if idx >= 0:
                parts.append(tuple(p[idx:]))
            else:
                # fallback: from last vowel-like phone
                last_v = max((i for i, ph in enumerate(p) if re.match(r"[AEIOU].*", ph)), default=-1)
                parts.append(tuple(p[last_v:])) if last_v >= 0 else None
        return parts
    pa, pb = set(rhyming_parts(word_a)), set(rhyming_parts(word_b))
    return bool(pa & pb)


def cmu_to_pseudo_ipa(cmu_phones: List[str]) -> str:
    """
    Convert CMU phonemes to a pseudo-IPA representation for rhyme comparison.

    :param cmu_phones: List of CMU phonemes
    :type cmu_phones: List[str]
    :return: Pseudo-IPA string
    :rtype: str
    """
    # Simplified mapping of CMU phonemes to IPA-like representation
    mapping = {
        'AA': 'ɑ', 'AE': 'æ', 'AH': 'ʌ', 'AO': 'ɔ', 'AW': 'aʊ',
        'AY': 'aɪ', 'EH': 'ɛ', 'ER': 'ɝ', 'EY': 'eɪ', 'IH': 'ɪ',
        'IY': 'i', 'OW': 'oʊ', 'OY': 'ɔɪ', 'UH': 'ʊ', 'UW': 'u',
        'B': 'b', 'CH': 'tʃ', 'D': 'd', 'DH': 'ð', 'F': 'f',
        'G': 'g', 'HH': 'h', 'JH': 'dʒ', 'K': 'k', 'L': 'l',
        'M': 'm', 'N': 'n', 'NG': 'ŋ', 'P': 'p', 'R': 'ɹ',
        'S': 's', 'SH': 'ʃ', 'T': 't', 'TH': 'θ', 'V': 'v',
        'W': 'w', 'Y': 'j', 'Z': 'z', 'ZH': 'ʒ'
    }

    result = []
    for phone in cmu_phones:
        # Remove stress markers (0, 1, 2) from vowels
        base_phone = re.sub(r'[012]', '', phone)
        # Add stress marker before primary stress
        if phone.endswith('1'):
            result.append('ˈ')
        result.append(mapping.get(base_phone, base_phone.lower()))

    return ''.join(result)


@functools.lru_cache(maxsize=8192)
def ipa_cached(word: str) -> str:
    try:
        return ipa(word)
    except Exception:
        # Fallback to CMU dict if espeak not available
        prons = _cmu.get(word.lower(), [])
        return cmu_to_pseudo_ipa(prons[0]) if prons else ""


def classify_pair(a: str, b: str) -> Dict[str, float]:
    ia, ib = ipa_cached(a), ipa_cached(b)
    return {
        "exact": 1.0 if exact_rhyme(a, b) else 0.0,
        "slant": slant_score(ia, ib),
        "suffix": suffix_rhyme_score(ia, ib),
        "assonance": assonance_score(ia, ib),
        "consonance": consonance_score(ia, ib),
    }

# --- CLI ---


def main():
    ap = argparse.ArgumentParser(description="Rhyme/slant detection using phonemizer+panphon")
    ap.add_argument("word_a")
    ap.add_argument("word_b")

    args = ap.parse_args()

    res = classify_pair(args.word_a, args.word_b)
    label = (
        "exact rhyme" if res["exact"] >= 1.0 else
        "suffix rhyme" if res["suffix"] >= 0.6 else
        "slant rhyme" if res["slant"] >= 0.6 else
        "assonance" if res["assonance"] >= 0.6 else
        "consonance" if res["consonance"] >= 0.6 else
        "weak/none"
    )
    print(f"{args.word_a} vs {args.word_b}: {label}")
    for k in ["exact", "slant", "suffix", "assonance", "consonance"]:
        print(f"  {k:11s} {res[k]:.2f}")
