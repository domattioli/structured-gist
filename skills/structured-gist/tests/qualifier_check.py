#!/usr/bin/env python3
"""
Deterministic qualifier-drop check: source text vs. its rendered outline.

SKILL.md `## Hedge preservation` says a qualifier stays with the claim it
governs. This check finds each critical qualifier in a source text, finds the
outline node that states the same claim, and reports the qualifier when that
node lost it. "Deploys do not run on Friday" rendered as "Deploys run on
Friday" is a drop, even when "not" appears elsewhere in the outline.

Qualifier classes:
  negation      not, n't, never, no, cannot, without, neither, nor
  restriction   only, solely, exclusively
  possibility   may, might
  exception     unless, except, excluding, other than

Outcomes, one per source qualifier:
  kept     an outline node shares the claim's words and a word of the
           qualifier class stands in the node, an ancestor, its attached `↪`
           child or a Certainty branch beside it. That word may belong to
           another claim, so "kept" means "no loss seen", not "correct"
  dropped  an outline node states the claim and the qualifier is gone
  absent   no outline node states the claim (information only)

The check aligns words, it does not understand sentences. It is tuned to stay
silent when unsure, and it misses most losses: see RECALL. A clean result does
not prove that no qualifier was lost. Known limits are pinned in test_qualifier_check.py.

Usage: python3 qualifier_check.py SOURCE OUTLINE [--verbose]
Exit codes: 0 clean, 1 drops found, 2 usage or read error.
Pure Python 3 stdlib, no model, no network, no randomness.
"""

import argparse
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint_outline import _parse_outline  # noqa: E402

KEPT, DROPPED, ABSENT = 'kept', 'dropped', 'absent'

# Qualifiers deleted one at a time from the recorded outlines of this
# repository, and how many of those losses the check reported.
RECALL = (53, 152)


class Finding(NamedTuple):
    outcome: str    # KEPT, DROPPED or ABSENT
    family: str     # qualifier class
    qualifier: str  # the source word(s), lower case
    lineno: int     # source line of the qualifier
    clause: str     # source clause that carries it
    node: str       # outline node that states the claim, '' when absent


# --------------------------------------------------------------------------
# Words
# --------------------------------------------------------------------------

_TRANSLATE = str.maketrans({
    '\u2018': "'", '\u2019': "'", '\u02bc': "'", '\u2032': "'",
    '\u201c': '"', '\u201d': '"',
    '\u00a0': ' ', '\u202f': ' ', '\u2011': '-', '\ufeff': None,
})

# Function words: they carry no claim content, so they never count as overlap.
_STOP = frozenset("""
a about above after again against all already also am an and any are as at be
became become becomes been before being below between both but by can could did
do does doing done down due during each either else etc even ever every few for
from further gets getting go goes going gone got had has have having he her
here hers him his how however i if in into is it its itself just ll many me
more most much my of off on once one onto
or other others our ours out over own per quite rather re really s same she
should since so some still such than that the their theirs them then there
these they thing things this those through thus to too two under until up upon
us ve very via was we well were what when where whether which while who whom
whose why will with within would yes yet you your yours
not never no cannot without neither nor none nothing only solely exclusively
may might unless except excluding
""".split())

_SUFFIXES = ('ations', 'ation', 'ments', 'ment', 'ings', 'ing', 'ness',
             'ions', 'ion', 'ers', 'er', 'edly', 'ed', 'es', 'ly', 's')


def _stem(word: str) -> str:
    """Light suffix stripping, so deploys, deployed and deploying align."""
    w = word[:-2] if word.endswith("'s") else word
    if not w.isalpha() or len(w) < 4:
        return w
    if w.endswith(('ies', 'ied')) and len(w) > 4:
        return w[:-3] + 'y'
    for suffix in _SUFFIXES:
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            if suffix == 's' and w.endswith(('ss', 'us', 'is')):
                continue
            w = w[:-len(suffix)]
            break
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in 'ls':
        w = w[:-1]
    if len(w) > 3 and w.endswith('e'):
        w = w[:-1]
    return w


