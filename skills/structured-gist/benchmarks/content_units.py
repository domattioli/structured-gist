#!/usr/bin/env python3
"""
Content-unit extraction for nested-notes outline benchmark.

Per spec-023 research.md D3 & D5: deterministic source-side vs outline-side
normalization split. Source: NFC + strip fenced/inline code + lowercase + sentence
split (regex on [.!?]+newline with abbreviation/decimal guards, list lines as
units). Outline: extract via lint_outline.extract_outline_from_text (fence is
container, never stripped as code), per-node text via lint_outline.parse_line,
shared token normalization (frozen stopword list, 4-rule suffix stripper).

Empty-unit rule (BL-2): units with zero content tokens after stopword removal
are DROPPED from units_total; count reported as units_dropped.

Multiset/set split (D5): brevity numerator/denominator are MULTISET token counts
(every occurrence); coverage and precision use token SETS. Exposed via tokens()
(multiset list) and token_set() (derived frozenset).
"""

import sys
import os
import re
import unicodedata
from typing import List, Tuple, FrozenSet


# Frozen ~120-word stopword list (alphabetized)
STOPWORDS = frozenset([
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an',
    'and', 'any', 'are', "aren't", 'as', 'at', 'be', 'because', 'been',
    'before', 'being', 'below', 'between', 'both', 'but', 'by', 'can',
    "can't", 'could', "couldn't", 'did', "didn't", 'do', 'does', "doesn't",
    'doing', "don't", 'down', 'during', 'each', 'few', 'for', 'from',
    'further', 'had', "hadn't", 'has', "hasn't", 'have', "haven't", 'having',
    'he', "he'd", "he'll", "he's", 'her', 'here', "here's", 'hers', 'herself',
    'him', 'himself', 'his', 'how', "how's", 'i', "i'd", "i'll", "i'm",
    "i've", 'if', 'in', 'into', 'is', "isn't", 'it', "it's", 'its', 'itself',
    'just', 'me', 'might', 'more', 'most', "mustn't", 'my', 'myself', 'no',
    'nor', 'not', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'ought',
    'our', 'ours', 'ourselves', 'out', 'over', 'own', 'same', "shan't",
    'she', "she'd", "she'll", "she's", 'should', "shouldn't", 'so', 'some',
    'such', 'than', 'that', "that's", 'the', 'their', 'theirs', 'them',
    'themselves', 'then', 'there', "there's", 'these', 'they', "they'd",
    "they'll", "they're", "they've", 'this', 'those', 'through', 'to', 'too',
    'under', 'until', 'up', 'very', 'was', "wasn't", 'we', "we'd", "we'll",
    "we're", "we've", 'were', "weren't", 'what', "what's", 'when', "when's",
    'where', "where's", 'which', 'while', 'who', "who's", 'whom', 'why',
    "why's", 'with', "won't", 'would', "wouldn't", 'you', "you'd", "you'll",
    "you're", "you've", 'your', 'yours', 'yourself', 'yourselves',
])


def stem(token: str) -> str:
    """
    Apply 4-rule suffix stripper:
    1. 'sses' -> 'ss'
    2. 'ies' -> 'i'
    3. trailing 's' drop (not 'ss')
    4. 'ing'/'ed' drop only if remaining stem >= 3 chars
    """
    # Rule 1: sses -> ss
    if token.endswith('sses'):
        return token[:-2]

    # Rule 2: ies -> i
    if token.endswith('ies'):
        return token[:-3] + 'i'

    # Rule 3: trailing 's' drop (not 'ss')
    if token.endswith('s') and not token.endswith('ss'):
        return token[:-1]

    # Rule 4: 'ing'/'ed' drop if remaining stem >= 3 chars
    if token.endswith('ing') and len(token) - 3 >= 3:
        return token[:-3]
    if token.endswith('ed') and len(token) - 2 >= 3:
        return token[:-2]

    return token


def normalize_source(text: str) -> List[str]:
    """
    Normalize source text: NFC, strip fenced-code content + inline code spans,
    lowercase. Returns list of normalized lines.
    """
    # NFC normalization
    text = unicodedata.normalize('NFC', text)

    # Strip fenced-code blocks (``` ... ```)
    text = re.sub(r'```[\s\S]*?```', '', text)

    # Strip inline code spans (`...`)
    text = re.sub(r'`[^`]*`', '', text)

    # Lowercase
    text = text.lower()

    # Split into lines
    return text.split('\n')


