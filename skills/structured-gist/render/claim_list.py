#!/usr/bin/env python3
"""
Claim-list render target for structured-gist outline trees.

Implements FR-018, FR-018a, FR-018b, FR-019, FR-020:
- Emits JSONL (one claim record per line)
- Each record: claim, modality, polarity, source_span, parent_id
- Validates against published schema
- Derived view of the existing outline tree (reuses lint_outline parser)

No external dependencies beyond Python 3 stdlib.
"""

import json
import re
import sys
from functools import reduce
from math import gcd
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
from io import StringIO

try:
    # Installed package: lint_outline sits beside this module
    from .lint_outline import parse_line, extract_outline_from_text, lint_text
except ImportError:
    # Script or flat import: add parent directory to path for lint_outline import
    sys.path.insert(0, str(Path(__file__).parent.parent / 'tests'))

    from lint_outline import parse_line, extract_outline_from_text, lint_text


# Load and cache the schema
def _load_schema() -> Dict[str, Any]:
    """Load the claim_list schema from the adjacent JSON file."""
    schema_path = Path(__file__).parent / 'claim_list.schema.json'
    with open(schema_path, 'r', encoding='utf-8') as f:
        return json.load(f)


_SCHEMA = _load_schema()


# Branch names of the summary and report presets (SKILL.md) that hold a word
# from the verb list below.
_PRESET_LABELS = {'needs operator', 'open questions'}


def _has_verb_predicate(text: str) -> bool:
    """
    Heuristic: determine if text contains a verb/predicate.

    Returns True if text contains:
    - Common auxiliary/modal verbs (is, are, was, were, has, have, had, do, does, did,
      can, could, will, would, should, must, may, might, shall)
    - Common verbs (be, have, do, go, get, make, take, know, give, come, use, find, tell,
      work, call, try, ask, need, feel, become, leave, put, mean, seem, help, talk, turn,
      start, show, hear, play, run, move, like, live, believe, hold, bring, begin, let,
      provide, contain, validate, check, require, allow, enable, disable, perform,
      support, expect, represent, implement, define, create, generate, produce, process,
      handle, manage, control, maintain, update, remove, add, delete, modify, retrieve,
      store, load, save, open, close, read, write, execute, return, throw, catch, pass,
      fail, succeed, etc.)
    - Words ending in -ed (past tense forms)
    - Words ending in -ing (gerund/progressive forms)

    Does NOT count bare noun phrases like "Configuration" or "Name", nor any
    one-word text: "Observed", "Timing" and "Process" are labels, although the
    word on its own could be a verb.
    """
    if not text or not text.strip():
        return False

    # Strip surrounding ** if present (from bold markdown)
    cleaned = text.strip()
    if cleaned.startswith('**') and cleaned.endswith('**'):
        cleaned = cleaned[2:-2].strip()

    if len(cleaned.split()) < 2 or cleaned.lower() in _PRESET_LABELS:
        return False

    # Common auxiliary and modal verbs
    auxiliaries = {
        'is', 'are', 'was', 'were', 'been', 'be',
        'has', 'have', 'had',
        'does', 'do', 'did',
        'can', 'could', 'will', 'would', 'should', 'must', 'may', 'might', 'shall',
    }

    # Common content verbs (infinitive forms)
    verbs = {
        'go', 'get', 'make', 'take', 'know', 'give', 'come', 'use', 'find', 'tell',
        'work', 'call', 'try', 'ask', 'need', 'feel', 'become', 'leave', 'put', 'mean',
        'seem', 'help', 'talk', 'turn', 'start', 'show', 'hear', 'play', 'run', 'move',
        'like', 'live', 'believe', 'hold', 'bring', 'begin', 'let', 'provide', 'contain',
        'validate', 'check', 'require', 'allow', 'enable', 'disable', 'perform', 'support',
        'expect', 'represent', 'implement', 'define', 'create', 'generate', 'produce',
        'process', 'handle', 'manage', 'control', 'maintain', 'update', 'remove', 'add',
        'delete', 'modify', 'retrieve', 'store', 'load', 'save', 'open', 'close',
        'read', 'write', 'execute', 'return', 'throw', 'catch', 'pass', 'fail', 'succeed',
        'resolve', 'render', 'emit', 'consume', 'accept', 'reject', 'parse', 'compute',
        'apply', 'enforce', 'collect', 'gather', 'extract', 'combine', 'merge', 'split',
        'build', 'develop', 'ship', 'test', 'verify', 'validate', 'inspect', 'audit',
        'cover', 'fix', 'resolve', 'discover', 'investigate', 'determine', 'calculate',
        'measure', 'record', 'track', 'flag', 'warn', 'report', 'document', 'explain',
        'describe', 'analyze', 'examine', 'review', 'check', 'assess', 'evaluate',
    }

    # Split text into words
    words = cleaned.split()

    for word in words:
        # Remove punctuation for comparison
        word_stripped = word.rstrip('.,;:!?\'")').lower()

        # Check for auxiliary verbs
        if word_stripped in auxiliaries:
            return True

        # Check for common verbs (3rd person singular: adds, makes, validates, etc.)
        if word_stripped[:-1] in verbs and word_stripped.endswith('s'):
            return True

        # Check for past tense (-ed)
        if word_stripped.endswith('ed') and len(word_stripped) > 3:
            return True

        # Check for progressive (-ing)
        if word_stripped.endswith('ing') and len(word_stripped) > 4:
            return True

        # Check infinitive forms
        if word_stripped in verbs:
            return True

    return False