class _Token(NamedTuple):
    text: str      # lower case word, or the punctuation mark
    raw: str
    kind: str      # 'word', 'code', 'weak' (comma) or 'strong' (clause end)
    pos: int       # character offset in the block
    joined: bool   # part of a hyphenated compound


_TOKEN = re.compile(
    r"(?P<code>`+[^`]+`+)"
    r"|(?P<word>[^\W_]+(?:['._][^\W_]+|_+[^\W_]+)*)"
    r"|(?P<strong>[;|()\[\]\u2013\u2014\u2192]|:(?=\s|$)|--+|(?<=\s)-(?=\s)|[?!]+|\.(?=[\s\"')\]*]|$))"
    r"|(?P<weak>,)"
)
_ABBREVIATIONS = frozenset('e.g i.e eg ie vs cf approx dr mr mrs ms st fig'.split())
_CLOSING_ABBREVIATIONS = frozenset('etc al inc'.split())  # may also end a sentence
_CLAUSE_WORDS = frozenset(
    'but because while whereas although though since so which'.split())


def _normalize(text: str) -> str:
    text = text.replace('\r\n', '\n').replace('\r', '\n').translate(_TRANSLATE)
    return re.sub(r"(?<=[a-z]) n't\b", "n't", text)


def _tokenize(block: str) -> List[_Token]:
    tokens: List[_Token] = []
    for m in _TOKEN.finditer(block):
        kind, raw = m.lastgroup or '', m.group(0)
        if kind == 'code':
            for w in re.finditer(r"[^\W_]+", raw):
                tokens.append(_Token(w.group(0).lower(), w.group(0), 'code',
                                     m.start() + w.start(), False))
            continue
        if raw == '.' and tokens and tokens[-1].kind == 'word':
            word, after = tokens[-1].text, block[m.end():].lstrip()[:1]
            if word == 'no' and after.isdigit():
                tokens.pop()  # "No. 3" is an ordinal, not a negation
                continue
            if word in _ABBREVIATIONS or word in _CLOSING_ABBREVIATIONS and after.islower():
                continue
        joined = bool(re.match(r'\w-$', block[max(0, m.start() - 2):m.start()])
                      or re.match(r'-\w', block[m.end():m.end() + 2]))
        tokens.append(_Token(raw.lower(), raw, kind, m.start(), joined))
    return tokens


def _content(tokens: Sequence[_Token]) -> List[str]:
    """Stems of the content words, in order, without repeats."""
    out: List[str] = []
    for i, t in enumerate(tokens):
        if t.kind not in ('word', 'code') or t.text.endswith("n't"):
            continue
        letter = len(t.raw) == 1 and t.raw.isupper() and t.raw != 'I' and (i or t.raw != 'A')
        if letter:
            stem = t.raw  # "Service A" and "Service B" are not the same service
        elif t.text in _STOP or len(t.text) == 1 and not t.text.isdigit():
            continue
        else:
            stem = _stem(t.text)
        if stem not in out:
            out.append(stem)
    return out


# --------------------------------------------------------------------------
# Source side: clauses and the qualifiers they carry
# --------------------------------------------------------------------------

_ANAPHORS = frozenset('it this that these those they he she'.split())


class _Claim(NamedTuple):
    family: str
    qualifier: str
    lineno: int
    clause: str
    scope: Tuple[str, ...]     # stems the qualifier governs, head first
    subject: Tuple[str, ...]   # stems of what the clause speaks of
    excepted: Tuple[str, ...]  # exception class only: stems of the exception itself
    vague: bool                # a pronoun is the subject, so the claim is not fully known
    context: FrozenSet[str]    # stems of the whole sentence


