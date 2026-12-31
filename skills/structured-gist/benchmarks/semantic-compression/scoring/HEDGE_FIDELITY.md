# Hedge fidelity: what is measured, what is only designed

A hedge is a word that limits a claim: "likely", "may", "must". An outline can keep the claim and drop the hedge. The other scorers do not see that loss. This page covers issue 17, parts 2a and 2b, with the operator decisions of 2026-11-14 and the later ones on the word list.

| part | state |
|---|---|
| `hedge_survival_rate` (`hedge_survival.py`) | **Built and tested.** Not wired into `run.py`. No case is scored, because the lexicon is not signed off. |
| Hedge-use classifier (source side) | **Not built.** Design below. |
| `caveat_attach_accuracy` (judge) | **Not built.** Design below. |

Nothing on this page has a published number yet.

## 1. `hedge_survival_rate` (built)

Of the hedges on claims the outline still states, how many are still in the outline?

Two rates, always shown side by side, per axis:

| field | formula | question |
|---|---|---|
| `hedge_survival_rate` | survived / hits on retained claims | Where the claim is still there, is its hedge still there? This is the rate issue 17 defines. |
| `hedge_survival_rate_counting_lost_claims` | survived / (hits on retained claims + `lost_with_claim`) | Of those hedges plus the hedges on omitted claims, how many reached the reader? |

The second rate exists because `skim` loses hedges by dropping the whole claim (issue comment of 2026-09-19), and the first rate cannot see that. In `registrar-hedge`, `opus-v0.5.0b1`, `skim`, every claim with an epistemic hedge is omitted: the first rate has nothing to count, the second counts the loss. Never quote one without the other.

### Rules

- **Finding a hedge.** Whole words from `hedge_lexicon.json`, any case, also across a line wrap. "Scan" is not "can". "Non-optional" is not "optional". "Might've" is "might". Overlapping terms count once and the longest wins; the shorter ones are kept in `inner_terms`.
- **Not a hedge.** Text in code spans and source code blocks, URLs, paths, `--flags`, and the month May. "May" with one capital is read as the month after a lower-case word, a number or a word like "In", and before a number or another month. "MAY", "may" and a "May" that opens a sentence or stands in a title stay hedges. A code block without an end hides nothing.
- **Binding.** A hit belongs to every gold fact whose `source_quote` covers its position in the source. A hit under two facts counts once and takes the better status. A quote that occurs twice is bound to its first place and listed in `facts_quote_repeated`. A quote that is not in the source is listed in `facts_quote_not_in_source`. A quote that starts inside a long phrase still binds the hit if it holds a whole shorter term of it.
- **Survival.** The same term, or another term of the same category, anywhere in the outline. If neither is there, a shorter term inside the hit counts, but not the other terms of its category: "it seems likely that" shortened to "likely" survives, turned into "probably" it does not. `matched_by` says which of the three it was: `same_term`, `same_category` or `inner_term`. `survived_same_term` and `survived_inner_term` count the first and the last.
- **Outline-only words.** "About", "some" and "~" in front of a number keep the hedge of an approximator, and "some" keeps the hedge of a quantifier (`outline_terms` in the lexicon). They are never looked up in a source, where they are too often not a hedge.
- **Obligation and permission.** "Must", "shall", "should" and "required" are one category, "may" and "optional" another. "Must" in the source and "may" in the outline is a loss.
- **Axes.** Epistemic (how sure) and deontic (what is required or allowed) are matched and reported apart. "Should" is on both, so it gives one hit on each. Never add the two.
- **Nothing to count.** A rate with an empty denominator is `null`, not 0 and not 1.
- **Bad input.** Duplicate fact ids, an unknown or missing status, a level without `facts`, or verdicts that are not an object: the file is named, that entry gets `status: error`, the other cases are still scored, `--out` writes nothing and the exit code is 1. A verdict for an id that is not in `gold.json` is listed in `verdicts_without_fact`.

### What each claim status does