def split_units(source_text: str) -> List[str]:
    """
    Sentence-split with abbreviation/decimal guards. Markdown list lines
    (-, *, digit-dot prefixed) are one unit each.

    Returns list of sentence strings (units).
    """
    # Normalize source
    lines = normalize_source(source_text)

    # Abbreviations to guard against (lowercase, no trailing dots)
    ABBREVIATIONS = frozenset(['i.e', 'e.g', 'etc', 'vs', 'cf', 'dr', 'mr', 'mrs', 'ms', 'prof', 'fig', 'no', 'al'])

    # Markdown list line pattern: leading optional spaces, then -, *, or digit.
    list_line_re = re.compile(r'^\s*(?:[-*]|\d+\.)\s+')

    units = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Check if this is a markdown list line
        if list_line_re.match(line):
            units.append(stripped)
            continue

        # Sentence split: iterate over matches of [.!?]+(?=\s|$)
        # Only sentence-final punctuation (followed by whitespace/EOL) splits.
        # Guards abbreviations and decimals naturally: dot followed by digit/letter doesn't match.
        punct_re = re.compile(r'[.!?]+(?=\s|$)')

        last_end = 0
        for match in punct_re.finditer(stripped):
            # Get the prefix before this punctuation
            prefix = stripped[:match.start()]

            # Extract the word fragment immediately preceding the punctuation
            word_match = re.search(r'[\w.]+$', prefix)

            is_abbreviation = False
            if word_match:
                word_fragment = word_match.group(0)
                # Remove trailing dot if present
                word_stripped = word_fragment.rstrip('.')
                # Check if it's a known abbreviation or single letter
                if word_stripped in ABBREVIATIONS or len(word_stripped) == 1:
                    is_abbreviation = True

            # If it's an abbreviation, don't split here
            if is_abbreviation:
                continue

            # Otherwise, split here
            sentence = stripped[last_end:match.end()].strip()
            if sentence:
                units.append(sentence)
            last_end = match.end()

        # Add any remaining text (after the last split point)
        if last_end < len(stripped):
            remainder = stripped[last_end:].strip()
            if remainder:
                units.append(remainder)

    return units


def tokens(text: str) -> List[str]:
    """
    MULTISET token list: split on non-alphanumeric, lowercase, drop stopwords,
    stem each. Duplicates retained (multiset).
    """
    # Split on non-alphanumeric
    # NFC here too: outline text gets no other normalization, and a decomposed
    # accent is a non-word character that would cut the word in two.
    tokens_raw = re.split(r'\W+', unicodedata.normalize('NFC', text).lower())

    # Filter out empty strings and stopwords, then stem
    result = []
    for token in tokens_raw:
        if token and token not in STOPWORDS:
            result.append(stem(token))

    return result


def token_set(text: str) -> FrozenSet[str]:
    """
    Token SET (frozenset) derived from tokens.
    """
    return frozenset(tokens(text))


def source_units(source_text: str) -> Tuple[List[Tuple[str, FrozenSet[str]]], int]:
    """
    Extract source units: (raw_sentence, token_set) pairs. Empty-unit rule:
    units with zero tokens after stopword removal are DROPPED and counted.

    Returns (units, dropped_count) where units is list of (raw, token_set),
    and dropped_count is int of empty-token-set units.
    """
    sentences = split_units(source_text)
    units = []
    dropped = 0

    for sentence in sentences:
        token_set_val = token_set(sentence)
        if len(token_set_val) == 0:
            # Empty-unit: drop and count
            dropped += 1
        else:
            units.append((sentence, token_set_val))

    return units, dropped


def outline_content_text(outline_text: str) -> str:
    """
    Extract outline content: import lint_outline via sys.path, use
    extract_outline_from_text to get lines, parse_line to extract text fields,
    join with spaces. Fence is the outline's container, never stripped as code.

    Returns joined content text.
    """
    # Import lint_outline
    lint_outline_path = os.path.join(os.path.dirname(__file__), '..', 'tests')
    sys.path.insert(0, lint_outline_path)
    from lint_outline import extract_outline_from_text, parse_line

    lines, _ = extract_outline_from_text(outline_text)

    text_parts = []
    for line in lines:
        _depth, _family, text = parse_line(line, unit=4)
        if text.strip():
            text_parts.append(text)

    return ' '.join(text_parts)


def unit_covered(unit_tokens: FrozenSet[str], outline_tokens: FrozenSet[str],
                 theta: float = 0.5) -> bool:
    """
    Coverage predicate: len(intersection) / len(unit_tokens) >= theta.
    Caller guarantees unit_tokens nonempty (empty ones dropped upstream).
    """
    if len(unit_tokens) == 0:
        return False

    intersection = unit_tokens & outline_tokens
    return len(intersection) / len(unit_tokens) >= theta


if __name__ == '__main__':
    # Self-check: sample source -> units
    sample_source = "This is a test. It contains multiple sentences! How many units?"
    units_result, dropped = source_units(sample_source)
    print(f"Sample source units: {len(units_result)} units, {dropped} dropped")
    for raw, token_set_val in units_result:
        print(f"  '{raw}' -> {sorted(token_set_val)}")

    # Self-check: sample outline text -> tokens
    sample_outline = """```text
- concept
    I. first step
    II. second step
```"""
    outline_content = outline_content_text(sample_outline)
    outline_tokens = tokens(outline_content)
    print(f"\nSample outline content: '{outline_content}'")
    print(f"Outline tokens (multiset): {outline_tokens}")
    print(f"Outline token_set: {sorted(token_set(outline_content))}")