class _Plain:
    """The source clauses that are free of a qualifier class, looked up by their words."""

    def __init__(self) -> None:
        self._at: Dict[Tuple[str, str], Set[int]] = {}  # (class, stem) -> clause numbers
        self._size = 0

    def add(self, families: Iterable[str], stems: FrozenSet[str]) -> None:
        for family in families:
            for stem in stems:
                self._at.setdefault((family, stem), set()).add(self._size)
        self._size += 1

    def explains(self, family: str, shared: FrozenSet[str], said: FrozenSet[str]) -> bool:
        """True when one clause holds all of the shared words and one more word of the said."""
        found = [self._at.get((family, stem), set()) for stem in shared]
        both = set.intersection(*found) if found else set()
        return any(not both.isdisjoint(self._at.get((family, stem), ())) for stem in said - shared)


class _Source(NamedTuple):
    claims: List[_Claim]
    plain: _Plain


_LIST_PREFIX = re.compile(r'^\s*(?:>\s*)*(?:#{1,6}\s+|[-*+\u2022\u25b8\u21aa]\s+|\d+[.)]\s+)')
_PRONOUNS = frozenset('i we you he she it they one'.split())
_NUMBERS = frozenset('one two three four five six seven eight nine ten half'.split())
_AFTER_ORDINAL = frozenset(('',) + tuple('is was are were has had in on at of and'.split()))
_BEFORE_MIGHT_NOUN = frozenset('the their his her its our full military all with'.split())
_MAX_SCOPE = 6
_MAX_CLAUSE = 200  # words; a longer run is not prose, and the cut keeps the check fast


def _blocks(text: str) -> List[Tuple[int, str]]:
    """Paragraphs, list items, headings and table rows as (first line, text)."""
    text = re.sub(r'<!--.*?-->', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)
    blocks: List[Tuple[int, str]] = []
    fence = ''
    open_block = False
    for lineno, line in enumerate(text.split('\n'), 1):
        mark = re.match(r'^\s*(`{3,}|~{3,})', line)
        if fence:
            if mark and mark.group(1).startswith(fence):
                fence = ''
            continue
        if mark:
            fence = mark.group(1)
            open_block = False
            continue
        if not line.strip():
            open_block = False
            continue
        prefix = _LIST_PREFIX.match(line)
        row = line.lstrip().startswith('|')
        body = ' ' * prefix.end() + line[prefix.end():] if prefix else line
        body = body.replace('**', '  ')
        if open_block and not prefix and not row:
            blocks[-1] = (blocks[-1][0], blocks[-1][1] + '\n' + body)
        else:
            blocks.append((lineno, body))
        open_block = not row and not line.lstrip().startswith('#')
    return blocks


def _sentences(tokens: List[_Token], questions: bool = True) -> List[List[List[_Token]]]:
    """Sentences, each a list of clauses, with or without the questions."""
    sentences: List[List[List[_Token]]] = [[[]]]
    for t in tokens:
        if t.kind == 'strong' and t.text[0] in '.!?':
            if '?' in t.text and not questions:
                sentences.pop()
            sentences.append([[]])
        elif t.kind == 'strong' or (t.kind == 'word' and t.text in _CLAUSE_WORDS):
            sentences[-1].append([])
        else:
            if len(sentences[-1][-1]) >= _MAX_CLAUSE:
                sentences[-1].append([])
            sentences[-1][-1].append(t)
    return [kept for kept in ([c for c in s if c] for s in sentences) if kept]


def _text_at(clause: Sequence[_Token], i: int) -> str:
    return clause[i].text if 0 <= i < len(clause) and clause[i].kind != 'code' else ''


def _is_month(clause: Sequence[_Token], i: int) -> bool:
    """True for "May" the month. "May we ..." and an upper case "MAY" are the modal."""
    if clause[i].raw != 'May':
        return False
    return i > 0 or _text_at(clause, i + 1) not in _PRONOUNS


