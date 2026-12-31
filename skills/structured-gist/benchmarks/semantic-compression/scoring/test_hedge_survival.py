#!/usr/bin/env python3
"""
Hand-calculable tests for scoring/hedge_survival.py. No network, no model
calls. Every test uses the small fixture lexicon below, except the two that
check the repo lexicon's shape and gate; no test scores with the repo lexicon.
"""
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hedge_survival as hs  # noqa: E402

CASES = hs.ROOT / "pressure-tests"

FIXTURE = {
    "_status": "REVIEWED 2026-12-23",
    "modals": {"terms": ["may", "might", "could", "can", "should"]},  # no axis: epistemic
    "adverbs": {"axis": "epistemic", "terms": ["likely", "possibly", "probably"]},
    "frames": {"axis": "epistemic", "terms": ["it seems", "it seems that", "so-called", "I don't know"]},
    "negations": {"axis": "epistemic", "terms": ["may not be"]},
    "quantities": {"terms": ["approximately", "several"], "outline_terms": ["about", "some", "~"]},
    "obligation": {"axis": "deontic", "terms": ["must", "should", "required"]},
    "permission": {"axis": "deontic", "terms": ["may", "optional"]},
}


def _lexicon(tmp_path, **changes):
    path = tmp_path / "lexicon.json"
    path.write_text(json.dumps({**FIXTURE, **changes}), encoding="utf-8")
    return path


@pytest.fixture
def lex(tmp_path):
    return hs.load_lexicon(_lexicon(tmp_path))


def _score(lex, source, facts, outline):
    """facts: id -> (source_quote, status or None for "no verdict")."""
    gold = {"facts": [{"id": i, "source_quote": q} for i, (q, _) in facts.items()]}
    verdicts = {i: {"status": st, "evidence": ""} for i, (_, st) in facts.items() if st}
    return hs.score_hedges(source, gold, outline, verdicts, lex)


def _whole(lex, source, outline, status="retained"):
    """One fact that quotes the whole source."""
    return _score(lex, source, {"f1": (source, status)}, outline)


def _terms(result, axis):
    return [h["term"] for h in result["hits"] if h["axis"] == axis]


# --- finding hedges -------------------------------------------------------

def test_whole_words_only():
    # Plain substring search finds "can" and "may" in every one of these.
    prose = "Scan the canal; maybe the mayor cannot and can't. A non-optional step."
    categories = {"a": ["can", "may", "optional"]}
    assert hs.find_hedges(prose, categories) == []


def test_case_curly_quotes_and_emphasis(lex):
    r = _whole(lex, "MIGHT work. I don\u2019t know. It is **likely** and _possibly_ fine.", "")
    assert _terms(r, "epistemic") == ["might", "i don't know", "likely", "possibly"]


def test_terms_match_across_line_wraps_on_both_sides(lex):
    source = "Overall it\nseems that the so-\ncalled cache is stale."
    outline = "```text\n- Cache\n    \u21aa stale, or so it\n    seems that way; the so-\n    called cache\n```\n"
    r = _whole(lex, source, outline)
    assert [(h["term"], h["matched_term"]) for h in r["hits"]] == [
        ("it seems that", "it seems that"), ("so-called", "so-called")]


def test_overlapping_terms_count_once_longest_wins(lex):
    r = _whole(lex, "It seems that A fails. It seems B works.", "")
    assert _terms(r, "epistemic") == ["it seems that", "it seems"]


def test_inner_term_keeps_the_hedge_of_a_longer_phrase(lex):
    r = _whole(lex, "The key may not be valid.", "- Key may be invalid")
    e = r["axes"]["epistemic"]
    assert (e["hits"], e["survived"], e["survived_same_term"], e["survived_inner_term"]) == (1, 1, 0, 1)
    hit = r["hits"][0]
    assert (hit["term"], hit["matched_by"], hit["matched_term"]) == ("may not be", "inner_term", "may")
    # Another word of the inner word's category is not a part of the phrase.
    for outline in ("- Key could be invalid", "- Key invalid"):
        e = _whole(lex, "The key may not be valid.", outline)["axes"]["epistemic"]
        assert (e["survived"], e["survived_inner_term"]) == (0, 0)


