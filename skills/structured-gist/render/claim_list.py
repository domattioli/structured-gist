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


# ---------------------------------------------------------------------------
# Qualifier detection: polarity and modality of one claim.
#
# Lexical and deterministic, tuned for precision over recall. The rules and
# their known limits are documented in README.md, "Modality and polarity".
# ---------------------------------------------------------------------------

# Cue-word boundaries. A hyphen, slash or path dot also joins a word, so
# "not-null", "yes/no" and "not.md" hold no cue.
_W = r'(?<![\w/-])'
_E = r'(?![\w/-]|\.\w)'
_BE = r"(?:is|are|was|were|be|been|being|remains?|isn['’]t|aren['’]t|wasn['’]t|weren['’]t)"
_ADV = r'(?:(?:not|also|only|still|always|now|currently|no longer|strictly|explicitly|technically)\s+)*'

# Stand-in for a masked code span, quotation or URL: keeps the sentence shape.
_MASK = ' X '

# Opening and closing runs are equally long and hold every backtick next to
# them. Without that a long run is retried at each of its own positions.
_CODE_SPAN = re.compile(r'(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)')
# A closing comma or full stop inside the quotes belongs to the sentence.
_QUOTED = re.compile(r'"[^"]*?([.,;:]?)"|“[^“”]*?([.,;:]?)”|(?<!\w)[\'‘][^\'’]+?([.,;:]?)[\'’](?!\w)')
_WHOLE_QUOTE = re.compile(r'^["“]([^"“”]+)["”]\.?$')
_URL = re.compile(r'\b\w+://\S+')
_EMPHASIS = re.compile(r'\*+|(?<!\w)_+|_+(?!\w)')
# One- and two-word parentheticals are terse qualifiers (SKILL.md R9) and
# stay; a longer one is an aside, not the claim.
_ASIDE = re.compile(r'\(\s*[^\s()]+(?:\s+[^\s()]+){2,}\s*\)')
# Subordinate clauses state a condition, a reason or a property of some noun,
# not the claim. Each runs to the next clause punctuation. "that" opens one
# only when a verb follows directly ("a flag that must be set"); after a verb
# it opens the claim's own content ("shows that X is not needed"). A question
# word that opens the claim is its subject ("which name wins is not settled").
_SUBORDINATE = re.compile(
    r'(?!^(?:whether|where|why|how|who|whose|which)\b)' + _W
    + r'(?:if|unless|when|whenever|while|whereas|because|since|although|though|until'
    r'|whether|where|why|how|who|whom|whose|which|so that'
    r'|(?<=, )as(?=\s+(?:the|it|its|this|they|there|we)\b)'
    r"|that(?=\s+(?:is|are|was|were|has|have|had|do|does|did|can|could|will|would|must|should"
    r"|shall|may|might|never|no longer|cannot|seems?|appears?|\w+n['’]t)\b))"
    + _E + r'(?:[^,;:.()—–]|\.(?=\S))*',
    re.IGNORECASE)

_NEGATION = re.compile(
    r"\b\w+n['’]t\b|"
    + _W + r'(?:not|never|no|cannot|none|nothing|nobody|nowhere|neither|nor|without)' + _E,
    re.IGNORECASE)
_CONTRAST = r'(?:,\s*(?:(?:and|but)\s+)?|\(\s*)not' + _E
_STAGES = (r'approved|checked|completed|confirmed|deployed|finished|fixed|implemented|installed|merged'
           r'|planned|published|released|resolved|reviewed|scheduled|shipped|started|tested|verified')