def _qualifier_at(clause: Sequence[_Token], i: int) -> Optional[Tuple[str, str, int]]:
    """(family, words, index after the qualifier) when one starts at i."""
    t = clause[i]
    if t.kind != 'word' or t.joined:
        return None
    before, after = _text_at(clause, i - 1), _text_at(clause, i + 1)
    if t.text in ('not', 'never', 'no', 'cannot', 'without', 'neither', 'nor') or t.text.endswith("n't"):
        if t.text == 'not' and (after in ('only', 'just', 'merely', 'simply', 'solely', 'exclusively')
                                or before == 'or'):
            return None  # "not only X but Y" affirms X; "whether or not" denies nothing
        if t.text == 'no' and after in ('matter', 'doubt', 'wonder'):
            return None
        if t.text == 'no' and t.raw == 'No' and after[:1].isdigit() and (
                i or _text_at(clause, i + 2) in _AFTER_ORDINAL):
            return None  # "Step No 3" is an ordinal, "No 401 errors" is a negation
        if t.text == 'no' and after == 'longer':
            return 'negation', 'no longer', i + 2
        if any(_text_at(clause, k) == 'yet' for k in range(i + 1, len(clause))):
            return 'negation', t.text + ' ... yet', i + 1
        return 'negation', t.text, i + 1
    if t.text in ('only', 'solely', 'exclusively'):
        if before in ('not', 'if') or before.endswith("n't"):
            return None
        if (after.isdigit() or after in _NUMBERS) and _text_at(clause, i + 2) in ('of', 'percent'):
            return None  # "only two of five", "only 90% of the files": a size, not a restriction
        return 'restriction', t.text, i + 1
    if t.text == 'may':
        if _is_month(clause, i) or after == 'not':
            return None  # "may not" is mostly "must not", and the negation is checked anyway
        return 'possibility', 'may', i + 1
    if t.text == 'might':
        return None if before in _BEFORE_MIGHT_NOUN else ('possibility', 'might', i + 1)
    if t.text in ('unless', 'except', 'excluding'):
        return 'exception', t.text, i + 1
    if t.text == 'other' and after == 'than':
        return 'exception', 'other than', i + 2
    return None


def _forward(clause: Sequence[_Token], start: int) -> List[_Token]:
    """Tokens a qualifier governs: up to a comma, a new qualifier's clause or the clause end."""
    out: List[_Token] = []
    found: Set[str] = set()
    for t in clause[start:]:
        if t.kind == 'weak':
            break
        if t.kind == 'word' and t.text in ('unless', 'except', 'excluding', 'nor'):
            break
        out.append(t)
        found.update(_content(out[-2:]))  # two, so that an opening "A" is still read as one
        if len(found) >= _MAX_SCOPE:
            break
    return out


def _segment_before(clause: Sequence[_Token], i: int) -> Sequence[_Token]:
    """The words from the last useful comma to i: the subject of the qualifier at i."""
    for start in range(i - 1, -1, -1):
        if clause[start].kind == 'weak' and len(_content(clause[start:i])) > 1:
            return clause[start:i]
    return clause[:i]


def _claims_in(clause: List[_Token], previous: List[_Token], block: str,
               first_line: int, context: FrozenSet[str]) -> List[_Claim]:
    claims: List[_Claim] = []
    text = ' '.join(block[clause[0].pos:clause[-1].pos + len(clause[-1].raw)].split())
    for i in range(len(clause)):
        hit = _qualifier_at(clause, i)
        if hit is None:
            continue
        family, words, end = hit
        governed = _forward(clause, end)
        excepted: List[str] = []
        scope = _content(governed)
        subject = _content(_segment_before(clause, i))
        if family == 'exception':
            excepted = scope
            main = _content(clause[:i])
            if not main:
                main = _content(clause[end + len(governed):])  # "Unless X, Y"
            if not main:
                main = _content(previous)                      # "Y (except X)"
            subject, scope = (main[:1], main[1:]) if len(main) > 1 else ([], main)
        elif words == 'neither' and not subject:               # "Neither X nor Y does Z"
            after = [k for k in range(i, len(clause)) if clause[k].text == 'nor']
            shared = _content(clause[after[0]:])[1:] if after else []
            if shared:
                subject, scope = scope, shared
        elif family == 'restriction' and not scope:            # "for admins only"
            keep = min(2, max(1, len(subject) - 1))
            subject, scope = subject[:-keep], subject[-keep:]
        if not scope:
            continue
        claims.append(_Claim(
            family=family,
            qualifier=words,
            lineno=first_line + block.count('\n', 0, clause[i].pos),
            clause=text,
            scope=tuple(scope),
            subject=tuple(w for w in subject if w not in scope),
            excepted=tuple(excepted),
            vague=bool(i) and clause[0].text in _ANAPHORS,
            context=context))
    return claims


