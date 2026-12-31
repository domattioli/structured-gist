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
    from .lint_outline import parse_line, extract_outline_from_text, lint_text, \
        outline_source_rows, code_leaf_rows
except ImportError:
    # Script or flat import: add parent directory to path for lint_outline import
    sys.path.insert(0, str(Path(__file__).parent.parent / 'tests'))

    from lint_outline import parse_line, extract_outline_from_text, lint_text, \
        outline_source_rows, code_leaf_rows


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
# word or "that" that opens the claim is its subject ("which name wins is not
# settled", "that is not needed").
_SUBORDINATE = re.compile(
    r'(?!^(?:whether|where|why|how|who|whose|which|that)\b)' + _W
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
    r'|unclear|suggests)' + _E,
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

    # Preset branch names (SKILL.md) that hold a word from the verb list
    preset_labels = {'needs operator', 'open questions'}
    if len(cleaned.split()) < 2 or cleaned.lower() in preset_labels:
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
    return _schema_errors(record, _SCHEMA, 'record')


_JSON_TYPES = {'object': dict, 'string': str, 'integer': int}


def _schema_errors(value: Any, schema: Dict[str, Any], path: str) -> List[str]:
    """
    Check a value against the JSON Schema keywords claim_list.schema.json
    uses: type, enum, minimum, required, additionalProperties, properties.
    """
    expected = schema['type']
    # bool is an int in Python, not in JSON.
    if not isinstance(value, _JSON_TYPES[expected]) or isinstance(value, bool):
        return [f"{path} must be {expected}, got {type(value).__name__}"]

    errors = []
    if 'enum' in schema and value not in schema['enum']:
        errors.append(f"{path} must be one of {schema['enum']}, got {value!r}")
    if 'minimum' in schema and value < schema['minimum']:
        errors.append(f"{path} must be >= {schema['minimum']}, got {value}")
    if expected == 'object':
        properties = schema['properties']
        errors += [f"{path} is missing key '{key}'" for key in schema['required'] if key not in value]
        if not schema['additionalProperties']:
            errors += [f"{path} has unexpected key '{key}'" for key in value if key not in properties]
        for key, sub_schema in properties.items():
            if key in value:
                errors += _schema_errors(value[key], sub_schema, f"{path}.{key}")
    return errors


def _build_parent_id(depth: int, node_index: int) -> str:
    """
    Generate a stable parent_id for a node.
    Uses depth and node index, so re-wrapping a line does not change it.
    """
    return f"node_{depth}_{node_index}"


# An unfenced line that starts a new Markdown block never continues a node.
_BLOCK_START = re.compile(
    r'\s*(?:#{1,6}\s|```|~~~|[|>]'
    r'|[*+]\s|\d{1,9}[.)]\s'                   # list items that are not outline markers
    r'|(?:-[ \t]*){3,}$|(?:\*[ \t]*){3,}$|(?:_[ \t]*){3,}$)'  # thematic breaks
)


def _parse_nodes(outline_text: str) -> List[Tuple[int, str, str, int, int]]:
    """
    Parse an outline into (depth, family, text, start, end) nodes, where
    outline_text[start:end] is the node text in the source.

    The steps match lint_outline: fenced code inside the outline holds no
    nodes, a line without a marker continues the node
    above it, and the indent unit is read from the outline (4 spaces in block
    mode, 2 in inline). In an unfenced text a markerless line continues a node
    only when it directly follows it, so prose around the outline stays out.
    """
    lines, is_block_mode = extract_outline_from_text(outline_text)
    merged = []  # [line, start, end]
    node_open = False
    rows, _ = outline_source_rows(outline_text)
    code = code_leaf_rows(lines)
    for i, (line, (offset, source, follows_blank)) in enumerate(zip(lines, rows)):
        if i in code:
            # Fenced code is an intact leaf: no claim, and no text of one
            node_open = False
            continue
        _, family, text = parse_line(line)
        if family != 'unknown':
            # The text ends its line, so its last occurrence there is the node.
            start = offset + source.rfind(text)
            merged.append([line.rstrip(), start, start + len(text)])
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
                'modality': detect_modality(claim_text),
                'polarity': detect_polarity(claim_text),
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


_FALLBACK_VERSION = "0.14.0"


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

    try:
        if args.file is not None:
            # Read from file
            with open(args.file, 'r', encoding='utf-8') as f:
                text = f.read()
        else:
            # Read from stdin, as UTF-8 whatever the locale: in another
            # encoding the outline markers do not parse
            if hasattr(sys.stdin, 'reconfigure'):
                sys.stdin.reconfigure(encoding='utf-8')
            text = sys.stdin.read()

        jsonl = render_claim_list(text)
        print(jsonl, end='')
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
