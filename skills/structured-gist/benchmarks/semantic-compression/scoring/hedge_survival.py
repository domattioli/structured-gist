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
     lexicon category, is anywhere in the outline.
  5. rate = survived / kept. No kept hits gives null, never 0 or 1.

The epistemic axis (how sure) and the deontic axis (must / should / may) are
resolved and reported separately and never summed.

Hits on `partial` and `mutated` claims stay out of the rate and are counted
in `by_claim_status`. Hits whose claim is `omitted` are counted as
`lost_with_claim`: the hedge went away because the whole claim did. If such
a hit sits on a qualifier fact whose `attaches_to` claim is still retained,
it is also counted in `lost_with_claim_check`: read those by hand, because
the hedge may have been dropped from a claim that is still there.

`survived_same_term` counts the survivors that kept the exact term. The gap
to `survived` is the same-category fallback, which on the deontic axis also
accepts "may" for "must".

The lexicon must be signed off first. Without `_status` "REVIEWED..." the
scorer refuses; --allow-draft prints a marked draft to stdout and never
writes a file.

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
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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

    @property
    def draft(self) -> bool:
        return not self.status.startswith("REVIEWED")


def load_lexicon(path: Path = LEXICON_PATH, allow_draft: bool = False) -> Lexicon:
    """Read and check the lexicon. Raises LexiconNotReviewed unless `_status`
    starts with "REVIEWED" or the caller explicitly allows a draft."""
    raw = Path(path).read_bytes()
    data = json.loads(raw.decode("utf-8"))
    axes: Dict[str, Dict[str, List[str]]] = {axis: {} for axis in AXES}
    for category, entry in data.items():
        if category.startswith("_"):
            continue
        axis = entry.get("axis", "epistemic")
        if axis not in AXES:
            raise ValueError(f"lexicon category {category!r}: unknown axis {axis!r}")
        terms = list(dict.fromkeys(normalize(t) for t in entry["terms"]))
        if not all(terms):
            raise ValueError(f"lexicon category {category!r}: empty term")
        axes[axis][category] = terms
    lexicon = Lexicon(axes, str(data.get("_status", "")), hashlib.sha256(raw).hexdigest())
    if lexicon.draft and not allow_draft:
        raise LexiconNotReviewed(
            f"{path}: _status is {lexicon.status[:40]!r}, not REVIEWED. "
            "The operator must sign off the lexicon before it scores a case."
        )
    return lexicon


# ---------------------------------------------------------------------------
# Text preparation
# ---------------------------------------------------------------------------

# A hyphenated word split over two lines ("so-\n    called") is one word.
_HYPHEN_WRAP = re.compile(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)")
# text_norm does not strip _emphasis_, and "_" is a word character.
_UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(_{1,2})(?=[^\W_])([^\n]*?[^\W_])\1(?!\w)")
_FENCE_BLOCK = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*\r?$", re.M | re.S)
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
    r"|--[A-Za-z][\w-]*)"                  # --flag
    r"|\bMay(?=\s+\d)|(?<=\d\s)May\b",    # the month
    re.S,
)
_MASKABLE = re.compile(r"</?u>|[^\W_]")


def _mask(m: "re.Match") -> str:
    """Blank out letters and digits one for one, so that the masked and the
    plain text normalize to the same length and share positions."""
    return _MASKABLE.sub(lambda c: c.group() if len(c.group()) > 1 else "0", m.group())


@dataclass(frozen=True)
class Prepared:
    plain: str  # normalized text: quotes are located here
    prose: str  # same length, literals blanked out: hedges are looked up here


def _prepare(text: str, is_outline: bool = False) -> Prepared:
    if is_outline:
        # The outline itself sits in a fence: drop the fence lines only.
        text = _CODE_LABEL.sub(r"\1\2", _FENCE_LINE.sub("", text))
    text = _HYPHEN_WRAP.sub("-", text)
    text = _UNDERSCORE_EMPHASIS.sub(r"\2", text)
    masked = text if is_outline else _FENCE_BLOCK.sub(_mask, text)
    prepared = Prepared(normalize(text), normalize(_LITERAL.sub(_mask, masked)))
    if len(prepared.plain) != len(prepared.prose):
        raise AssertionError("masking changed the text length; positions no longer match")
    return prepared


def _context(text: str, start: int, end: int) -> str:
    return text[max(0, start - CONTEXT_CHARS):end + CONTEXT_CHARS].strip()


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

def _term_pattern(term: str) -> "re.Pattern":
    """Whole-word pattern. "non-optional" is not "optional" and "can't" is
    not "can", but "likely-stale" still says "likely"."""
    body = re.escape(term).replace(r"\-", "[-\u2010\u2011]")
    return re.compile(r"(?<!\w)(?<!\w[-\u2010\u2011])" + body + r"(?!\w)(?!'\w)", re.I)


@dataclass(frozen=True)
class Hit:
    start: int
    end: int
    term: str
    categories: Tuple[str, ...]


def find_hedges(prose: str, categories: Dict[str, List[str]]) -> List[Hit]:
    """Hedge hits of ONE axis in source order. Overlapping hits count once:
    the longest term wins, then the leftmost."""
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
        if all(hit.end <= k.start or k.end <= hit.start for k in kept):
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