def _read_source(source: str) -> _Source:
    """Every critical qualifier in the source, with the claim it governs."""
    claims: List[_Claim] = []
    plain = _Plain()
    for first_line, block in _blocks(_normalize(source)):
        for clauses in _sentences(_tokenize(block), questions=False):  # a question claims nothing
            context = frozenset(_content([t for clause in clauses for t in clause]))
            for c, clause in enumerate(clauses):
                found = _claims_in(clause, clauses[c - 1] if c else [], block, first_line, context)
                claims.extend(found)
                plain.add(set(_CARRIES) - {claim.family for claim in found},
                          frozenset(_content(clause)))
    return _Source(claims, plain)


# --------------------------------------------------------------------------
# Outline side: nodes and the qualifiers around them
# --------------------------------------------------------------------------

class _Node(NamedTuple):
    text: str
    clauses: Tuple[Tuple[str, FrozenSet[str]], ...]  # text and stems of each clause in the node
    above: FrozenSet[str]  # stems of the ancestors
    here: FrozenSet[str]   # stems of the node and its `↪` child
    beside: str            # text outside the node where its qualifier may sit
    below: str             # text of the direct children
    states: bool           # may state a claim: a short `▸` names a property, it claims nothing


# What counts as "the class is still there". Wider than the source classes,
# because a rewrite may say the same thing in other words.
def _any_of(words: str) -> 're.Pattern[str]':
    return re.compile(r"\b(?:" + '|'.join(words.split()).replace('_', ' ') + r")\b")


_CARRIES = {
    'negation': _any_of(
        r"\w+n't not never no none nothing nobody empty cannot without neither nor non zero"
        r" absent absence lack\w* missing fail\w* unable false deny denie[sd] refus\w+ reject\w* avoid\w* prevent\w* block\w*"
        r" forbid\w* prohibit\w* exclud\w+ exclusions? except eliminat\w+ remov\w+ drops? dropped skip\w*"
        r" stops? stopped ruled_out out_of_scope instead rather_than unlike contrast versus vs"
        r" advantages? sidestep\w* solv\w+ resolv\w+ beyond broken unchanged yet pending"),
    'restriction': _any_of(
        r"only solely exclusively exclusive sole just alone merely limit(?:s|ed)? restrict(?:s|ed)?"
        r" single once exactly at_most nothing \w+n't no not never rather_than beyond unless except"),
    'possibility': _any_of(
        r"may might can could would maybe perhaps possibl[ey] possibility potential(?:ly)? likely"
        r" unlikely probabl[ey] plausibl[ey] sometimes risks? optional(?:ly)? allow(?:s|ed)?"
        r" permit(?:s|ted)? suggest\w* seem\w* appear\w* if whether unclear uncertain unconfirmed"
        r" believed expected estimated"),
    'exception': _any_of(
        r"unless except(?:ions?|ing)? exclud\w+ exclusions? exempt\w* other_than if but \w+n't not no only"
        r" without outside besides apart until beyond minus"),
}

# "has not started yet" may become "starts next week".
_PENDING = re.compile(r'\b(?:will|next|later|planned|scheduled|upcoming|until|waiting)\b')


def _plain(tokens: Sequence[_Token]) -> str:
    """Lower case words without the code spans: code names things, it qualifies nothing."""
    return ' '.join(t.text for t in tokens if t.kind != 'code')