| status of the claim | effect on `hedge_survival_rate` |
|---|---|
| `retained` | in the rate |
| `partial`, `mutated` | not in the rate; own counts in `by_claim_status` |
| `omitted` | not in the rate; counted in `lost_with_claim`, which is in the second rate |
| no verdict | not in the rate; counted in `unjudged` |
| no gold fact covers the hit | not in the rate; counted in `unbound` |

`partial` and `mutated` are in neither rate. `partial` stays out because the issue counts retained facts only. This has a cost: a judge may mark a fact `partial` or `mutated` *because* its hedge is gone, and that loss is then not in the rate. Always read the `partial` and `mutated` counts next to it.

`lost_with_claim_check` is the part of `lost_with_claim` where the omitted fact qualifies (`attaches_to`) a claim that is still retained. Read those by hand.

### Known limits

- The search covers the whole outline. One "may" can carry every "may" in the source, and a hedge that moved to another claim still survives. Part 3 is for that.
- Inflected forms are not matched. "The likeliest" does not count for "likely", in the source or in the outline. A recorded case has this: `registrar-hedge`, `opus-v0.4.12`, `deep` keeps the hedge as "the likeliest" and the scorer does not find it.
- An inner term can lose a negation: "may not be valid" turned into "may be valid" counts as survived, with `matched_by: inner_term`.
- Inside the obligation category the fallback accepts "should" for "must", which weakens the rule. `survived_same_term` counts exact terms only and shows the gap.
- The deontic axis does not read negation. "Not required" turned into "optional" counts as a loss, although the rule is the same.
- "About" and "some" count in an outline whatever they mean there: "notes about caching" keeps the hedge of "approximately 140".
- Only lexicon words count.
- The scorer cannot tell a hedge from another use of the word ("faster than it could drain"). Part 2 is for that.
- `deontic-modality` has no renderings or verdicts yet, so it gets no score.

Every hit is listed in the output with its term, category, axis, fact ids, claim status, result, and the text around it on both sides.

### Lexicon gate

The scorer refuses (exit code 2) unless `_status` in `hedge_lexicon.json` has one of these forms:

- `REVIEWED`
- `REVIEWED YYYY-MM-DD`

The date must exist and must not be in the future. Any other text is refused, so that `REVIEWED 2026-12-23: rejected` cannot pass as a sign-off. Put notes under another key that starts with `_`. `--allow-draft` prints to stdout with a `_DRAFT` marker and cannot write a file. Do not quote draft numbers.

### Wiring it in after the sign-off

In `run_deterministic_lane()`, next to the call to `det_module`:

```python
from scoring import hedge_survival

lexicon = hedge_survival.load_lexicon()   # raises LexiconNotReviewed on a draft
hedge[case_id][tier][level] = hedge_survival.score_case_tier_level(case_dir, tier, level, lexicon)
```

- Do not pass `allow_draft=True` there. If someone does, every entry carries a `_DRAFT` marker.
- A malformed gold or verdict file raises `ValueError` with its path. Let it stop the run, or record it and exit non-zero, as `score_all()` does.
- Show both rates in every table: `axes[axis]["hedge_survival_rate"]` and `axes[axis]["hedge_survival_rate_counting_lost_claims"]`, with `hits` and `lost_with_claim`.
- The fixtures of `test_run.py` and `test_deterministic.py` copy a fixed list of files. Add `hedge_survival.py` and `hedge_lexicon.json` to it, or 16 of their 17 tests fail on the import.
- Write to a new file, `results/hedge_survival.json`. The rate also depends on `judged/<tier>.json`, and `results/deterministic.json` must stay free of verdicts.

## 2. Hedge-use classifier (design, not built)

Purpose: decide once, per lexicon hit in a source, whether the word is a hedge there. The outline side stays deterministic.

Settled by the operator: both axes, uncertainty and obligation words alike; source side only; 3 free models from different vendors through `agents-inc`; 5 replications per hit; run once; the share of "hedge" votes is stored per hit in `gold.json`; shares from 0.4 to 0.6 go to the operator.

- **Unit.** One hit on one axis, named by term, `occurrence` and axis as in the scorer output.
- **Call.** `agents-inc run --model <alias> --effort low --cwd <empty temporary directory>`, prompt on stdin, one hit per call so that votes stay independent. Write the three exact model ids into the run record before the first call.
- **Prompt.** The word is marked in its paragraph:

