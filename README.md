# Rhyme Detector

Modern rhyme detection tool using phonetic analysis. Detects exact rhymes, slant rhymes, assonance, consonance, and suffix rhymes using phonemizer (espeak-ng), panphon for feature-aware phonetic distances, and CMUdict for exact matching.

## Features

- **Exact Rhyme**: Perfect rhymes using CMU pronunciation dictionary
- **Slant Rhyme**: Near-rhymes using phonetic feature distances  
- **Suffix Rhyme**: Matching word endings regardless of stress
- **Assonance**: Vowel sound matching
- **Consonance**: Consonant sound matching

## Setup

Install dependencies using `uv`:

```bash
# Sync all dependencies including dev
uv sync

# Sync only production dependencies
uv sync --no-dev
```

**System Requirement**: Install `espeak-ng` for phonetic analysis:

```bash
# macOS
brew install espeak-ng

# Ubuntu/Debian
sudo apt-get install espeak-ng

# Fedora
sudo dnf install espeak-ng
```

## Usage

### CLI

Compare two words:

```bash
# Using uv run
uv run python -m rhyme_detector orange foreign

# Output:
# orange vs foreign: suffix rhyme
#   exact       0.00
#   slant       0.57
#   suffix      0.67
#   assonance   0.33
#   consonance  1.00
```

More examples:

```bash
# Exact rhyme
uv run python -m rhyme_detector cat hat

# Slant rhyme
uv run python -m rhyme_detector time rhyme

# Assonance
uv run python -m rhyme_detector fleet tree
```

### Python API

```python
from rhyme_detector.main import classify_pair, ipa_cached

# Classify a word pair
scores = classify_pair("moon", "tune")
print(scores)
# {'exact': 1.0, 'slant': 0.93, 'suffix': 0.85, 'assonance': 0.67, 'consonance': 1.0}

# Get IPA representation
ipa_str = ipa_cached("hello")
print(ipa_str)  # həˈloʊ

# Check specific rhyme types
from rhyme_detector.main import exact_rhyme, slant_score, assonance_score

if exact_rhyme("cat", "hat"):
    print("Exact rhyme!")

ia, ib = ipa_cached("light"), ipa_cached("night")
slant = slant_score(ia, ib)
print(f"Slant rhyme score: {slant:.2f}")
```

### Development

Run tests:

```bash
uv run pytest
uv run pytest --cov
```

Format code:

```bash
make format
```

Lint:

```bash
make lint
```