def _outlines(text: str) -> List[list]:
    """The parsed rows of every fenced outline, or of the unfenced outline."""
    fence = re.compile(r'^```[^\n]*\n.*?^```', re.M | re.S)
    parsed = [_parse_outline(body) for body in fence.findall(text)]
    if not any(result and result[0] for result in parsed):
        parsed = [_parse_outline(fence.sub('', text))]  # no fence, or only code leaves in fences
    return [result[0] for result in parsed if result]


def _nodes(outline: str) -> List[_Node]:
    nodes: List[_Node] = []
    for rows in _outlines(_normalize(outline)):
        stems = [frozenset(_content(_tokenize(row[3]))) for row in rows]
        parents: List[Optional[int]] = []
        for i, row in enumerate(rows):
            up = i - 1 if i else None  # climb from the row above to the first shallower one
            while up is not None and rows[up][1] >= row[1]:
                up = parents[up]
            parents.append(up)
        certain = {k for k, row in enumerate(rows)
                   if row[2] == 'attr' and row[3].strip('* ').lower() == 'certainty'}
        children: List[List[int]] = [[] for _ in rows]
        for k, up in enumerate(parents):
            if up is not None:
                children[up].append(k)
        for i, row in enumerate(rows):
            chain = [i]
            while parents[chain[-1]] is not None:
                chain.append(parents[chain[-1]])
            hooks = [k for k in children[i] if rows[k][2] == 'arrow']
            certainty = [k for up in chain for k in children[up] if k in certain]
            beside = chain[1:] + hooks + [k for up in certainty for k in children[up]]
            nodes.append(_Node(
                text=row[3],
                clauses=tuple((_plain(c), frozenset(_content(c)))
                              for sentence in _sentences(_tokenize(row[3])) for c in sentence),
                above=frozenset().union(*(stems[k] for k in chain[1:])),
                here=frozenset().union(*(stems[k] for k in [i] + hooks)),
                beside=' | '.join(_plain(_tokenize(rows[k][3])) for k in beside),
                below=' | '.join(_plain(_tokenize(rows[k][3])) for k in children[i]),
                states=bool(stems[i]) and (row[2] != 'attr' or len(stems[i]) >= _MIN_ATTR)))
    return nodes


class _Index:
    """Finds the nodes that share a word with a claim. No other node can score above 0."""

    def __init__(self, nodes: List[_Node]) -> None:
        self.nodes = nodes
        self._at: Dict[str, List[int]] = {}
        for i, node in enumerate(nodes):
            for stem in node.here | node.above:
                self._at.setdefault(stem, []).append(i)

    def near(self, claim: _Claim) -> List[_Node]:
        words = set(claim.scope) | set(claim.subject) | set(claim.excepted)
        if claim.family == 'negation':  # "not available" is also near "unavailable"
            words |= _affixed(claim.scope[0])
        found = {i for word in words for i in self._at.get(word, ())}
        return [self.nodes[i] for i in sorted(found)]


# --------------------------------------------------------------------------
# Alignment and verdict
# --------------------------------------------------------------------------

_NEGATIVE_PREFIXES = ('un', 'in', 'im', 'ir', 'il', 'dis', 'non', 'mis')
_MIN_COVERAGE = 0.66  # share of the claim's words an outline clause must hold
_MIN_ATTR = 3         # a `▸` node with this many content words states a claim
_MIN_KEPT = 0.5       # the same share, looser, for a node that carries the qualifier
# Share of the governed words that must sit in the clause itself.
_MIN_SCOPE = {'negation': 0.5, 'restriction': 0.6, 'possibility': 0.6, 'exception': 0.6}
_MAX_LABEL = 3        # an opening clause this short names the topic of the rest: "X: ..."
_MIN_ECHO = 0.5       # share of the outline clause's words that must come from the source sentence
_SHORT_ECHO = 0.75    # the same for a claim of two words


@lru_cache(maxsize=None)
def _affixed(word: str) -> FrozenSet[str]:
    """The word behind each negative prefix, and the word without one."""
    longer = {p + word for p in _NEGATIVE_PREFIXES if len(word) >= 4}
    shorter = {word[len(p):] for p in _NEGATIVE_PREFIXES
               if word.startswith(p) and len(word) - len(p) >= 4}
    return frozenset(longer | shorter)