def _find_survivor(hit: Hit, categories: Dict[str, List[str]], outline: Prepared) -> Optional[dict]:
    """The hit's own term in the outline, else the first other term of one of
    its categories, else None."""
    own = {hit.term: hit.categories[0]}
    others = {t.lower(): c for c in hit.categories for t in categories[c] if t.lower() != hit.term}
    for terms in (own, others):
        for term, category in terms.items():
            m = _term_pattern(term).search(outline.prose)
            if m:
                return {"term": term, "category": category, "same_term": terms is own,
                        "context": _context(outline.plain, *m.span())}
    return None


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _claim_status(fact_ids: List[str], verdicts: Dict[str, dict]) -> str:
    if not fact_ids:
        return "unbound"
    statuses = {verdicts[f]["status"] for f in fact_ids if f in verdicts}
    unknown = statuses - set(CLAIM_STATUSES)
    if unknown:
        raise ValueError(f"unknown fact status {sorted(unknown)} for {fact_ids}")
    return next((s for s in CLAIM_STATUSES if s in statuses), "unjudged")


def score_hedges(source_text: str, gold: dict, outline_text: str,
                 verdicts: Dict[str, dict], lexicon: Lexicon) -> dict:
    """Score one outline. `verdicts` is judged/<tier>.json[level]["facts"].
    Pure function: reads and writes no file."""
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
        same_term = check = 0
        for hit in find_hedges(source.prose, categories):
            fact_ids = [f for f, (a, b) in spans.items() if a <= hit.start and hit.end <= b]
            status = _claim_status(fact_ids, verdicts)
            attached = {attaches_to[f]: verdicts.get(attaches_to[f], {}).get("status")
                        for f in fact_ids if f in attaches_to}
            survivor = None
            if status in by_status:
                survivor = _find_survivor(hit, categories, outline)
                by_status[status]["hits"] += 1
                by_status[status]["survived"] += survivor is not None
                same_term += status == "retained" and survivor is not None and survivor["same_term"]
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
                "source_context": _context(source.plain, hit.start, hit.end),
                "fact_ids": fact_ids,
                "claim_status": status,
                "attached_claims": attached,
                # null where the question does not apply: no claim in the
                # outline to hedge, or no verdict to say so.
                "survived": survivor is not None if status in by_status else None,
                "matched_term": survivor["term"] if survivor else None,
                "matched_category": survivor["category"] if survivor else None,
                "matched_context": survivor["context"] if survivor else None,
            })
        kept = by_status["retained"]
        axes[axis] = {
            "hedge_survival_rate": round(kept["survived"] / kept["hits"], 4) if kept["hits"] else None,
            "hits": kept["hits"],
            "survived": kept["survived"],
            "survived_same_term": same_term,
            "lost_with_claim": not_scored["omitted"],
            "lost_with_claim_check": check,
            "by_claim_status": by_status,
            "unjudged": not_scored["unjudged"],
            "unbound": not_scored["unbound"],
        }
    return {
        "status": "scored",
        "axes": axes,
        "facts_quote_not_in_source": missing,
        "facts_quote_repeated": repeated,
        "hits": details,
    }


def score_case_tier_level(case_dir: Path, tier: str, level: str, lexicon: Lexicon) -> dict:
    """File-reading wrapper for one (case, tier, level). This is the function
    run.py can call after the lexicon is signed off."""
    rendering = case_dir / "renderings" / tier / f"{level}.md"
    judged = case_dir / "judged" / f"{tier}.json"
    if not rendering.exists():
        return {"status": "missing_rendering"}
    verdicts = json.loads(judged.read_text(encoding="utf-8")).get(level) if judged.exists() else None
    if verdicts is None:
        return {"status": "missing_verdicts"}
    return score_hedges(
        (case_dir / "source.md").read_text(encoding="utf-8"),
        json.loads((case_dir / "gold.json").read_text(encoding="utf-8")),
        rendering.read_text(encoding="utf-8"),
        verdicts["facts"],
        lexicon,
    )


def score_all(lexicon: Lexicon, root: Path = ROOT, only_case: Optional[str] = None) -> dict:
    """Every case under regression/ and pressure-tests/ that has renderings."""
    results: dict = {"lexicon": {"status": lexicon.status, "sha256": lexicon.sha256}, "cases": {}}
    if lexicon.draft:
        results = {"_DRAFT": DRAFT_MARKER, **results}
    for test_class in TEST_CLASSES:
        for renderings in sorted((root / test_class).glob("*/renderings")):
            case_dir = renderings.parent
            if only_case and case_dir.name != only_case:
                continue
            results["cases"][case_dir.name] = {
                tier.name: {lv: score_case_tier_level(case_dir, tier.name, lv, lexicon) for lv in LEVELS}
                for tier in sorted(renderings.iterdir()) if tier.is_dir()
            }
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
    if lexicon.draft and args.out:
        print("REFUSED: draft scores go to stdout only, never to a file", file=sys.stderr)
        return 2
    results = score_all(lexicon, only_case=args.case)
    if args.case and not results["cases"]:
        print(f"no renderings found for case {args.case!r}", file=sys.stderr)
        return 1
    text = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
