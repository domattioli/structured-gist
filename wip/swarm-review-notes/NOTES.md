# Review notes for the December 2026 swarm branches

Work in progress. This branch holds notes and scratch scripts only. It is not meant to be merged.

The finished work is on `fix/swarm-issue-batch` (`20163e25`): 25 branches, each reviewed by someone other than its author. The 19 branches below are pushed but not merged. Line numbers refer to the commit named with each branch.

## Changes needed

### Hedge survival score, `feat/hedge-survival-rate` (719c155), for issue 17

`scoring/hedge_survival.py`. Nothing below is started.

1. Must fix, :193 and :466. A decomposed accent (`cafe` + U+0301) in a code span or URL raises AssertionError in `_prepare`. `score_all` catches only OSError and ValueError, so the whole run stops. Normalize to NFC before masking and raise ValueError.
2. :284. `inner_term` is looser than issue 17, which allows the same term or the same category only. "It seems likely that the disk failed" survives through an unrelated "Backup probably fine". Choice made: an inner term counts only if that same inner term is in the outline, with its own count. No recorded case changes.
3. :161. The month rule for "May" drops real hedges: "May Mark approve it?", "Phase 2 May slip", "The disk is full\nMay need a restart".
4. :209. `(?!'\w)` drops "might've" in the source, and does not accept it in the outline.
5. :466. A source or rendering that is not UTF-8 gives an error that names no file.
6. Small: `"terms": "may"` is read as three letters (:118). An empty reviewed lexicon exits 0. Broken lexicon JSON and `--out` into a missing directory give tracebacks (:509). `REVIEWED 2026-12-23: rejected` and future dates are accepted (:77).
7. Small: unmatched `_a` or open fences take quadratic time (:138, :139), 80 KB over 12 s.
8. Once wired into `run.py`, 16 of 17 tests in `test_run.py` and `test_deterministic.py` fail, because their fixtures do not copy the new files.

### Dropped-qualifier check, `feat/qualifier-drop-check` (f815a7e), for issue 17

`tests/qualifier_check.py`. Measured on 152 planted drops: 43 caught. On 229 recorded pairs: 5 reports, 4 right and 1 wrong. Nothing below is started.

1. :25 to :28 and :612. The PASS line gives no caveat. State the measured recall (about 28% of planted drops) and that PASS is not proof.
2. :18. "kept" claims too much: 77 of 109 misses were reported as kept.
3. :397 to :401. False report for "Do not restart X unless both are healthy" against "restart X only if both are healthy". Tried: count a negation as kept when its clause has unless/until and the outline has only/once/after/when. False reports 2 to 1 of 15, nothing else moves.
4. :412. A dropped "unless" is missed when the claim has its own "not". Ignore only the claim's own negation (not tried).
5. :271. "No 401 errors" against "401 errors" gives no finding, because "No" plus a digit is read as a number.
6. :274. Quadratic time: 205 KB with 3000 nodes takes 76 s.
7. Ten of 25 mutations survive. Pin at least `_MIN_COVERAGE`, `_SHORT_ECHO` and `_MAX_LABEL`.
8. :456. Tried: `states=bool(stems[i]) and (row[2] != 'attr' or len(stems[i]) >= 3)` raises planted catches from 43 to 53, with the same 5 recorded reports.

The handmade set (38 of 40 caught) was tuned on. Before tuning it was 34 of 40. The file is not in the wheel (`pyproject.toml`).

### Claim list

- `fix/claim-list-qualifiers` (4df9af9). The code is done. Missing: regression tests (262 of 325 cue mutants survive) and README limits: "suggests" and "possible" are not read, "Cache (not warm)" reads affirmative, "merged, not deployed" stays negative, the "may" rule covers persons only. 14 of 6710 recorded claims change.
- `fix/claim-wrapped-lines` (5a645a7). `_BLOCK_START` swallows list items, `---` and `~~~` that follow an unfenced outline. CRLF text through the API leaves `\r` in the claim. The docstrings of T050a-1 and T050a-3 in `test_claim_list.py` state a removed rule.
- `fix/claim-bare-labels` (7095b3e). Approved, but built on `fix/claim-wrapped-lines`, so it waits for it. A one-word statement without a child ("Deprecated") now emits nothing.

## Decision needed first

- `fix/letter-list-roman-clash` (b59d5fa). Approved. A rerun changes published numbers: `reports/comparison-v0.5.0b1`, `ff-release-checklist` direct, composite 0.4970 to 0.7739, direct mean 0.562 to 0.5758; `qasper-09` deep 145 to 136. After a merge, the comment and limit at `MAX_PARTS` in `kg_render.py` are out of date. Missing test: roman items nested under `h.`.
- `fix/drop-dash-tokens` (0eaff1e). Not reviewed. Conflicts with `fix/swarm-issue-batch`. Changes 38 published wording rows.

## Not reviewed

`fix/lint-crlf-and-bom`, `fix/lint-tab-indent`, `fix/lint-code-inside-outline`, `fix/because-between-apostrophes`, `fix/roman-numerals-past-ten`, `fix/fidelity-hedge-silent-pass`, `fix/sweep-stale-verdicts`, `fix/sweep-tiebreak-template`, `fix/sweep-keep-results-without-runs`, `fix/sweep-negative-limit`, `fix/hotpotqa-download-resume`, `fix/derived-gold-case-ids`.

Each passed its own tests. They were never tested merged together. Three of the sweep branches edit the same `score.py`. `fix/roman-numerals-past-ten` moves recorded QMSum lint counts: `qmsum-09` 202 to 214, `qmsum-10` and `qmsum-11` 262 to 263.

## Not started

- A test that pins the order of parts and explanations in the knowledge-graph renderer. `reference/kg-mode.md:31` should say that `rank` is a number.
- `smoke.sh` should also require `total_records > 0`: a renderer that returns nothing still passes.
- The linter reports false R1 and R2 on an indented outer fence, and PASS on a file with no outline.

## Already out of date before this work

- `qmsum/deterministic_scores.json`: `qmsum-09` deep says 201, the linter gives 202. `qmsum-12` deep says 208, the linter gives 210.
- The recorded findability and wording tables lack 18 case and tier entries.

## Before the next release

`tools/` on `fix/swarm-issue-batch` refuses a Zenodo deposit unless the record search returns an empty page after the last result. That was tested with fakes only. Confirm it with one read-only request.

## Scripts

`scripts/` holds the probes, mutation runs and labelled pairs behind these findings, one folder per role. They are unedited scratch files with fixed paths to this container, so they need a path change to run. Three are old drafts of code that is now on a branch: `claims/b_draft.py`, `claims/qr/t.py` and `lexicon/m/scoring/hedge_survival.py`. `harness/tn/tn_a.py` and `tn_b.py` are test copies of the text normalizer.