def _coverage(claim: _Claim, words: FrozenSet[str]) -> float:
    wanted = set(claim.scope) | set(claim.subject)
    return len(wanted & words) / len(wanted)


_NEGATED = re.compile(r"\b(?:\w+n't|not|never|no|cannot|without|neither|nor)\b")
_CONDITION = re.compile(r'\b(?:unless|until)\b', re.I)
_POSITIVE_CONDITION = re.compile(r'\b(?:only|once|after|when)\b')


def _carries(claim: _Claim, text: str, stems: FrozenSet[str], below: str = '') -> bool:
    """True when the qualifier's class, or an equivalent, is in the text."""
    if claim.family == 'exception' and _NEGATED.search(claim.clause.lower()):
        # "Do not restart unless ...": the claim's own "not" is no sign of the exception.
        text = _NEGATED.sub(' ', text, count=1)
    if _CARRIES[claim.family].search(text):
        return True
    # "do not restart unless both are up" may become "restart only if both are up".
    if (claim.family == 'negation' and _CONDITION.search(claim.clause)
            and _POSITIVE_CONDITION.search(text + ' | ' + below)):
        return True
    if claim.qualifier.endswith('yet') and _PENDING.search(text):
        return True
    return claim.family == 'negation' and bool(_affixed(claim.scope[0]) & stems)


def _keeps(claim: _Claim, node: _Node) -> float:
    """How fully the node speaks of the claim while it carries the qualifier. 0: it does not."""
    here, near = node.here, node.here | node.above
    if not claim.excepted and len(here) > 1 and here.isdisjoint(claim.scope) and (
            claim.family != 'negation' or here.isdisjoint(_affixed(claim.scope[0]))):
        return 0.0  # the common case, settled before the text is put together
    text = ' | '.join([t for t, _ in node.clauses] + [node.beside])
    restated = len(set(claim.excepted) & here)
    if restated and restated >= _MIN_SCOPE['exception'] * len(claim.excepted):
        if restated > 1 or _CARRIES['exception'].search(text) or _CARRIES['negation'].search(text):
            return 1.0  # the exception stands as its own node
    if claim.family == 'negation' and _affixed(claim.scope[0]) & here:
        here, near = here | {claim.scope[0]}, near | {claim.scope[0]}  # "not available": "unavailable"
    # "none" under "Fallback path" speaks of its ancestor; "risk not justified" does not.
    if not set(claim.scope) & here and len(here) > 1:
        return 0.0
    return _coverage(claim, near) if _carries(claim, text, near) else 0.0


def _best(scores: Iterable[float], nodes: Sequence[_Node]) -> Tuple[float, str]:
    """The highest score, and the text of the first node that has it."""
    best, text = 0.0, ''
    for score, node in zip(scores, nodes):
        if score > best:
            best, text = score, node.text
    return best, text


def _speaks(claim: _Claim, stems: FrozenSet[str], above: FrozenSet[str]) -> bool:
    """True when an outline clause under these ancestors is about what the claim says."""
    scope = set(claim.scope)
    wanted = scope | set(claim.subject)
    # The governed words sit in the clause itself, the negated word above all. After "no" and
    # "neither" the first word is the subject, which often moves to an ancestor.
    head_at = stems | above if claim.qualifier in ('no', 'neither', 'nor') else stems
    direct = len(stems & scope) >= _MIN_SCOPE[claim.family] * len(scope) and (
        claim.family in ('restriction', 'exception') or claim.scope[0] in head_at)
    # "X is not the cause" and "not caused by X" may also turn into "X" under "Cause".
    turned = claim.family == 'negation' and not claim.vague and claim.scope[0] in above and any(
        side and side <= stems for side in (set(claim.subject), scope - {claim.scope[0]}))
    if not direct and not turned:
        return False
    short = len(wanted) < 3
    if short and (claim.vague or not claim.subject) and not wanted <= stems:
        return False  # nothing else ties two words to this claim
    return len(stems & claim.context) >= (_SHORT_ECHO if short else _MIN_ECHO) * len(stems)