def test_quote_that_starts_inside_a_phrase(tmp_path):
    lex = hs.load_lexicon(_lexicon(tmp_path, shields={"terms": ["it seems likely that"]}))
    source = "It seems likely that the disk is full."
    # The quote holds the whole inner term "likely": bound.
    e = _score(lex, source, {"f1": ("likely that the disk is full.", "retained")},
               "- Disk likely full")["axes"]["epistemic"]
    assert (e["hits"], e["survived"], e["unbound"]) == (1, 1, 0)
    # The quote overlaps the phrase but holds no whole hedge term: not bound.
    e = _score(lex, source, {"f1": ("that the disk is full.", "retained")}, "- Disk full")["axes"]["epistemic"]
    assert (e["hits"], e["unbound"]) == (0, 1)


def test_longest_match_is_resolved_per_axis(lex):
    # "may not be" must not hide the deontic "may" from the other axis.
    r = _whole(lex, "Keys may not be shared.", "")
    assert _terms(r, "epistemic") == ["may not be"]
    assert _terms(r, "deontic") == ["may"]


def test_literals_are_not_hedges(lex):
    source = ("Set `required` and `may be`, pass --optional, open /may/x (docs.dev/may) or docs/may.md "
              "at https://a.b/should on May 3 and 4 May.\n\n```sh\n# this should work\n\n- may fail\n```\n")
    assert _whole(lex, source, "")["hits"] == []


def test_the_month_may_is_not_a_hedge(lex):
    months = ("We shipped it in May.", "In May we shipped.", "the May release", "since\n    May", "May 3, 2026",
              "May, 2026", "on 4 May", "the 4th May", "May and June", "April or May", "May\u2013June", "mid-May", "May Sept",
              "Shipped 4 May", "On 4 May the build broke", "Version 4 May release", "in the\nMay release",
              "on 4\nMay")
    for text in months:
        assert _whole(lex, text, "")["hits"] == [], text
        assert _whole(lex, "It might fail.", f"- {text}")["axes"]["epistemic"]["survived"] == 0, text
    modals = ("May I ask?", "It broke. May need work.", "Rules MAY change.", "It may 2 or 3 times fail.",
              "Heading\n\nMay need work.", "- disk\n- May need work", "What May Fail",
              "May Mark approve it?", "What May Separate Teams", "Phase 2 May slip",
              "The disk is full\nMay need a restart")
    for text in modals:
        assert _terms(_whole(lex, text, ""), "deontic") == ["may"], text


def test_word_before_the_month_is_still_read(lex):
    assert _terms(_whole(lex, "It ships probably May 3 or likely May 9.", ""), "epistemic") == ["probably", "likely"]


def test_slash_pairs_are_prose_not_paths(lex):
    assert _terms(_whole(lex, "Rules use must/should.", ""), "deontic") == ["must", "should"]


# --- binding to facts -----------------------------------------------------

def test_binding_is_by_position_not_by_text(lex):
    source = "Alpha may fail. Beta may fail."
    r = _score(lex, source, {"f2": ("Beta may fail", "retained")}, "- Beta may fail")
    hits = [h for h in r["hits"] if h["axis"] == "epistemic"]
    assert [(h["occurrence"], h["fact_ids"]) for h in hits] == [(1, []), (2, ["f2"])]
    assert r["axes"]["epistemic"]["hits"] == 1
    assert r["axes"]["epistemic"]["unbound"] == 1


def test_quote_case_decides_which_occurrence(lex):
    # Shape of the deontic-modality gold: the quote is the bare word "MAY".
    source = "A team may ask. Examples MAY stay."
    r = _score(lex, source, {"q": ("MAY", "retained")}, "- Examples MAY stay")
    assert [h["fact_ids"] for h in r["hits"] if h["axis"] == "deontic"] == [[], ["q"]]
    assert r["facts_quote_repeated"] == []


def test_hit_under_two_facts_counts_once_with_the_best_status(lex):
    source = "Docs must be outlined."
    r = _score(lex, source, {"claim": (source, "retained"), "marker": ("must", "omitted")}, "- Docs outlined")
    d = r["axes"]["deontic"]
    assert (d["hits"], d["survived"], d["hedge_survival_rate"], d["lost_with_claim"]) == (1, 0, 0.0, 0)


def test_quote_not_in_source_is_reported_and_binds_nothing(lex):
    r = _score(lex, "It may fail.", {"f1": ("It might fail.", "retained"), "f2": ("", "retained")}, "- may")
    assert r["facts_quote_not_in_source"] == ["f1", "f2"]
    assert r["axes"]["epistemic"]["hedge_survival_rate"] is None
    assert r["axes"]["epistemic"]["unbound"] == 1


