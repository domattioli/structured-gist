# Hedge fidelity: what is measured, what is only designed

A hedge is a word that limits a claim: "likely", "may", "must". An outline can keep the claim and drop the hedge. The other scorers do not see that loss. This page covers issue 17, parts 2a and 2b, with the operator decisions of 2026-11-14.

| part | state |
|---|---|
| `hedge_survival_rate` (`hedge_survival.py`) | **Built and tested.** Not wired into `run.py`. No case is scored, because the lexicon is not signed off. |
| Hedge-use classifier (source side) | **Not built.** Design below. |
| `caveat_attach_accuracy` (judge) | **Not built.** Design below. |

Nothing on this page has a published number yet.

## 1. `hedge_survival_rate` (built)

Of the hedges on claims the outline still states, how many are still in the outline?

`rate = survived / hits on retained claims`

### Rules

- **Finding a hedge.** Whole words from `hedge_lexicon.json`, any case, also across a line wrap. "Scan" is not "can". "Non-optional" is not "optional". Overlapping terms count once and the longest wins.
- **Not a hedge.** Text in code spans and source code blocks, URLs, paths, `--flags`, and the month May.
- **Binding.** A hit belongs to every gold fact whose `source_quote` covers its position in the source. A hit under two facts counts once and takes the better status. A quote that occurs twice is bound to its first place and listed in `facts_quote_repeated`. A quote that is not in the source is listed in `facts_quote_not_in_source`.
- **Survival.** The same term, or another term of the same category, anywhere in the outline.
- **Axes.** Epistemic (how sure) and deontic (must, should, may) are matched and reported apart. "Should" is on both, so it gives one hit on each. Never add the two.
- **Nothing to count.** The rate is `null`, not 0 and not 1.

### What each claim status does

| status of the claim | effect |
|---|---|
| `retained` | in the rate |
| `partial`, `mutated` | not in the rate; own counts in `by_claim_status` |
| `omitted` | not in the rate; counted in `lost_with_claim` |
| no verdict | not in the rate; counted in `unjudged` |
| no gold fact covers the hit | not in the rate; counted in `unbound` |

`partial` stays out because the issue counts retained facts only. This has a cost: a judge may mark a fact `partial` or `mutated` *because* its hedge is gone, and that loss is then not in the rate. Always read the `partial` and `mutated` counts next to it.

`lost_with_claim` is there because of the 2026-09-19 finding: `skim` loses hedges by dropping the whole claim. A high rate next to a high `lost_with_claim` is not a good result. `lost_with_claim_check` is the part of that count where the omitted fact qualifies (`attaches_to`) a claim that is still retained. Read those by hand.

### Known limits

- The search covers the whole outline. One "may" can carry every "may" in the source, and a hedge that moved to another claim still survives. Part 3 is for that.
- On the deontic axis the category fallback accepts "may" for "must", which changes the rule. `survived_same_term` counts exact terms only and shows the gap.
- Only lexicon words count. A term that was pruned because it is often not a hedge ("about", "some") also stops counting as a survivor, so "some of" shortened to "some" is a loss. `~140` for "approximately 140" is a loss too.
- The scorer cannot tell a hedge from another use of the word ("faster than it could drain"). Part 2 is for that.
- `deontic-modality` has no renderings or verdicts yet, so it gets no score.

Every hit is listed in the output with its term, category, axis, fact ids, claim status, result, and the text around it on both sides.

### Lexicon gate

The scorer refuses (exit code 2) unless `_status` starts with `REVIEWED`. `--allow-draft` prints to stdout with a `_DRAFT` marker and cannot write a file. Do not quote draft numbers.

### Wiring it in after the sign-off

In `run_deterministic_lane()`, next to the call to `det_module`:

```python
from scoring import hedge_survival

lexicon = hedge_survival.load_lexicon()   # raises LexiconNotReviewed on a draft
hedge[case_id][tier][level] = hedge_survival.score_case_tier_level(case_dir, tier, level, lexicon)
```

- Do not pass `allow_draft=True` there.
- Write to a new file, `results/hedge_survival.json`. The rate also depends on `judged/<tier>.json`, and `results/deterministic.json` must stay free of verdicts.

## 2. Hedge-use classifier (design, not built)

Purpose: decide once, per lexicon hit in a source, whether the word is a hedge there. The outline side stays deterministic.

Settled by the operator: source side only; 3 free models from different vendors through `agents-inc`; 5 replications per hit; run once; the share of "hedge" votes is stored per hit in `gold.json`; shares from 0.4 to 0.6 go to the operator.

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