def _loses(claim: _Claim, node: _Node, plain: _Plain) -> float:
    """How fully one clause of the node states the claim without the qualifier. 0: none does."""
    if not node.states or len(set(claim.scope) | set(claim.subject)) < 2:
        return 0.0
    label = node.clauses[0][1] if len(node.clauses[0][1]) <= _MAX_LABEL else frozenset()
    above = label | node.above
    best = 0.0
    for k, (_, stems) in enumerate(node.clauses):
        if not _speaks(claim, stems, above):
            continue
        # A long node holds many claims, so only the clauses around this one can qualify it.
        around = [text for j, (text, _) in enumerate(node.clauses) if j == 0 or abs(j - k) <= 1]
        if _carries(claim, ' | '.join(around + [node.beside]), node.here | node.above, node.below):
            continue
        # "Service B uses Redis" says nothing about a source line on service A that does not:
        # skip the clause when an unqualified source clause explains all of the match and more.
        said = stems | above
        shared = said & (set(claim.scope) | set(claim.subject))
        if plain.explains(claim.family, shared, said):
            continue
        best = max(best, _coverage(claim, said))
    return best if best >= _MIN_COVERAGE else 0.0


def check_text(source: str, outline: str) -> List[Finding]:
    """One finding per critical qualifier in the source, in source order."""
    index = _Index(_nodes(outline))
    findings: List[Finding] = []
    claims, plain = _read_source(source)
    for claim in claims:
        nodes = index.near(claim)
        lost, lost_node = _best((_loses(claim, node, plain) for node in nodes), nodes)
        kept, kept_node = _best((_keeps(claim, node) for node in nodes), nodes)
        if lost > kept:
            outcome, node = DROPPED, lost_node
        elif kept >= _MIN_KEPT:
            outcome, node = KEPT, kept_node
        else:
            outcome, node = ABSENT, ''
        findings.append(Finding(outcome, claim.family, claim.qualifier, claim.lineno,
                                claim.clause, node))
    return findings


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description='Report critical qualifiers (not, only, may, unless, ...) that an outline dropped')
    parser.add_argument('source', help='Source text file')
    parser.add_argument('outline', help='Outline rendered from the source')
    parser.add_argument('--verbose', action='store_true',
                        help='Also list the kept qualifiers and the claims the outline leaves out')
    args = parser.parse_args(argv)  # exits 2 on a usage error

    texts = []
    for path in (args.source, args.outline):
        try:
            texts.append(Path(path).read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError) as e:
            print(f'structured-gist-qualifiers: cannot read {path}: {e}', file=sys.stderr)
            return 2
    if not texts[0].strip():
        print(f'structured-gist-qualifiers: {args.source} holds no text', file=sys.stderr)
        return 2
    if not _nodes(texts[1]):
        print(f'structured-gist-qualifiers: {args.outline} holds no outline', file=sys.stderr)
        return 2

    findings = check_text(*texts)
    for f in findings:
        if f.outcome == DROPPED or args.verbose:
            print(f' line {f.lineno} [{f.family}] {f.outcome}: "{f.qualifier}" in "{f.clause}"')
            if f.node:
                print(f'   outline: "{f.node}"')
    count = {o: sum(f.outcome == o for f in findings) for o in (KEPT, DROPPED, ABSENT)}
    print(f"structured-gist-qualifiers: {'FAIL' if count[DROPPED] else 'PASS'} "
          f"({count[DROPPED]} dropped, {count[KEPT]} kept, {count[ABSENT]} claims absent)")
    if not count[DROPPED]:
        print(f'  PASS is not proof: in a test this check found {RECALL[0]} of {RECALL[1]} lost qualifiers')
    return 1 if count[DROPPED] else 0


if __name__ == '__main__':
    sys.exit(main())
