#!/usr/bin/env python3
"""
Deterministic pytest tests for scoring/hedge_lexicon.json: the shape the
hedge metrics rely on, and the operator's review decisions of 2026-11-14
(pruned words, deontic split, no duplicates, citations that hold up).
"""
import json
from pathlib import Path

import pytest

LEXICON = json.loads((Path(__file__).parent / "hedge_lexicon.json").read_text(encoding="utf-8"))
CATEGORIES = {name: entry for name, entry in LEXICON.items() if not name.startswith("_")}
NAMES = sorted(CATEGORIES)

# Pruned by the operator: their common sense is not a hedge. Longer phrases
# that contain one ("some of", "questionable") are separate terms and stay.
PRUNED = {"can", "about", "around", "some", "many", "quite", "rather", "question", "doubt",
          "fails to", "cannot be"}

# Too common to count in a source, but the operator accepts them in an outline
# as what is left of a hedge: "approximately 140" -> "~140", "some of" -> "some".
OUTLINE_ONLY = {"approximators": ["about", "some", "~"], "quantifier_hedges": ["some"]}

# Words that carry both an uncertainty and an obligation sense.
BOTH_AXES = {"may", "should", "shall"}

# Every cited work, written out in full. DOI, title, authors, year and place
# were looked up on 2026-12-23. Change a line here only after looking the work
# up again: the first draft paired a real DOI with the title of another work.
HYLAND = (
    "Hyland, K. (1998). Hedging in Scientific Research Articles. "
    "John Benjamins Publishing Company. https://doi.org/10.1075/pbns.54")
LAKOFF = (
    "Lakoff, G. (1973). Hedges: A study in meaning criteria and the logic of fuzzy concepts. "
    "Journal of Philosophical Logic, 2(4), 458-508. https://doi.org/10.1007/BF00262952")
SALAGER_MEYER = (
    "Salager-Meyer, F. (1994). Hedges and textual communicative function in medical English "
    "written discourse. English for Specific Purposes, 13(2), 149-170. "
    "https://doi.org/10.1016/0889-4906(94)90013-2")
BIOSCOPE = (
    "Vincze, V., Szarvas, G., Farkas, R., M\u00f3ra, G., & Csirik, J. (2008). The BioScope corpus: "
    "biomedical texts annotated for uncertainty, negation and their scopes. "
    "BMC Bioinformatics, 9(Suppl 11), S9. https://doi.org/10.1186/1471-2105-9-S11-S9")
KILICOGLU_BERGLER = (
    "Kilicoglu, H., & Bergler, S. (2008). Recognizing speculative language in biomedical "
    "research articles: a linguistically motivated perspective. "
    "BMC Bioinformatics, 9(Suppl 11), S10. https://doi.org/10.1186/1471-2105-9-S11-S10")
PALMER = (
    "Palmer, F. R. (2001). Mood and Modality (2nd ed.). Cambridge University Press. "
    "https://doi.org/10.1017/CBO9781139167178")
RFC_2119 = (
    "Bradner, S. (1997). Key words for use in RFCs to Indicate Requirement Levels (RFC 2119). "
    "RFC Editor. https://doi.org/10.17487/RFC2119")

CITATIONS = {
    "modal_verbs": [HYLAND],
    "epistemic_adverbs": [HYLAND, LAKOFF],
    "approximators": [SALAGER_MEYER, LAKOFF],
    "evidential_frames": [BIOSCOPE, PALMER],
    "knowledge_shields": [HYLAND],
    "tentative_language": [SALAGER_MEYER],
    "quantifier_hedges": [SALAGER_MEYER],
    "negation_hedges": [KILICOGLU_BERGLER],
    "deontic_obligation": [PALMER, RFC_2119],
    "deontic_permission": [PALMER, RFC_2119],
}


def test_status_is_draft_or_reviewed():
    assert LEXICON["_status"].startswith(("DRAFT", "REVIEWED"))


@pytest.mark.parametrize("name", NAMES)
def test_category_shape(name):
    entry = CATEGORIES[name]
    assert set(entry) - {"outline_terms"} == {"axis", "citation", "description", "terms"}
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
        "deontic_obligation": ["must", "shall", "should", "required"],
        "deontic_permission": ["may", "optional"],
    }


def test_outline_only_words_are_the_operator_list():
    assert {n: e["outline_terms"] for n, e in CATEGORIES.items() if "outline_terms" in e} == OUTLINE_ONLY


def test_words_the_operator_added_are_present():
    terms = {t for e in CATEGORIES.values() for t in e["terms"]}
    assert {"unconfirmed", "unlikely", "suggests", "appears to", "seems to"} <= terms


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
def test_citation_is_the_checked_one(name):
    assert CATEGORIES[name]["citation"] == "; ".join(CITATIONS[name])