def _validate_record(record: Dict[str, Any]) -> List[str]:
    """
    Validate a claim record against the schema.
    Returns list of validation errors (empty if valid).
    """
    errors = []

    # Check required keys
    required_keys = {'claim', 'modality', 'polarity', 'source_span', 'parent_id'}
    missing = required_keys - set(record.keys())
    if missing:
        errors.append(f"Missing required keys: {missing}")

    # Check no extra keys
    extra = set(record.keys()) - required_keys
    if extra:
        errors.append(f"Unexpected extra keys: {extra}")

    # Check types and values
    if 'claim' in record:
        if not isinstance(record['claim'], str):
            errors.append(f"'claim' must be string, got {type(record['claim'])}")

    if 'modality' in record:
        if not isinstance(record['modality'], str):
            errors.append(f"'modality' must be string, got {type(record['modality'])}")
        elif record['modality'] not in ['assertion', 'epistemic_hedge', 'deontic_hedge']:
            errors.append(f"'modality' must be one of ['assertion', 'epistemic_hedge', 'deontic_hedge'], got {record['modality']}")

    if 'polarity' in record:
        if not isinstance(record['polarity'], str):
            errors.append(f"'polarity' must be string, got {type(record['polarity'])}")
        elif record['polarity'] not in ['affirmative', 'negative']:
            errors.append(f"'polarity' must be one of ['affirmative', 'negative'], got {record['polarity']}")

    if 'source_span' in record:
        if not isinstance(record['source_span'], dict):
            errors.append(f"'source_span' must be dict, got {type(record['source_span'])}")
        else:
            ss = record['source_span']
            if 'start' not in ss:
                errors.append("'source_span' missing 'start' key")
            elif not isinstance(ss.get('start'), int):
                errors.append(f"'source_span.start' must be int, got {type(ss.get('start'))}")

            if 'end' not in ss:
                errors.append("'source_span' missing 'end' key")
            elif not isinstance(ss.get('end'), int):
                errors.append(f"'source_span.end' must be int, got {type(ss.get('end'))}")

            if 'text' not in ss:
                errors.append("'source_span' missing 'text' key")
            elif not isinstance(ss.get('text'), str):
                errors.append(f"'source_span.text' must be string, got {type(ss.get('text'))}")

    if 'parent_id' in record:
        if not isinstance(record['parent_id'], str):
            errors.append(f"'parent_id' must be string, got {type(record['parent_id'])}")

    return errors


def _build_parent_id(depth: int, node_index: int) -> str:
    """
    Generate a stable parent_id for a node.
    Uses depth and node index, so re-wrapping a line does not change it.
    """
    return f"node_{depth}_{node_index}"


# An unfenced line that starts a new Markdown block never continues a node.
_BLOCK_START = re.compile(r'\s*(?:#{1,6}\s|```|[|>])')


def _source_rows(outline_text: str, is_block_mode: bool) -> List[Tuple[int, str, bool]]:
    """
    (offset, line, follows_blank) for each line extract_outline_from_text
    returned, in the same order: the non-blank lines of the first fence, or of
    the whole text when there is no fenced outline. The lines are the source's
    own, before the responsive-mode rewrite.
    """
    rows = []
    inside = not is_block_mode
    follows_blank = True
    offset = 0
    for line in outline_text.split('\n'):
        if is_block_mode and line.startswith('```'):
            if inside:
                break
            inside = True
        elif inside and line.strip():
            rows.append((offset, line, follows_blank))
        follows_blank = not line.strip()
        offset += len(line) + 1
    return rows