# Uses of those words that do not negate the claim. Removed before the
# negation test.
_NOT_NEGATION = re.compile('|'.join([
    # "not only fast", "no more than 5", "no doubt", "none other than"
    _W + r'not\s+(?:only|just|merely|simply|solely|least)' + _E,
    _W + r'(?:not|no)\s+(?:more|less|fewer|greater|longer|later|earlier|sooner)\s+than' + _E,
    _W + r'no\s+(?:doubt|matter)' + _E,
    _W + r'(?:none\s+other\s+than|nothing\s+but)' + _E,
    # "No. 3", "no. #3". Without the full stop it is a count: "no 5xx errors"
    _W + r'no\.\s*#?\d',
    # "yes or no", "ready or not"
    _W + r'or\s+(?:not|no)' + _E,
    # Contrast on one phrase: "uses the API, not the CLI", "per layer (not per
    # weight)", "beats X but not Y", "sent by post, never by email". A
    # predicate stays: "not yet", "not scheduled", "not reusable".
    _CONTRAST + r'(?!\s+(?:yet|(?:\w+ly\s+)?[\w-]*(?:[^\We]ed|able|ible))\b)',
    # After another participle it is the alternative that was not taken:
    # "rotated, not deleted", "added (not concatenated)". A stage of the work
    # is still open and stays: "merged, not deployed".
    r'(?<=[^\We]ed)\s*' + _CONTRAST + r'(?=\s+[\w-]*[^\We]ed\b)(?!\s+(?:' + _STAGES + r')\b)',
    _W + r'but\s+not' + _E + r'(?!\s+yet\b)',
    r'[,—–-]\s*never\s+(?:a|an|the|as|at|by|for|from|in|on|through|to|via|with)' + _E,
]), re.IGNORECASE)
# "without X" / "with no X" qualifies how something runs. It is the claim's
# own negation only as the predicate: right after a form of "be", or as a
# whole fragment ("without approval") with no main clause after a comma.
_WITHOUT = re.compile(_W + r'(?:without|with\s+no)' + _E, re.IGNORECASE)
_WITHOUT_PREDICATE = re.compile(
    r'^\s*(?:without|with\s+no)\b[^,;:]*$|\b' + _BE + r'\s+' + _ADV + r'(?:without|with\s+no)\b',
    re.IGNORECASE)

_EPISTEMIC = re.compile('|'.join([
    _W + r'(?:might|maybe|perhaps|possibly|probably|presumably|apparently|seemingly|supposedly'
    r'|reportedly|allegedly|potentially|tentatively|unlikely|unconfirmed|unverified|uncertain'
    r'|unclear)' + _E,
    # "equally likely" and "as likely as" state a probability, not a doubt.
    r'(?<!equally )(?<!as )(?<!how )' + _W + r'likely' + _E,
    # "could not" and "never could" are past inability.
    r'(?<!never )' + _W + r'could' + _E + r'(?!\s+(?:not|never)\b)',
    _W + r'(?:appear(?:s|ed)?\s+to|seem(?:s|ed)?)' + _E,
    _W + r'possible\s+that' + _E + r'|\(\s*possible\s*\)',
    r'\b' + _BE + r'\s+' + _ADV + r'(?:(?:widely|generally)\s+)?(?:believed|assumed|thought|presumed|suspected|unknown)' + _E,
    r"(?:" + _W + r"not|n['’]t)\s+(?:(?:yet|been|fully|entirely)\s+)*(?:confirmed|verified|certain|sure|clear|known)" + _E,
    _W + r'(?:I|we)\s+(?:think|believe|suspect|assume|guess)' + _E,
    _W + r'not\s+necessarily' + _E,
]), re.IGNORECASE)

