#!/usr/bin/env python3
"""
hedge_survival_rate -- deterministic, no model calls (issue 17, part 2a, as
changed by the operator comments of 2026-11-14). See HEDGE_FIDELITY.md for
the reasons behind each rule and for the judged metric that is NOT built.

Question answered: when the outline still states a claim, does it still
state a hedge of the same kind?

  1. Find hedge terms in source.md: whole words, any case, across line
     wraps. Longest term wins, so "it seems that" is one hit, not two. Code
     spans, URLs, paths, flags and the month May are not hedges.
  2. Bind each hit to the gold facts whose `source_quote` covers it, by
     position in the source.
  3. Keep the hits whose claim is `retained` in judged/<tier>.json.
  4. A kept hit survives when the same term, or another term of the same
     lexicon category, is anywhere in the outline. A shorter term inside the
     hit counts too: "likely" keeps the hedge of "it seems likely that". Its
     own category does not. A category may list `outline_terms`, words that
     count here but are never looked up in the source: "~140" keeps
     "approximately 140".
  5. rate = survived / kept. No kept hits gives null, never 0 or 1.

`hedge_survival_rate_counting_lost_claims` is the stricter second rate:
survived / (kept + lost_with_claim).

The epistemic axis (how sure) and the deontic axis (must / should / may) are
resolved and reported separately and never summed.

Hits on `partial` and `mutated` claims stay out of the rate and are counted
in `by_claim_status`. Hits whose claim is `omitted` are counted as
`lost_with_claim`: the hedge went away because the whole claim did. If such
a hit sits on a qualifier fact whose `attaches_to` claim is still retained,
it is also counted in `lost_with_claim_check`: read those by hand, because
the hedge may have been dropped from a claim that is still there.

`survived_same_term` counts the survivors that kept the exact term and
`survived_inner_term` those that kept only a part of the phrase. The rest is
the same-category fallback. Obligation and permission are two categories, so
"must" turned into "may" is lost.

The lexicon must be signed off first: `_status` is exactly "REVIEWED" or
"REVIEWED YYYY-MM-DD", with a date that is not in the future. Anything else is
refused; --allow-draft prints a marked draft to stdout and
never writes a file.

A malformed gold or verdict file is named, the other cases are still scored,
--out writes nothing and the exit code is 1.

Usage:
    python3 hedge_survival.py [--case ID] [--out PATH]
    python3 hedge_survival.py --allow-draft [--case ID]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEXICON_PATH = HERE / "hedge_lexicon.json"
TEST_CLASSES = ["regression", "pressure-tests"]
LEVELS = ["skim", "standard", "deep"]

sys.path.insert(0, str(HERE))
from text_norm import normalize  # noqa: E402

AXES = ("epistemic", "deontic")
# Best first. A hit covered by several facts takes the best status among
# them: if any of those facts still stands, the claim still stands.
CLAIM_STATUSES = ("retained", "partial", "mutated", "omitted")
DRAFT_MARKER = "DRAFT LEXICON - sanity check only, not a result, do not publish"
CONTEXT_CHARS = 40
_REVIEWED = re.compile(r"REVIEWED(?: ([0-9]{4}-[0-9]{2}-[0-9]{2}))?")


class LexiconNotReviewed(RuntimeError):
    """The lexicon has no recorded operator sign-off, so nothing is scored."""


# ---------------------------------------------------------------------------
# Lexicon
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Lexicon:
    axes: Dict[str, Dict[str, List[str]]]  # axis -> category -> terms
    status: str
    sha256: str
    # category -> words that count as a survivor but are not looked up in a source
    outline_terms: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def draft(self) -> bool:
        m = _REVIEWED.fullmatch(self.status)
        if m and m.group(1):
            try:
                # One day of slack: the operator may be ahead of this machine's clock.
                return date.fromisoformat(m.group(1)) > date.today() + timedelta(days=1)
            except ValueError:
                return True
        return m is None


def _terms(category: str, entry: dict, key: str) -> List[str]:
    terms = entry.get(key)
    if not isinstance(terms, list) or not terms or not all(isinstance(t, str) for t in terms):
        raise ValueError(f"lexicon category {category!r}: {key} is not a list of words")
    terms = list(dict.fromkeys(normalize(t) for t in terms))
    if not all(terms):
        raise ValueError(f"lexicon category {category!r}: empty term")
    return terms


def load_lexicon(path: Path = LEXICON_PATH, allow_draft: bool = False) -> Lexicon:
    """Read and check the lexicon. Raises LexiconNotReviewed unless `_status`
    has one of the signed-off forms (see module docstring) or the caller
    explicitly allows a draft, and ValueError on a malformed file."""
    raw = Path(path).read_bytes()
    try:
        return _parse_lexicon(path, raw, allow_draft)
    except ValueError as e:  # includes JSON and UTF-8 decoding errors
        raise ValueError(f"{path}: {e}") from e


def _parse_lexicon(path: Path, raw: bytes, allow_draft: bool) -> Lexicon:
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("top level is not an object")
    outline_terms: Dict[str, List[str]] = {}
    axes: Dict[str, Dict[str, List[str]]] = {axis: {} for axis in AXES}
    for category, entry in data.items():
        if category.startswith("_"):
            continue
        if not isinstance(entry, dict):
            raise ValueError(f"lexicon category {category!r}: not an object")
        axis = entry.get("axis", "epistemic")
        if axis not in AXES:
            raise ValueError(f"lexicon category {category!r}: unknown axis {axis!r}")
        axes[axis][category] = _terms(category, entry, "terms")
        if "outline_terms" in entry:
            outline_terms[category] = _terms(category, entry, "outline_terms")
    if not any(axes.values()):
        raise ValueError("no hedge category")
    lexicon = Lexicon(axes, str(data.get("_status", "")), hashlib.sha256(raw).hexdigest(), outline_terms)
    if lexicon.draft and not allow_draft:
        raise LexiconNotReviewed(
            f"{path}: _status is {lexicon.status[:40]!r}, not 'REVIEWED' or 'REVIEWED YYYY-MM-DD'. "
            "The operator must sign off the lexicon before it scores a case."
        )
    return lexicon


# ---------------------------------------------------------------------------
# Text preparation
# ---------------------------------------------------------------------------

# A hyphenated word split over two lines ("so-\n    called") is one word.
_HYPHEN_WRAP = re.compile(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)")
# text_norm does not strip _emphasis_, and "_" is a word character.
_UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(_{1,2})(?=[^\W_])([^\n]{0,200}?[^\W_])\1(?!\w)")
_FENCE_OPEN = re.compile(r"[ \t]*(`{3,}(?=[^`]*$)|~{3,})")
_FENCE_CLOSE = re.compile(r"[ \t]*(`{3,}|~{3,})\s*$")
_FENCE_LINE = re.compile(r"^[ \t]*(?:`{3,}|~{3,})[^\n]*$", re.M)
# An outline attribute whose whole content is one code span is a label
# (SKILL.md "Label style"), not code.
_CODE_LABEL = re.compile(r"^([ \t]*[-*][ \t]+)`([^`\n]+)`[ \t]*\r?$", re.M)
# Text that names things instead of saying them. A code span never runs past
# a blank line or into the next list item, so one stray backtick cannot hide
# the rest of the document.
_WORD_START = r"(?<![^\s(\[\"'\u201c\u2018])"
_LITERAL = re.compile(
    r"(?P<tick>`+)(?!`)(?:(?!\r?\n[ \t]*(?:\r?\n|[-*•▸↪→]|\w{1,4}\.[ \t])).)+?(?<!`)(?P=tick)(?!`)"
    r"|https?://\S+"
    r"|" + _WORD_START + r"(?:"
    r"(?:~|\.{1,2})?/[\w.-]\S*"            # /about, ./x, ~/x
    r"|[\w.-]*\.[\w-]+/\S*"               # host.tld/path
    r"|[\w-]+/\S*\.\w+"                   # dir/file.ext
    r"|--[A-Za-z][\w-]*)",                 # --flag
    re.S,
)
# The month (or a name): "May" with one capital, after a lower-case word, a
# number or a word like "In", or before a number or another month. The verb
# has that capital only at the start of a sentence or in a title. At the start
# of a line only a word that leads to a month counts, because a line may also
# start a sentence: "The disk is full\nMay need a restart".
_MONTH_LEAD = (r"in|by|of|since|until|till|before|after|during|from|through|last|next|early|late|every"
               r"|the|this|each|mid|and|or|to|on|for")
_MONTH_MAY = re.compile(
    r"(?P<lead>(?<![\w'\u2019-])(?:"
    r"(?:[a-z]+|(?i:" + _MONTH_LEAD + r"))[ \t]+"
    r"|(?:(?i:" + _MONTH_LEAD + r")|\d+(?:st|nd|rd|th)?)[ \t]*\r?\n[ \t]*"
    r"|(?P<day>\d+(?:st|nd|rd|th)?)[ \t]+))May\b"
    r"|\bMay(?=,?\s+\d|,?\s*(?:(?:and|or|to|through|until|[-\u2013/])\s*)?"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|June?|July?|Aug(?:ust)?"
    r"|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b)"
)
# "Phase 2 May slip": the number belongs to a name before it, and a verb
# follows. "Shipped 4 May" and "On 4 May the build broke" stay the month.
_NUMBERED_NAME = re.compile(r"(?<![\w'\u2019-])(?!(?i:" + _MONTH_LEAD + r")\b)[A-Z]\w*[ \t]+$")
_NOT_A_VERB = re.compile(r"\s*(?:$|[^\sa-z]|(?:and|or|to|for|in|at|on|with|from|until|through|after|before|by"
                         r"|the|a|an|as|when|while|because|but|so|we|it|is|was|release|build|version)\b)")
_MASKABLE = re.compile(r"</?u>|[^\W_]")


def _mask_month(m: "re.Match") -> str:
    if m.group("day") and _NUMBERED_NAME.search(m.string[max(0, m.start() - 40):m.start()]) \
            and not _NOT_A_VERB.match(m.string[m.end():m.end() + 20]):
        return m.group()
    return (m.group("lead") or "") + "000"


def _blank(text: str) -> str:
    """Blank out letters and digits one for one, so that the masked and the
    plain text normalize to the same length and share positions."""
    return _MASKABLE.sub(lambda c: c.group() if len(c.group()) > 1 else "0", text)


def _blank_code_blocks(text: str) -> str:
    """Blank every closed fenced block. An open fence without an end hides
    nothing: one stray fence must not remove the rest of the document."""
    lines = text.split("\n")
    # Longest closing fence of each kind from line i to the end, so that an
    # open fence without an end costs no search.
    longest = [{"`": 0, "~": 0}]
    for line in reversed(lines):
        m = _FENCE_CLOSE.match(line)
        longest.append({k: max(v, len(m[1]) if m and m[1][0] == k else 0) for k, v in longest[-1].items()})
    longest.reverse()
    i = 0
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        i += 1
        if not m or longest[i][m[1][0]] < len(m[1]):
            continue
        lines[i - 1] = _blank(lines[i - 1])
        while not ((c := _FENCE_CLOSE.match(lines[i])) and c[1].startswith(m[1])):
            lines[i] = _blank(lines[i])
            i += 1
        i += 1
    return "\n".join(lines)


@dataclass(frozen=True)
class Prepared:
    plain: str  # normalized text: quotes are located here
    prose: str  # same length, literals blanked out: hedges are looked up here


def _prepare(text: str, is_outline: bool = False) -> Prepared:
    # First, so that "e" + accent is one character before anything is masked.
    text = unicodedata.normalize("NFC", text)
    if is_outline:
        # The outline itself sits in a fence: drop the fence lines only.
        text = _CODE_LABEL.sub(r"\1\2", _FENCE_LINE.sub("", text))
    text = _HYPHEN_WRAP.sub("-", text)
    text = _UNDERSCORE_EMPHASIS.sub(r"\2", text)
    masked = _LITERAL.sub(lambda m: _blank(m.group()), text if is_outline else _blank_code_blocks(text))
    masked = _MONTH_MAY.sub(_mask_month, masked)
    prepared = Prepared(normalize(text), normalize(masked))
    if len(prepared.plain) != len(prepared.prose):
        raise ValueError("cannot tell code from text here: markup is split over a code span or URL")
    return prepared


def _context(text: str, start: int, end: int) -> str:
    return text[max(0, start - CONTEXT_CHARS):end + CONTEXT_CHARS].strip()


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

def _term_pattern(term: str) -> "re.Pattern":
    """Whole-word pattern. "non-optional" is not "optional" and "can't" is
    not "can", but "likely-stale" still says "likely" and "might've" says
    "might". "~" is a hedge only in front of a number."""
    if term == "~":
        return re.compile(r"(?<![\w~])~(?=\s?[$\u20ac\u00a3]?\d)")
    body = re.escape(term).replace(r"\-", "[-\u2010\u2011]")
    return re.compile(r"(?<!\w)(?<!\w[-\u2010\u2011])" + body + r"(?!\w)(?!'(?!ve\b)\w)", re.I)


@dataclass(frozen=True)
class Hit:
    start: int
    end: int
    term: str
    categories: Tuple[str, ...]
    inner: Tuple["Hit", ...] = ()  # shorter hits this one won over


def find_hedges(prose: str, categories: Dict[str, List[str]]) -> List[Hit]:
    """Hedge hits of ONE axis in source order. Overlapping hits count once:
    the longest term wins, then the leftmost. The winner remembers the others
    as `inner`, because the outline may keep only that part of the phrase."""
    owners: Dict[str, List[str]] = {}
    for category, terms in categories.items():
        for term in terms:
            owners.setdefault(term.lower(), []).append(category)
    found = [
        Hit(m.start(), m.end(), term, tuple(cats))
        for term, cats in owners.items()
        for m in _term_pattern(term).finditer(prose)
    ]
    kept: List[Hit] = []
    for hit in sorted(found, key=lambda h: (h.start - h.end, h.start)):
        for i, k in enumerate(kept):
            if hit.start < k.end and k.start < hit.end:
                kept[i] = replace(k, inner=k.inner + (hit,))
                break
        else:
            kept.append(hit)
    return sorted(kept, key=lambda h: h.start)


def locate_quotes(gold: dict, plain: str) -> Tuple[Dict[str, Tuple[int, int]], List[str], List[str]]:
    """Fact id -> [start, end) of its source_quote, plus the ids whose quote
    is not in the source and the ids whose quote occurs more than once. A
    repeated quote is bound to its first occurrence only, as findability.py
    does, so one claim is never counted twice. Case matters: the gold quote
    "MAY" must not land on an ordinary "may"."""
    spans: Dict[str, Tuple[int, int]] = {}
    missing: List[str] = []
    repeated: List[str] = []
    for fact in gold.get("facts", []):
        quote = _prepare(fact.get("source_quote") or "").plain
        found = list(re.finditer(r"(?<!\w)" * quote[:1].isalnum() + re.escape(quote)
                                 + r"(?!\w)" * quote[-1:].isalnum(), plain)) if quote else []
        if not found:
            missing.append(fact["id"])
            continue
        if len(found) > 1:
            repeated.append(fact["id"])
        spans[fact["id"]] = found[0].span()
    return spans, missing, repeated


def _covering_facts(hit: Hit, spans: Dict[str, Tuple[int, int]]) -> List[str]:
    """Facts whose quote holds the whole hit, or a whole inner term of it: a
    quote may start in the middle of "it seems likely that"."""
    return [f for f, (a, b) in spans.items()
            if any(a <= h.start and h.end <= b for h in (hit,) + hit.inner)]


def _find_survivor(hit: Hit, categories: Dict[str, List[str]], outline: Prepared,
                   outline_terms: Dict[str, List[str]]) -> Optional[dict]:
    """What keeps the hedge in the outline: the hit's own term, else another
    term of one of its categories (its outline-only words last), else an inner
    term itself, else None."""
    candidates = [("same_term", hit.term, hit.categories[0])]
    candidates += [("same_category", t.lower(), c) for words in (categories, outline_terms)
                   for c in hit.categories for t in words.get(c, []) if t.lower() != hit.term]
    candidates += [("inner_term", h.term, h.categories[0]) for h in hit.inner]
    for matched_by, term, category in candidates:
        m = _term_pattern(term).search(outline.prose)
        if m:
            return {"matched_by": matched_by, "matched_term": term, "matched_category": category,
                    "matched_context": _context(outline.plain, *m.span())}
    return None


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _check_gold(gold: dict) -> None:
    facts = gold.get("facts") if isinstance(gold, dict) else None
    if not isinstance(facts, list) or not all(
            isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] for f in facts):
        raise ValueError("'facts' is not a list of objects with an id")
    for fact in facts:
        for key in ("source_quote", "attaches_to"):
            if not isinstance(fact.get(key), (str, type(None))):
                raise ValueError(f"fact {fact['id']!r}: {key} is not a string")
    ids = [f["id"] for f in facts]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ValueError(f"duplicate fact ids {duplicates}")


def _check_verdicts(verdicts: Dict[str, dict]) -> None:
    if not isinstance(verdicts, dict):
        raise ValueError("'facts' is not an object of fact id -> verdict")
    for fact_id, verdict in verdicts.items():
        status = verdict.get("status") if isinstance(verdict, dict) else None
        if status not in CLAIM_STATUSES:
            raise ValueError(f"fact {fact_id!r}: status is {status!r}, not one of {CLAIM_STATUSES}")


def _claim_status(fact_ids: List[str], verdicts: Dict[str, dict]) -> str:
    if not fact_ids:
        return "unbound"
    statuses = {verdicts[f]["status"] for f in fact_ids if f in verdicts}
    return next((s for s in CLAIM_STATUSES if s in statuses), "unjudged")


def _rate(survived: int, hits: int) -> Optional[float]:
    return round(survived / hits, 4) if hits else None


def score_hedges(source_text: str, gold: dict, outline_text: str,
                 verdicts: Dict[str, dict], lexicon: Lexicon) -> dict:
    """Score one outline. `verdicts` is judged/<tier>.json[level]["facts"].
    Pure function: reads and writes no file. Raises ValueError on malformed
    gold or verdicts."""
    _check_gold(gold)
    _check_verdicts(verdicts)
    source = _prepare(source_text)
    outline = _prepare(outline_text, is_outline=True)
    spans, missing, repeated = locate_quotes(gold, source.plain)
    attaches_to = {f["id"]: f["attaches_to"] for f in gold.get("facts", []) if f.get("attaches_to")}

    axes: Dict[str, dict] = {}
    details: List[dict] = []
    for axis in AXES:
        categories = lexicon.axes[axis]
        by_status = {s: {"hits": 0, "survived": 0} for s in ("retained", "partial", "mutated")}
        not_scored = {"omitted": 0, "unjudged": 0, "unbound": 0}
        matched_by = {"same_term": 0, "same_category": 0, "inner_term": 0}
        check = 0
        for hit in find_hedges(source.prose, categories):
            fact_ids = _covering_facts(hit, spans)
            status = _claim_status(fact_ids, verdicts)
            attached = {attaches_to[f]: verdicts.get(attaches_to[f], {}).get("status")
                        for f in fact_ids if f in attaches_to}
            survivor = None
            if status in by_status:
                survivor = _find_survivor(hit, categories, outline, lexicon.outline_terms)
                by_status[status]["hits"] += 1
                by_status[status]["survived"] += survivor is not None
                if status == "retained" and survivor:
                    matched_by[survivor["matched_by"]] += 1
            else:
                not_scored[status] += 1
                check += status == "omitted" and "retained" in attached.values()
            details.append({
                "axis": axis,
                "term": hit.term,
                # "likely" number 2 in the source: names this hit for good,
                # whatever other terms the lexicon gains or loses.
                "occurrence": sum(m.start() <= hit.start
                                  for m in _term_pattern(hit.term).finditer(source.prose)),
                "category": hit.categories[0],
                "other_categories": list(hit.categories[1:]),
                "inner_terms": [h.term for h in hit.inner],
                "source_context": _context(source.plain, hit.start, hit.end),
                "fact_ids": fact_ids,
                "claim_status": status,
                "attached_claims": attached,
                # null where the question does not apply: no claim in the
                # outline to hedge, or no verdict to say so.
                "survived": survivor is not None if status in by_status else None,
                **(survivor or dict.fromkeys(
                    ("matched_by", "matched_term", "matched_category", "matched_context"))),
            })
        kept = by_status["retained"]
        axes[axis] = {
            "hedge_survival_rate": _rate(kept["survived"], kept["hits"]),
            "hedge_survival_rate_counting_lost_claims":
                _rate(kept["survived"], kept["hits"] + not_scored["omitted"]),
            "hits": kept["hits"],
            "survived": kept["survived"],
            "survived_same_term": matched_by["same_term"],
            "survived_inner_term": matched_by["inner_term"],
            "lost_with_claim": not_scored["omitted"],
            "lost_with_claim_check": check,
            "by_claim_status": by_status,
            "unjudged": not_scored["unjudged"],
            "unbound": not_scored["unbound"],
        }
    return {
        **({"_DRAFT": DRAFT_MARKER} if lexicon.draft else {}),
        "status": "scored",
        "axes": axes,
        "facts_quote_not_in_source": missing,
        "facts_quote_repeated": repeated,
        "verdicts_without_fact": sorted(set(verdicts) - {f["id"] for f in gold["facts"]}),
        "hits": details,
    }


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise ValueError(f"{path}: {e}") from e


def _read_json(path: Path, check: Callable[[dict], None]) -> dict:
    """Load and check one file; every error names it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        check(data)
    except ValueError as e:  # includes JSON and UTF-8 decoding errors
        raise ValueError(f"{path}: {e}") from e
    return data