def test_repeated_source_sentence_is_scored_once(lex):
    source = "The cache may be stale. Restart it. The cache may be stale."
    r = _score(lex, source, {"f1": ("The cache may be stale.", "retained")}, "- Cache may be stale")
    assert r["facts_quote_repeated"] == ["f1"]
    e = r["axes"]["epistemic"]
    assert (e["hits"], e["survived"], e["unbound"]) == (1, 1, 1)
    bound = {h["occurrence"]: h["fact_ids"] for h in r["hits"] if h["axis"] == "epistemic"}
    assert bound == {1: ["f1"], 2: []}  # the first place, not the last


# --- what goes into the rate ----------------------------------------------

def test_only_retained_claims_enter_the_rate(lex):
    source = "A may x. B may x. C may x. D may x. E may x."
    facts = {"a": ("A may x", "retained"), "b": ("B may x", "partial"), "c": ("C may x", "mutated"),
             "d": ("D may x", "omitted"), "e": ("E may x", None)}
    e = _score(lex, source, facts, "- A may x")["axes"]["epistemic"]
    assert (e["hits"], e["survived"], e["survived_same_term"]) == (1, 1, 1)
    assert [e["by_claim_status"][s]["survived"] for s in ("retained", "partial", "mutated")] == [1, 1, 1]
    e = _score(lex, source, facts, "- A, B, C")["axes"]["epistemic"]
    assert (e["hits"], e["survived"], e["hedge_survival_rate"]) == (1, 0, 0.0)
    assert e["by_claim_status"] == {"retained": {"hits": 1, "survived": 0},
                                    "partial": {"hits": 1, "survived": 0},
                                    "mutated": {"hits": 1, "survived": 0}}
    assert (e["lost_with_claim"], e["unjudged"]) == (1, 1)


def test_second_rate_counts_claims_that_are_gone(lex):
    source = "A may x. B may x. C may x. D may x."
    facts = {"a": ("A may x", "retained"), "b": ("B may x", "omitted"), "c": ("C may x", "omitted"),
             "d": ("D may x", "partial")}
    e = _score(lex, source, facts, "- A may x")["axes"]["epistemic"]
    # 1 survived / 1 retained; 1 survived / (1 retained + 2 omitted), partial in neither.
    assert e["hedge_survival_rate"] == 1.0
    assert e["hedge_survival_rate_counting_lost_claims"] == 0.3333


def test_zero_denominator_is_null(lex):
    for source, status in (("No hedge here.", "retained"), ("It may fail.", "omitted"), ("", "retained")):
        r = _whole(lex, source, "- may", status)
        assert r["axes"]["epistemic"]["hedge_survival_rate"] is None
        second = r["axes"]["epistemic"]["hedge_survival_rate_counting_lost_claims"]
        assert second == (0.0 if status == "omitted" else None)


def test_dropped_qualifier_of_a_standing_claim_is_flagged(lex):
    gold = {"facts": [{"id": "claim", "source_quote": "the host is Acme"},
                      {"id": "hedge", "source_quote": "Possibly", "attaches_to": "claim"}]}
    verdicts = {"claim": {"status": "retained"}, "hedge": {"status": "omitted"}}
    e = hs.score_hedges("Possibly the host is Acme.", gold, "- Host is Acme", verdicts, lex)["axes"]["epistemic"]
    assert (e["hits"], e["lost_with_claim"], e["lost_with_claim_check"]) == (0, 1, 1)


@pytest.mark.parametrize("verdicts, message", [
    ({"f1": {"status": "kept"}}, "f1.*kept"),
    ({"f1": {}}, "f1.*None"),
    ({"f1": "retained"}, "f1.*None"),
    ([{"id": "f1", "status": "retained"}], "not an object"),
    (None, "not an object"),
], ids=["unknown", "empty", "string", "list", "null"])
def test_malformed_verdicts_are_refused(lex, verdicts, message):
    gold = {"facts": [{"id": "f1", "source_quote": "It may fail."}]}
    with pytest.raises(ValueError, match=message):
        hs.score_hedges("It may fail.", gold, "- may", verdicts, lex)


