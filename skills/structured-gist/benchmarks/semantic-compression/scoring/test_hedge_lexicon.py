#!/usr/bin/env python3
"""
Deterministic pytest tests for scoring/hedge_lexicon.json: the shape the
hedge metrics rely on, and the operator's review decisions of 2026-11-14
(pruned words, deontic split, no duplicates, citations that hold up).
"""
import json
import re
from pathlib import Path

import pytest

LEXICON = json.loads((Path(__file__).parent / "hedge_lexicon.json").read_text(encoding="utf-8"))
CATEGORIES = {name: entry for name, entry in LEXICON.items() if not name.startswith("_")}
NAMES = sorted(CATEGORIES)

# Pruned by the operator: their common sense is not a hedge. Longer phrases
# that contain one ("some of", "questionable") are separate terms and stay.
PRUNED = {"can", "about", "around", "some", "many", "quite", "rather", "question", "doubt"}

# Words that carry both an uncertainty and an obligation sense.
BOTH_AXES = {"may", "should", "shall"}

# DOI -> title, as registered at Crossref on 2026-12-23. A citation joins the
# lexicon only after its DOI is looked up and the pair is added here: the
# earlier draft paired a real DOI with the title of a different work.
CHECKED_SOURCES = {
    "10.1075/pbns.54": "Hedging in Scientific Research Articles",
    "10.1007/BF00262952": "Hedges: A study in meaning criteria and the logic of fuzzy concepts",
    "10.1016/0889-4906(94)90013-2":
        "Hedges and textual communicative function in medical English written discourse",
    "10.1186/1471-2105-9-S11-S9":
        "The BioScope corpus: biomedical texts annotated for uncertainty, negation and their scopes",
    "10.1186/1471-2105-9-S11-S10":
        "Recognizing speculative language in biomedical research articles: "
        "a linguistically motivated perspective",
    "10.1017/CBO9781139167178": "Mood and Modality",
    "10.17487/RFC2119": "Key words for use in RFCs to Indicate Requirement Levels",
}

SOURCE_RE = re.compile(r"^\S.*? \(\d{4}\)\. (?P<title>.+) https://doi\.org/(?P<doi>10\.\S+)$")


def _sources(citation):
    """Split a citation into its sources. Each source ends with its DOI link."""
    return re.split(r"(?<=\S); (?=[A-Z][^;]*\(\d{4}\)\. )", citation)


def test_status_is_draft_or_reviewed():
    assert LEXICON["_status"].startswith(("DRAFT", "REVIEWED"))


@pytest.mark.parametrize("name", NAMES)
def test_category_shape(name):
    entry = CATEGORIES[name]
    assert set(entry) == {"axis", "citation", "description", "terms"}
    assert entry["axis"] in {"epistemic", "deontic"}
    assert entry["description"].strip()
    assert entry["terms"]


@pytest.mark.parametrize("name", NAMES)
def test_terms_are_trimmed_and_unique(name):
    terms = CATEGORIES[name]["terms"]
    assert all(isinstance(t, str) and t and t == " ".join(t.split()) for t in terms)
    folded = [t.casefold() for t in terms]
    assert sorted(folded) == sorted(set(folded))


@pytest.mark.parametrize("name", NAMES)
def test_pruned_words_are_absent(name):
    assert not PRUNED & {t.casefold() for t in CATEGORIES[name]["terms"]}


def test_deontic_axis_holds_only_the_operator_list():
    deontic = {n: e["terms"] for n, e in CATEGORIES.items() if e["axis"] == "deontic"}
    assert deontic == {
        "deontic_modals": ["must", "shall", "should", "may", "required", "optional"]
    }


def test_a_term_repeats_only_across_axes():
    """Two categories on one axis sharing a term would count one hedge twice."""
    owners = {}
    for name, entry in CATEGORIES.items():
        for term in entry["terms"]:
            owners.setdefault(term.casefold(), []).append(entry["axis"])
    repeated = {term: axes for term, axes in owners.items() if len(axes) > 1}
    assert set(repeated) == BOTH_AXES
    assert all(sorted(axes) == ["deontic", "epistemic"] for axes in repeated.values())


@pytest.mark.parametrize("name", NAMES)
def test_citations_are_checked_sources(name):
    for source in _sources(CATEGORIES[name]["citation"]):
        match = SOURCE_RE.match(source)
        assert match, f"not 'Author (year). Title. ... https://doi.org/...': {source}"
        assert match["doi"] in CHECKED_SOURCES, f"DOI not checked: {match['doi']}"
        assert match["title"].startswith(CHECKED_SOURCES[match["doi"]])