def score_case_tier_level(case_dir: Path, tier: str, level: str, lexicon: Lexicon) -> dict:
    """File-reading wrapper for one (case, tier, level). This is the function
    run.py can call after the lexicon is signed off. Raises ValueError, naming
    the file, when gold or verdicts are malformed."""
    rendering = case_dir / "renderings" / tier / f"{level}.md"
    judged = case_dir / "judged" / f"{tier}.json"
    if not rendering.exists():
        return {"status": "missing_rendering"}

    def check_level(data: dict) -> None:
        if not isinstance(data, dict):
            raise ValueError("top level is not an object")
        if data.get(level) is None:
            return
        if not isinstance(data[level], dict) or "facts" not in data[level]:
            raise ValueError(f"level {level!r} has no 'facts'")
        try:
            _check_verdicts(data[level]["facts"])
        except ValueError as e:
            raise ValueError(f"level {level!r}: {e}") from e

    verdicts = _read_json(judged, check_level).get(level) if judged.exists() else None
    if verdicts is None:
        return {"status": "missing_verdicts"}
    source = _read_text(case_dir / "source.md")
    gold = _read_json(case_dir / "gold.json", _check_gold)
    outline = _read_text(rendering)
    try:
        return score_hedges(source, gold, outline, verdicts["facts"], lexicon)
    except ValueError as e:
        raise ValueError(f"{rendering}: {e}") from e