def _parse_nodes(outline_text: str) -> List[Tuple[int, str, str, int, int]]:
    """
    Parse an outline into (depth, family, text, start, end) nodes, where
    outline_text[start:end] is the node text in the source.

    Two steps match lint_outline: a line without a marker continues the node
    above it, and the indent unit is read from the outline (4 spaces in block
    mode, 2 in inline). In an unfenced text a markerless line continues a node
    only when it directly follows it, so prose around the outline stays out.
    """
    lines, is_block_mode = extract_outline_from_text(outline_text)
    merged = []  # [line, start, end]
    node_open = False
    for line, (offset, source, follows_blank) in zip(lines, _source_rows(outline_text, is_block_mode)):
        _, family, text = parse_line(line)
        if family != 'unknown':
            # The text ends its line, so its last occurrence there is the node.
            start = offset + source.rfind(text)
            merged.append([line, start, start + len(text)])
            node_open = True
        elif merged and (is_block_mode or (
                node_open and not follows_blank and not _BLOCK_START.match(line))):
            merged[-1][0] += ' ' + line.strip()
            merged[-1][2] = offset + len(source.rstrip())
        else:
            node_open = False

    indents = [len(line) - len(line.lstrip(' ')) for line, _, _ in merged]
    unit = reduce(gcd, indents, 0) or 2
    return [parse_line(line, unit=unit) + (start, end) for line, start, end in merged]


def render_claim_list(outline_text: str) -> str:
    """
    Render an outline tree as a claim-list JSONL.

    Args:
        outline_text: The outline text (any render mode: block, inline, or responsive)

    Returns:
        JSONL output (one JSON object per line, one line per claim)

    Raises:
        ValueError: If any emitted record fails schema validation
    """
    parsed = _parse_nodes(outline_text)
    if not parsed:
        return ""

    # Build parent index: map each node to its parent's index
    parent_index = {}
    for i, (depth, _family, _text, _start, _end) in enumerate(parsed):
        if depth == 0:
            parent_index[i] = None
        else:
            # Find nearest ancestor with depth < current depth
            parent = None
            for j in range(i - 1, -1, -1):
                if parsed[j][0] < depth:
                    parent = j
                    break
            parent_index[i] = parent

    # Emit claims
    records = []
    output = StringIO()

    for i, (depth, family, text, start, end) in enumerate(parsed):
        # Determine parent_id
        parent_i = parent_index[i]
        if parent_i is not None:
            parent_id = _build_parent_id(parsed[parent_i][0], parent_i)
        else:
            parent_id = "root"

        # Decide whether to emit and what to emit
        should_emit = False
        claim_text = None

        if family == 'dash':
            # Concept nodes NEVER emit
            should_emit = False
        elif family == 'arrow':
            # Explanation nodes ALWAYS emit
            should_emit = True
            claim_text = text
        elif family in ('uroman', 'ualpha', 'lroman', 'lalpha'):
            # Enumerator nodes ALWAYS emit
            should_emit = True
            claim_text = text
        elif family == 'attr':
            # Attribute nodes emit only if their own text holds a verb or
            # predicate. A bare label emits nothing: its ↪ child, if any,
            # already emits the claim, with this attribute as its parent.
            if _has_verb_predicate(text):
                should_emit = True
                claim_text = text

        # Build and validate record
        if should_emit and claim_text:
            record = {
                'claim': claim_text,
                'modality': 'assertion',  # Default; could be enhanced with hedge detection
                'polarity': 'affirmative',  # Default; could be enhanced with negation detection
                'source_span': {
                    'start': start,
                    'end': end,
                    'text': outline_text[start:end]
                },
                'parent_id': parent_id
            }

            # Validate record against schema
            validation_errors = _validate_record(record)
            if validation_errors:
                raise ValueError(f"Schema validation failed for record: {validation_errors}\nRecord: {record}")

            # Emit JSONL line
            output.write(json.dumps(record) + '\n')
            records.append(record)

    return output.getvalue()


_FALLBACK_VERSION = "0.12.0"


def _package_version():
    """Installed distribution version, else the bundled constant."""
    try:
        from importlib.metadata import version, PackageNotFoundError
        try:
            return version("structured-gist")
        except PackageNotFoundError:
            return _FALLBACK_VERSION
    except ImportError:
        return _FALLBACK_VERSION


def main(argv=None):
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="structured-gist-claims",
        description="Render a structured-gist outline as JSONL claim records.",
    )
    parser.add_argument("file", nargs="?", default=None,
                        help="outline file to read (default: stdin)")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {_package_version()}")
    args = parser.parse_args(argv)

    if args.file is not None:
        # Read from file
        with open(args.file, 'r', encoding='utf-8') as f:
            text = f.read()
    else:
        # Read from stdin
        text = sys.stdin.read()

    try:
        jsonl = render_claim_list(text)
        print(jsonl, end='')
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