_DEONTIC = re.compile('|'.join([
    _W + r'(?:must|shall|ought\s+to|mandatory|obligatory|optionally)' + _E,
    # "Should the job fail, retry" is a condition.
    r'(?!^\s*should\s+(?:the|a|an|any|this|that|it|you|we)\b)' + _W + r'should' + _E,
    r"(?!^\s*should)\b(?:should|must|need)n['’]t\b",
    # "the need to X" is a noun; "have to do with" is a relation.
    r'(?<!the )(?<!a )(?<!any )(?<!no )' + _W + r'needs?\s+to' + _E,
    _W + r'(?:has|have)\s+to' + _E + r'(?!\s+do\s+with\b)',
    # Participles count as predicates or terse labels only: "is required",
    # "Node 18 required", "optional cache". "The fix required two commits" and
    # "all required fields" are plain assertions.
    r'\b' + _BE + r'\s+' + _ADV
    + r'(?:required|optional|recommended|allowed|permitted|forbidden|prohibited)' + _E,
    _W + r'(?:required|optional|recommended|forbidden|prohibited|(?:not|never)\s+(?:allowed|permitted))'
    r'\s*(?=$|[,;:.)—–])',
    r'^\s*(?:optional|recommended|forbidden|prohibited)' + _E,
]), re.IGNORECASE)

# `may` is either word. MAY in capitals is the RFC 2119 permission. In lower
# case it is a possibility, unless the frame grants permission: "may only",
# "may be omitted", or a person followed by an action verb. An agent, client
# or caller can be a program, and a program that "may crash" has no leave to.
_MAY_CAPS = re.compile(_W + r'MAY' + _E)
_MAY = re.compile(_W + r'may' + _E)
# "May" can only be the verb at the start of a sentence. There it is still a
# month or a name before a number, a capital, or a verb in -s ("May asks").
_MAY_INITIAL = re.compile(
    r'(?:^|[.;:]\s+)\s*May(?=\s+[a-z])(?!\s+(?:\w+ly\s+)?\w*[^su\W]s\b)')
_MAY_PERMISSION = re.compile(
    _W + r'(?:may\s+only\b'
    r'|may\s+(?:not\s+)?be\s+(?:used|omitted|skipped|reused|merged|edited|run|called|set|passed'
    r'|left|overridden|shared|copied|dropped|removed|added)\b'
    r'|(?:you|anyone|(?:user|operator|contributor|participant|member|author|admin'
    r'|reviewer|maintainer|employee)s?)\s+may\s+(?:not\s+)?'
    r'(?!(?:not|also|still|even|be|have|need|want|feel|find|see|know|experience|notice|lose|fail|depend'
    r'|forget|miss|hit|encounter|expect|get|run\s+into)\b))',
    re.IGNORECASE)