def score_all(lexicon: Lexicon, root: Optional[Path] = None, only_case: Optional[str] = None) -> dict:
    """Every case under regression/ and pressure-tests/ that has renderings.
    A file that cannot be scored gives `status: error` and an entry in the
    top-level `errors`; the rest is scored as usual."""
    results: dict = {"lexicon": {"status": lexicon.status, "sha256": lexicon.sha256}, "cases": {}}
    if lexicon.draft:
        results = {"_DRAFT": DRAFT_MARKER, **results}
    errors: List[str] = []

    def score(case_dir: Path, tier: str, level: str) -> dict:
        try:
            return score_case_tier_level(case_dir, tier, level, lexicon)
        except (OSError, ValueError) as e:
            errors.append(str(e))
            return {"status": "error", "error": str(e)}

    for test_class in TEST_CLASSES:
        for renderings in sorted(((root or ROOT) / test_class).glob("*/renderings")):
            case_dir = renderings.parent
            if only_case and case_dir.name != only_case:
                continue
            results["cases"][case_dir.name] = {
                tier.name: {lv: score(case_dir, tier.name, lv) for lv in LEVELS}
                for tier in sorted(renderings.iterdir()) if tier.is_dir()
            }
    results["errors"] = list(dict.fromkeys(errors))
    return results


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic hedge_survival_rate (no model calls)")
    parser.add_argument("--lexicon", type=Path, default=LEXICON_PATH)
    parser.add_argument("--case", help="score this case only")
    parser.add_argument("--out", type=Path, help="write JSON here instead of stdout (reviewed lexicon only)")
    parser.add_argument("--allow-draft", action="store_true",
                        help="score with an unreviewed lexicon; stdout only, marked as draft")
    args = parser.parse_args(argv)
    try:
        lexicon = load_lexicon(args.lexicon, allow_draft=args.allow_draft)
    except LexiconNotReviewed as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if lexicon.draft and args.out:
        print("REFUSED: draft scores go to stdout only, never to a file", file=sys.stderr)
        return 2
    results = score_all(lexicon, only_case=args.case)
    if args.case and not results["cases"]:
        print(f"no renderings found for case {args.case!r}", file=sys.stderr)
        return 1
    for error in results["errors"]:
        print(f"ERROR: {error}", file=sys.stderr)
    text = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    if args.out and results["errors"]:
        print(f"{args.out} not written: fix the files above first", file=sys.stderr)
    elif args.out:
        try:
            args.out.write_text(text, encoding="utf-8")
        except OSError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        print(f"Wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 1 if results["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