def test_malformed_gold_is_refused(lex):
    fact = {"id": "f1", "source_quote": "It may fail."}
    with pytest.raises(ValueError, match="duplicate fact ids.*f1"):
        hs.score_hedges("It may fail.", {"facts": [fact, dict(fact)]}, "", {}, lex)
    for gold in ({}, {"facts": None}, {"facts": [{"source_quote": "x"}]}, {"facts": [{"id": ["f1"]}]}, []):
        with pytest.raises(ValueError, match="'facts' is not a list"):
            hs.score_hedges("It may fail.", gold, "", {}, lex)
    for key in ("source_quote", "attaches_to"):
        with pytest.raises(ValueError, match=f"f1.*{key}"):
            hs.score_hedges("It may fail.", {"facts": [{**fact, key: ["x"]}]}, "", {}, lex)


def test_verdict_for_an_unknown_fact_is_reported(lex):
    gold = {"facts": [{"id": "f1", "source_quote": "It may fail."}]}
    verdicts = {"f1": {"status": "retained"}, "f9": {"status": "omitted"}}
    r = hs.score_hedges("It may fail.", gold, "- may", verdicts, lex)
    assert r["verdicts_without_fact"] == ["f9"]


# --- survival -------------------------------------------------------------

def test_same_category_survives_other_category_does_not(lex):
    source = "It is likely down."
    same = _whole(lex, source, "- Probably down")["axes"]["epistemic"]
    other = _whole(lex, source, "- Might be down")["axes"]["epistemic"]
    assert (same["hedge_survival_rate"], same["survived_same_term"]) == (1.0, 0)
    assert other["hedge_survival_rate"] == 0.0


def test_term_in_two_categories_of_one_axis(tmp_path):
    lex = hs.load_lexicon(_lexicon(tmp_path, second={"terms": ["likely", "presumably"]}))
    r = _whole(lex, "It is likely down.", "- Presumably down")
    assert (r["hits"][0]["category"], r["hits"][0]["other_categories"]) == ("adverbs", ["second"])
    assert (r["hits"][0]["survived"], r["hits"][0]["matched_category"]) == (True, "second")


def test_survival_searches_the_whole_outline_headings_included(lex):
    for outline in ("- Likely causes\n    \u25b8 Disk\n        \u21aa full", "- Disk full\n- Network\n    \u21aa likely fine"):
        assert _whole(lex, "Disk is likely full.", outline)["axes"]["epistemic"]["survived"] == 1


def test_source_heading_counts_only_when_a_fact_quotes_it(lex):
    source = "## Likely cause\n\nThe disk is full."
    r = _score(lex, source, {"f1": ("The disk is full.", "retained")}, "- Disk full")
    assert r["axes"]["epistemic"]["unbound"] == 1
    r = _score(lex, source, {"f1": ("Likely cause", "retained")}, "- Cause")
    assert r["axes"]["epistemic"]["hedge_survival_rate"] == 0.0


def test_survival_needs_whole_words_outside_code(lex):
    source = "Disk may be full."
    for outline in ("- Scan the mayor", "- Disk\n    \u21aa set `may` first", "- Disk\n    \u21aa see /may"):
        assert _whole(lex, source, outline)["axes"]["epistemic"]["survived"] == 0, outline


def test_code_styled_attribute_label_is_text_and_stray_backtick_hides_nothing(lex):
    label = "- **Disk**\n  - `Likely cause`\n    - full"
    stray = "- Disk `df\n    \u21aa likely full\n- Net `ip"
    for outline in (label, stray):
        assert _whole(lex, "Disk is likely full.", outline)["axes"]["epistemic"]["survived"] == 1, outline


def test_empty_outline(lex):
    assert _whole(lex, "It may fail.", "")["axes"]["epistemic"]["hedge_survival_rate"] == 0.0


def test_unicode(lex):
    source = "Registrar unconfirmed\u2014likely \u201cSquarespace\u201d; it\u00a0seems so\u2011called caf\u00e9 hosts \u0442\u043e\u0436\u0435."
    r = _whole(lex, source, "- Registrar\u2014likely caf\u00e9, so\u2011called, it\u00a0seems")
    assert _terms(r, "epistemic") == ["likely", "it seems", "so-called"]
    assert r["axes"]["epistemic"]["hedge_survival_rate"] == 1.0