```text
The word in [[double brackets]] may or may not limit the claim it belongs to.

TEXT:
<paragraph from source.md, with the hit in [[ ]]>

QUESTION (epistemic): Does the marked word show that the writer is unsure, or
states only an estimate? Ability ("it can read files"), a condition, or a plain
quantity is not a hedge.
QUESTION (deontic): Does the marked word say that something is required,
recommended or allowed?
<send only the question for the hit's axis>

Answer with one word: yes or no.
```

- **Parsing.** The reply, without spaces, punctuation and case, must be `yes` or `no`. Anything else is an invalid vote. Ask once more, then store it as invalid. Never guess.
- **Share.** `yes / (yes + no)`. With 15 valid votes, 6 to 9 yes votes go to the operator. Proposed: a hit with fewer than 12 valid votes also goes to the operator.
- **Result.** Above 0.6 the hit is a hedge. Below 0.4 it leaves the metric. In between, the operator's label decides.
- **Storage.** One top-level list in `gold.json`:

```json
"hedge_votes": [
  {"term": "could", "occurrence": 1, "axis": "epistemic",
   "yes": 4, "valid": 15, "hedge_share": 0.2667, "operator_label": null}
]
```

- **Report.** How often all three models agree by majority, and how many hits went to the operator.
- **Cost.** Calls = hits × 3 × 5. The models are free, so the limit is rate limits and time: time the first 10 calls and multiply. Sources go to outside vendors; use only sources that are already public in this repository.
- **Watch out.** `compute_cache_key` hashes the whole `gold.json`. Adding `hedge_votes` makes every cached judged result a miss, so run the classifier before the next judged run.

After the run, `hedge_survival.py` needs one change: skip hits that the votes or the operator call "not a hedge". Order: classifier, operator review, `_status` to `REVIEWED`, then scoring.

## 3. `caveat_attach_accuracy` (design, not built)

Purpose: of the hedges that survived, how many still sit on the right claim?

- **Unit.** One surviving hit on a retained claim, per case, tier and level. A word on both axes at one place is one call. The judge tier is the one issue 17 names.
- **Input.** Source and outline together, never the outline alone. Send the whole outline: picking the "same claim area" by program would already answer the question.

```text
SYSTEM: You are checking whether a hedge in a compressed outline is still
attached to the same claim it limited in the source.

SOURCE EXCERPT:
<paragraph from source.md, with the hedge in [[ ]]>

OUTLINE:
<full rendering>

HEDGE UNDER REVIEW: "<term>" (words of the same kind: <category terms found in the outline>)
CLAIM IT LIMITS IN THE SOURCE: <gold fact text>

QUESTION: In the outline, does this hedge, or a word of the same kind, still
limit the same claim? Answer with exactly one word: correct, incorrect or
ambiguous. Use ambiguous only when the outline can be read both ways.
```

- **Call.** One call per unit, in an empty directory, no tools. `model-effort-sweep/backends.py` already does this and records tokens and cost.
- **Parsing.** Whole words, any case. "Incorrect" contains "correct", so a substring test is wrong. A reply with none of the three words, or with two different ones, gets one retry and is then stored as `unparsed`.
- **Ambiguous.** Not in the rate, always shown next to it. `unparsed` is a separate count, never merged with `ambiguous`.
- **Aggregation.** `correct / (correct + incorrect)`, `null` when nothing was judged. Per axis. To pool cases, add the counts and divide once; do not average rates.
- **Cache key.** `compute_cache_key(case_id, level, rendering, gold, prompt, model_id)` with the full prompt text of that unit and `model_id` as `<exact model id>@<effort>`. `run.py` passes placeholders for both today, so its judged lane cannot serve this yet.
- **Cost estimate.** Build all prompts without sending them. Count them, and take input tokens as characters / 4. Send 5, read the real tokens and cost, scale up, and show the operator that figure before sending the rest. This part is paid.
- **Check the judge.** Before a full run, the operator labels about 20 units by hand and the agreement is reported with the result.