def _claim_clauses(text: str) -> str:
    """
    Return the claim's own clauses: code spans, quotations and URLs replaced
    by a stand-in, emphasis marks dropped, asides and subordinate clauses cut.
    """
    t = text.strip()
    whole = _WHOLE_QUOTE.match(_EMPHASIS.sub('', t))
    if whole:
        t = whole.group(1)
    t = _CODE_SPAN.sub(_MASK, t)
    t = _QUOTED.sub(lambda m: _MASK.rstrip() + (m.group(1) or m.group(2) or m.group(3) or '') + ' ', t)
    t = _URL.sub(_MASK, t)
    t = _EMPHASIS.sub('', t)
    t = _ASIDE.sub(' ', t)
    t = _SUBORDINATE.sub(' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def detect_polarity(text: str) -> str:
    """'negative' when an independent clause of the claim is negated, else 'affirmative'."""
    t = _claim_clauses(text)
    if _WITHOUT_PREDICATE.search(t):
        return 'negative'
    t = _NOT_NEGATION.sub(' ', _WITHOUT.sub(' ', t))
    return 'negative' if _NEGATION.search(t) else 'affirmative'


def detect_modality(text: str) -> str:
    """
    'epistemic_hedge', 'deontic_hedge' or 'assertion'.

    Precedence when a claim holds both: epistemic. In "deploys should
    probably wait" the doubt covers the obligation, and reporting a guess as
    a rule is the worse error.
    """
    t = _claim_clauses(text)
    permission = bool(_MAY_CAPS.search(t) or _MAY_PERMISSION.search(t))
    possibility = not permission and bool(_MAY.search(t) or _MAY_INITIAL.search(t))
    if possibility or _EPISTEMIC.search(t):
        return 'epistemic_hedge'
    if permission or _DEONTIC.search(t):
        return 'deontic_hedge'
    return 'assertion'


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

    Does NOT count bare noun phrases like "Configuration" or "Name".
    """
    if not text or not text.strip():
        return False

    # Strip surrounding ** if present (from bold markdown)
    cleaned = text.strip()
    if cleaned.startswith('**') and cleaned.endswith('**'):
        cleaned = cleaned[2:-2].strip()

    if not cleaned:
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


def _is_summary(attr_text: str, child_text: str) -> bool:
    """
    Determine if a child's text is a near-verbatim restatement of the attribute.
    A child is "summary" (excluded from emission) if it merely restates the parent
    almost verbatim — use word overlap heuristic.

    Returns True if >80% of words in child are present in attribute.
    """
    if not attr_text or not child_text:
        return False

    # Normalize both texts
    attr_words = set(w.lower().rstrip('.,;:!?') for w in attr_text.split())
    child_words = [w.lower().rstrip('.,;:!?') for w in child_text.split()]

    if not child_words:
        return False

    # Count how many child words appear in attribute
    overlap = sum(1 for w in child_words if w in attr_words)
    overlap_ratio = overlap / len(child_words)

    return overlap_ratio >= 0.8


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


def _build_parent_id(depth: int, line_index: int) -> str:
    """
    Generate a stable parent_id for a node.
    Uses depth and line index to create a stable identifier.
    """
    return f"node_{depth}_{line_index}"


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
    # Extract and parse the outline
    outline_lines, is_block_mode = extract_outline_from_text(outline_text)
    if not outline_lines:
        return ""

    # Parse each line into (depth, family, text)
    parsed = []
    for i, line in enumerate(outline_lines):
        depth, family, text = parse_line(line, unit=2)
        parsed.append((i, depth, family, text, line))

    # Build parent index: map each line to its parent's index
    parent_index = {}
    for i, (line_idx, depth, family, text, line) in enumerate(parsed):
        if depth == 0:
            parent_index[i] = None
        else:
            # Find nearest ancestor with depth < current depth
            parent = None
            for j in range(i - 1, -1, -1):
                _, p_depth, _, _, _ = parsed[j]
                if p_depth < depth:
                    parent = j
                    break
            parent_index[i] = parent

    # Emit claims
    records = []
    output = StringIO()

    for i, (line_idx, depth, family, text, original_line) in enumerate(parsed):
        # Calculate character offset in original text
        # Note: this is a simplified approximation; exact offsets would need more tracking
        char_offset = outline_text.find(text)
        if char_offset < 0:
            char_offset = 0

        # Determine parent_id
        parent_i = parent_index[i]
        if parent_i is not None:
            parent_depth = parsed[parent_i][1]
            parent_family = parsed[parent_i][2]
            parent_id = _build_parent_id(parent_depth, parent_i)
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
            # Attribute nodes emit only if:
            # 1. Own text contains a verb/predicate, OR
            # 2. Has a non-summary ↪ child

            # Check for verb in own text
            if _has_verb_predicate(text):
                should_emit = True
                claim_text = text
            else:
                # Check for non-summary arrow child
                # A child is the next line at greater depth whose parent is this line
                child_text = None
                for j in range(i + 1, len(parsed)):
                    child_line_idx, child_depth, child_family, child_text_raw, _ = parsed[j]
                    if child_depth <= depth:
                        # No more children
                        break
                    if child_depth == depth + 1 and child_family == 'arrow':
                        # This is a direct child
                        # Check if it's non-summary
                        if not _is_summary(text, child_text_raw):
                            should_emit = True
                            claim_text = child_text_raw
                            break

        # Build and validate record
        if should_emit and claim_text:
            record = {
                'claim': claim_text,
                'modality': detect_modality(claim_text),
                'polarity': detect_polarity(claim_text),
                'source_span': {
                    'start': char_offset,
                    'end': char_offset + len(claim_text),
                    'text': claim_text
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