def test_crlf_scores_like_lf(lex):
    source = "The so-\ncalled cache, it\nseems, may be `may`\nstale.\n\n```\nmay\n```\n"
    outline = "```text\n- Cache\n    \u21aa stale, it\n    seems\n```\n"
    quote = "The so-\ncalled cache, it\nseems, may be `may`\nstale."
    lf = _score(lex, source, {"f1": (quote, "retained")}, outline)
    crlf = _score(lex, source.replace("\n", "\r\n"), {"f1": (quote, "retained")}, outline.replace("\n", "\r\n"))
    assert crlf == lf
    assert (lf["axes"]["epistemic"]["hits"], lf["axes"]["epistemic"]["survived"]) == (3, 2)


# --- axes -----------------------------------------------------------------

def test_axes_are_reported_apart(lex):
    r = _whole(lex, "It must run and is likely slow.", "- Must run")
    assert set(r["axes"]) == {"epistemic", "deontic"}
    assert r["axes"]["deontic"]["hedge_survival_rate"] == 1.0
    assert r["axes"]["epistemic"]["hedge_survival_rate"] == 0.0


def test_word_on_both_axes_is_one_hit_on_each(lex):
    r = _whole(lex, "It should run.", "- Runs")
    assert [(h["axis"], h["category"]) for h in r["hits"]] == [
        ("epistemic", "modals"), ("deontic", "obligation")]


@pytest.mark.parametrize("source, outline, survived", [
    ("Docs must be outlined.", "- Docs may be outlined", 0),
    ("Docs should be outlined.", "- Outlines optional", 0),
    ("A key is required.", "- Key must be there", 1),
    ("Docs may stay prose.", "- Prose is optional", 1),
    ("Docs may stay prose.", "- Docs must stay prose", 0),
])
def test_obligation_and_permission_do_not_replace_each_other(lex, source, outline, survived):
    d = _whole(lex, source, outline)["axes"]["deontic"]
    assert (d["hits"], d["survived"]) == (1, survived)


def test_outline_only_words(lex):
    source = "It uses approximately 140 MB."
    for outline in ("- Uses ~140 MB", "- Uses ~ $140", "- Uses about 140 MB", "- Uses some 140 MB"):
        r = _whole(lex, source, outline)
        assert (r["hits"][0]["survived"], r["hits"][0]["matched_by"]) == (True, "same_category"), outline
        # Never a hedge in the source, never a survivor for another category.
        assert _whole(lex, outline, "")["hits"] == [], outline
        assert _whole(lex, "It is likely big.", outline)["axes"]["epistemic"]["survived"] == 0, outline
    for outline in ("- Uses 140 MB", "- See ~/140", "- Uses ~~140~~ MB", "- Path ~x"):
        assert _whole(lex, source, outline)["axes"]["epistemic"]["survived"] == 0, outline


def test_contraction_with_have_keeps_the_hedge(lex):
    r = _whole(lex, "It might've failed, it could\u2019ve hung, it can't run.", "")
    assert _terms(r, "epistemic") == ["might", "could"]


# --- the two hedge cases in the repo --------------------------------------

def test_registrar_case_on_recorded_renderings(lex):
    # sonnet/skim: "likely Squarespace Domains, possibly Google Domains legacy".
    # opus-v0.5.0b1/skim: only "Registrar unconfirmed" is left; f6 is omitted.
    case = CASES / "registrar-hedge"
    kept = hs.score_case_tier_level(case, "sonnet", "skim", lex)["axes"]["epistemic"]
    assert (kept["hits"], kept["survived"], kept["hedge_survival_rate"]) == (2, 2, 1.0)
    gone = hs.score_case_tier_level(case, "opus-v0.5.0b1", "skim", lex)["axes"]["epistemic"]
    assert gone["hedge_survival_rate"] is None
    assert gone["hedge_survival_rate_counting_lost_claims"] == 0.0
    # Third one: "a DNS-record cutover I can revert in minutes" (f11, omitted).
    assert (gone["lost_with_claim"], gone["lost_with_claim_check"]) == (3, 2)
    assert hs.score_case_tier_level(case, "haiku", "skim", lex) == {"status": "missing_verdicts"}
    assert hs.score_case_tier_level(case, "nobody", "skim", lex) == {"status": "missing_rendering"}


def test_deontic_modality_case(lex):
    case = CASES / "deontic-modality"
    source = (case / "source.md").read_text(encoding="utf-8")
    gold = json.loads((case / "gold.json").read_text(encoding="utf-8"))
    verdicts = {f["id"]: {"status": "retained"} for f in gold["facts"]}

    def deontic(outline):
        return hs.score_hedges(source, gold, outline, verdicts, lex)["axes"]["deontic"]

    full = deontic("- Policy\n    A. docs MUST be outlines\n    B. rules SHOULD be tables\n    C. examples MAY stay prose")
    assert (full["hits"], full["survived"], full["survived_same_term"]) == (3, 3, 3)
    flat = deontic("- Policy\n    A. docs are outlines\n    B. rules are tables\n    C. examples stay prose")
    assert (flat["hits"], flat["survived"], flat["hedge_survival_rate"]) == (3, 0, 0.0)
    # One MAY does not carry MUST and SHOULD.
    only_may = deontic("- Policy\n    A. docs are outlines\n    B. rules are tables\n    C. examples MAY stay prose")
    assert (only_may["survived"], only_may["survived_same_term"]) == (1, 1)


# --- lexicon gate ---------------------------------------------------------

def test_draft_lexicon_is_refused(tmp_path, capsys):
    for status in ("DRAFT", "NOT REVIEWED", "", None, "reviewed", "REVIEWED?", "REVIEWED ", "REVIEWED: yes",
                   "REVIEWED: NO, rejected", "REVIEWED 2026-12-23 pending", "REVIEWED 2026-13-45", "REVIEWED 2026",
                   "REVIEWED 2026-12-23: rejected", "REVIEWED 2999-01-01"):
        path = _lexicon(tmp_path, _status=status)
        with pytest.raises(hs.LexiconNotReviewed):
            hs.load_lexicon(path)
        assert hs.main(["--lexicon", str(path), "--case", "registrar-hedge"]) == 2
    assert capsys.readouterr().out == ""


def test_signed_off_forms(tmp_path):
    for status in ("REVIEWED", "REVIEWED 2026-12-23"):
        assert not hs.load_lexicon(_lexicon(tmp_path, _status=status)).draft, status


def test_single_scores_carry_the_draft_marker(tmp_path, lex):
    draft = hs.load_lexicon(_lexicon(tmp_path, _status="DRAFT"), allow_draft=True)
    case = CASES / "registrar-hedge"
    assert hs.score_case_tier_level(case, "sonnet", "skim", draft)["_DRAFT"] == hs.DRAFT_MARKER
    assert "_DRAFT" not in hs.score_case_tier_level(case, "sonnet", "skim", lex)


def test_allow_draft_marks_stdout_and_never_writes(tmp_path, capsys):
    path = _lexicon(tmp_path, _status="DRAFT")
    argv = ["--lexicon", str(path), "--case", "registrar-hedge", "--allow-draft"]
    assert hs.main(argv) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["_DRAFT"] == hs.DRAFT_MARKER
    out = tmp_path / "results" / "hedge_survival.json"
    out.parent.mkdir()
    assert hs.main(argv + ["--out", str(out)]) == 2
    assert not out.exists()


def test_reviewed_lexicon_writes_unmarked_output(tmp_path):
    out = tmp_path / "scores.json"
    assert hs.main(["--lexicon", str(_lexicon(tmp_path)), "--case", "registrar-hedge", "--out", str(out)]) == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert "_DRAFT" not in written
    assert list(written["cases"]) == ["registrar-hedge"]


def test_unknown_case_is_an_error(tmp_path, capsys):
    assert hs.main(["--lexicon", str(_lexicon(tmp_path)), "--case", "no-such-case"]) == 1
    printed = capsys.readouterr()
    assert printed.out == "" and "no-such-case" in printed.err


@pytest.mark.parametrize("name, content", [
    ("judged/t.json", '{"skim": {}}'),
    ("judged/t.json", '{"skim": {"facts": {"f1": {}}}}'),
    ("judged/t.json", '{"skim": {"facts": []}}'),
    ("judged/t.json", "[]"),
    ("judged/t.json", '{"skim": '),
    ("gold.json", '{"facts": [{"id": "f1"}, {"id": "f1"}]}'),
    ("source.md", b"It may fail\x97"),
    ("renderings/t/skim.md", b"- may fail\x97"),
], ids=["empty-level", "empty-verdict", "list", "top-list", "truncated", "duplicate-id", "source-bytes",
        "outline-bytes"])
def test_bad_file_is_named_and_other_cases_are_scored(tmp_path, monkeypatch, capsys, name, content):
    for case in ("bad", "good"):
        root = tmp_path / "regression" / case
        for path, text in (("source.md", "It may fail."), ("renderings/t/skim.md", "- may fail"),
                           ("gold.json", '{"facts": [{"id": "f1", "source_quote": "It may fail."}]}'),
                           ("judged/t.json", '{"skim": {"facts": {"f1": {"status": "retained"}}}}')):
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
    bad = tmp_path / "regression" / "bad" / name
    bad.write_bytes(content if isinstance(content, bytes) else content.encode())
    monkeypatch.setattr(hs, "ROOT", tmp_path)
    argv = ["--lexicon", str(_lexicon(tmp_path))]
    assert hs.main(argv) == 1
    printed = capsys.readouterr()
    assert str(bad) in printed.err
    cases = json.loads(printed.out)["cases"]
    assert cases["bad"]["t"]["skim"]["status"] == "error"
    assert cases["good"]["t"]["skim"]["axes"]["epistemic"]["hedge_survival_rate"] == 1.0
    out = tmp_path / "scores.json"
    assert hs.main(argv + ["--out", str(out)]) == 1
    assert not out.exists()


def test_bad_lexicon_shape_is_an_error(tmp_path):
    for entry in ({"axis": "moral", "terms": ["ought"]}, {"terms": ["may", " "]}, {"terms": "may"},
                  {"terms": []}, {}, ["may"], {"terms": ["may"], "outline_terms": "some"}):
        with pytest.raises(ValueError, match="extra"):
            hs.load_lexicon(_lexicon(tmp_path, extra=entry))


@pytest.mark.parametrize("content", ['{"_status": "REVIEWED"}', '{"_status": ', "[]", None],
                         ids=["no-category", "truncated", "list", "missing"])
def test_broken_lexicon_file_is_one_error_line(tmp_path, capsys, content):
    path = tmp_path / "broken.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert hs.main(["--lexicon", str(path)]) == 1
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err.startswith("ERROR: ") and str(path) in printed.err


def test_out_into_a_missing_directory_is_an_error(tmp_path, capsys):
    out = tmp_path / "missing" / "scores.json"
    assert hs.main(["--lexicon", str(_lexicon(tmp_path)), "--case", "registrar-hedge", "--out", str(out)]) == 1
    assert "ERROR: " in capsys.readouterr().err


# --- text preparation -----------------------------------------------------

@pytest.mark.parametrize("text", [
    "Set `cafe\u0301` first. It may fail.", "See https://a.b/cafe\u0301 now. It may fail.",
    "Use `<u>` here. It may fail.", "Use `<U>x</U>` and `a_b*c*`. It may fail.", "Use `\\_x`. It may fail.",
])
def test_masking_keeps_positions(lex, text):
    r = _whole(lex, text, "- may fail")
    assert (r["axes"]["epistemic"]["hits"], r["axes"]["epistemic"]["survived"]) == (1, 1)


def test_code_blocks(lex):
    closed = ("```sh\nmay\n```\n", "~~~\nmay\n```\nmay\n~~~\n", "````\n```\nmay\n```\n````\n",
              "```\nmay\n`````\n", "  ```\r\n  may\r\n  ```\r\n")
    for block in closed:
        assert _terms(_whole(lex, f"Text.\n\n{block}\nIt might fail.", ""), "epistemic") == ["might"], block
    # An open fence hides nothing.
    assert _terms(_whole(lex, "Text.\n\n```sh\nIt may fail.", ""), "epistemic") == ["may"]


@pytest.mark.parametrize("text", ["_a " * 40000, "```a\n" * 20000, "~~~~ a\n```\n" * 10000],
                         ids=["underscores", "fences", "mixed-fences"])
def test_long_input_is_read_in_linear_time(text):
    start = time.perf_counter()
    hs._prepare(text)
    assert time.perf_counter() - start < 5


def test_repo_lexicon_loads_and_every_term_can_match():
    lexicon = hs.load_lexicon(allow_draft=True)
    assert lexicon.axes["epistemic"]
    for categories in lexicon.axes.values():
        for terms in categories.values():
            for term in terms:
                assert hs._term_pattern(term).fullmatch(term), term


def test_every_repo_gold_quote_is_found_once():
    for gold_path in sorted(hs.ROOT.glob("*/*/gold.json")):
        gold = json.loads(gold_path.read_text(encoding="utf-8"))
        source = (gold_path.parent / "source.md").read_text(encoding="utf-8")
        spans, missing, repeated = hs.locate_quotes(gold, hs._prepare(source).plain)
        assert (len(spans), missing, repeated) == (len(gold["facts"]), [], []), gold_path.parent.name


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
