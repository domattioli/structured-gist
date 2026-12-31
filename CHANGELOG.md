# Changelog

Release notes for tagged versions. The release workflow publishes the section that matches the tag. The full per-version history, including releases before 0.9.0, is in [skills/structured-gist/CHANGELOG.md](skills/structured-gist/CHANGELOG.md).

## [Unreleased]

## [0.14.0] — 2026-12-31

The skill text and the 16 linter rules are the same as in 0.13.0. The linter now checks outlines that it used to skip, and the claims command reports whether a claim is hedged or negated (#59, #60). A file that passed the linter in 0.13.0 can fail now.

### Added

- Benchmark: `hedge_survival.py` measures how many hedges ("likely", "must") on kept claims are still in the outline (#17). It refuses to score until the operator signs off the word list, so there are no results yet.
- `tests/qualifier_check.py SOURCE OUTLINE` reports a "not", "only", "may" or "unless" that the source has and the outline lost (#17). It compares words and calls no model. It is an aid, not a gate: in a test it found 53 of 152 deleted qualifiers, and a PASS says so. The file is in the repository, not in the Python package.
- `structured-gist-claims` now fills `modality` and `polarity` from the words of the claim. "Deploys must not run on Friday" is a negative `deontic_hedge`. Before, every record said `assertion` and `affirmative`. The rules and their limits are in `render/README.md`.

### Changed

- `structured-gist-lint` reports `NO_OUTLINE` and exits 1 when a file has no outline. It used to print PASS for an empty file, plain prose, or a file whose first code block is not an outline.
- `structured-gist-claims`: the `parent_id` values change once. The number in `node_<depth>_<number>` now counts nodes instead of lines, and the depth follows the outline's own indent. After this change, re-wrapping a line keeps the ID. IDs stored from 0.13.0 or earlier do not match.
- `structured-gist-claims`: one-word labels ("Observed", "Timing") and the branch names "Needs operator" and "Open questions" no longer come out as claims.
- Knowledge graphs: a node can have 26 unordered parts, up from 8, and 39 ordered parts, up from 10.
- Benchmark results are rescored with the current linter and scorers. No model was called and no rendering changed. In the direct-against-graph comparison, the direct composite rises from 0.5620 to 0.5758, because one lettered list is no longer misread; the graph mode still leads with 0.7129 and the recommendation is still "iterate". Five long external outlines have other lint counts (qmsum-09: 201 to 214, qasper-09: 145 to 136). The wording and findability tables now include the v0.10.0 renderings.

### Fixed

- Linter: `I.`, `V.` and `X.` in a lettered list are read as letters when they follow `H.`, `U.` and `W.`. A list with nine or more letters no longer breaks R6.
- `structured-gist-claims`: a claim that wraps over several lines is no longer cut after the first line.
- Linter: outlines that it used to skip or misread are now checked. These are outlines with tab indents, Windows line ends or a byte order mark, outlines in a `~~~` block, and roman enumerators from `XI.` to `XXXIX.`. The claims command reads the same lines as the linter.
- Linter: fenced code inside an outline is a leaf. Its lines are no longer checked as nodes and give no claims.
- Linter: R12 finds "because" between two apostrophes ("the job's late because it's slow").
- Fidelity check: a second copy of the claim without its hedge, a hedge that belongs to another node, and "may not" read as "may" no longer pass. A second declared hedge no longer replaces the first.
- Benchmark scripts: a sweep judges a regenerated outline again, lists new disagreements, keeps recorded results when there are no runs, and refuses a negative `--limit`. An interrupted HotpotQA download resumes correctly, and a gold file must belong to its case.
- Wording benchmark: a dash that stands alone no longer counts as a word.

## [0.13.0] — 2026-12-26

The skill text and the 16 linter rules are the same as in 0.12.0. The experimental knowledge-graph renderer and the benchmark scripts now refuse broken input with a clear error, and the claims command reports an unreadable file in one line (#54).

### Changed

- `structured-gist-claims`: in marker outlines indented by two spaces, an explanation under a bare label gives one record instead of two. The `block` and `responsive` forms already gave one. Every record is checked against the schema, and its source span points at its own node.
- Knowledge graphs: these are now refused: more than 10 ordered or 8 unordered parts under one node, a rank that is not a number, a graph without `source_id`, and text that breaks a linter rule. The error names the rule that failed and, where one node is at fault, that node. `--validate-only` now also renders the graph at all three detail levels (skim, standard, deep), so a graph it accepts also renders.
- Knowledge graphs: a node's explanation now comes before its attributes, so the output order can differ from 0.12.0.

### Fixed

- Knowledge graphs: a line break inside a text no longer starts a new outline line. The result no longer depends on `STRUCTURED_GIST_WIDTH`.
- Benchmark scripts: `run.py` stops on a broken suite or a missing case, `weight_sweep.py` refuses a step that never ends, and the per-mode table of `compare_corpus.py` shows its values. No recorded result changed.
- `validate_plugin.sh` passes when the Claude CLI prints advice and its verdict is a pass.

## [0.12.0] — 2026-12-16

### Added

- Label style for terminal replies in `responsive` mode (#51). Each attribute is one inline-code span that covers the whole item, so a terminal that colours inline code can show the labels in its accent colour. The host theme picks the colour; the skill does not promise one. Tool-posted bodies, committed files, `block` mode and unknown surfaces keep the bold form. The default mode stays `block`.
- Render-mode resolution order in `SKILL.md`: a mode word in the activation, then a mode that an AGENTS.md file pins for the surface, then `block`.
- `Needs operator` attribute for the summary preset, the report preset and free recaps, in every mode. It is the first attribute under its parent concept and lists only the items that the source says the operator must act on, most blocking first.
- Linter: the parser reads a label-style outline as `responsive` and applies the existing rules to each label. No rule is added; the count stays at 16. A command that has children and is wrapped in two backticks per side is never read as a label.
- Fixtures `good_label_style.md`, `bad_label_style_wordy.md` and `good_needs_operator.md`, with tests and smoke checks.

### Fixed

- `test_claim_list_cli.py` and `test_drilldown.py` no longer hard-code the release version; they read it from `SKILL.md`. The controlled-benchmark pin names 0.12.0, which clears the four tests that the 0.11.1 bump left failing.

### Evidence

- Linter violations on `good_label_style.md`: 2 with the 0.11.1 linter, 0 with this one. The operator confirmed the label colour in one live Claude Code terminal (SC-007, 2026-12-16). Model behaviour on real recaps is not measured.

## [0.11.1] — 2026-12-12

### Changed

- Trimmed the `SKILL.md` frontmatter description from 107 to about 55 words. All trigger phrases and the Do-NOT-use list are kept.

## [0.11.0] — 2026-11-13

### Added

- `SKILL.md` `## Drill-down` section: a reader names one node of a rendered outline and asks for more detail or its source. The reply expands that node only. It keeps the ancestor chain, follows the R5 arrow limit, renders at the destination width, and quotes the source only inside a quote fence whose bytes match the original source for that node. Unavailable or unverifiable sources get a notice, never a quote.
- 42 synthetic fixture cases in `skills/structured-gist/tests/fixtures/drilldown/` and `skills/structured-gist/tests/test_drilldown.py`, plus a smoke check that lints the positive hierarchical fixtures.

### Evidence

- Fixture contract only. Real-agent behaviour for SC-003 and SC-004 is not measured in this release. This is an operator-accepted risk against constitution principle P2 (decision 2026-11-13); behavioural acceptance needs its own later decision.

## [0.10.0] — 2026-11-01

### Changed

- `SKILL.md` frontmatter description rewritten (794 characters). It names the `summary` and `report` presets and the carve-outs. The triggers "bullet this", "condense this", "give me the gist", "break this down", "make this skimmable" and "tighten this up" are removed because they fired on requests that were not outline requests.
- `SKILL.md` body compressed from 4,448 to about 2,990 words with no rule change. The Stop-hook activation guidance moved to `reference/activation-hooks.md` and the per-mode caveman table moved to `reference/composition.md`.
- `SKILL.md` `## Pre-emit check` now lists linter rules R12, R13, R14 and R15, and the connective-clause test is labelled R12. The rule count reads 16 (R1, R2, R4–R17).

### Fixed

- Broken headings, empty code spans and a dangling cross-reference left by an earlier find-and-replace in `SKILL.md`, `reference/composition.md` and `tests/RESULTS.md`. Public wording is now attributed to "a separate public-prose wording skill, if you use one".

## [0.9.1] — 2026-10-23

### Fixed

- `structured-gist-claims --help` no longer crashes with `FileNotFoundError`. The command now parses its arguments with argparse: an optional `file` argument (stdin when omitted), `-h/--help` and `--version`. Output and exit codes for file and stdin input are unchanged.

## [0.9.0] — 2026-10-19

First release on PyPI. It covers the unreleased 0.7.0 and 0.8.0 work and the changes below.

### Added

- Python package `structured-gist` on PyPI. It installs the stdlib-only outline linter as the `structured-gist-lint` command and the `structured_gist` import package.
- Linter rule R17, advisory only: `structured-gist-lint --advisory` flags a `↪` explanation leaf that holds 2 or more commas outside code, quotes and parentheses. Advisories never change the exit code. R17 stays advisory until hedge detection exists ([#9](https://github.com/domattioli/structured-gist/issues/9)).
- `SKILL.md` pre-emit check: a six-step pass over word caps, enumerator case, delimiter tails, arrow rarity, sibling families and line width, run before an outline is sent ([#22](https://github.com/domattioli/structured-gist/issues/22)).
- Smoke-test ratchet on the benchmark renderings: `tests/renderings_lint_baseline.json` holds per-rule violation counts, and smoke fails when any rule's count rises ([#22](https://github.com/domattioli/structured-gist/issues/22)).
- Tag-push release workflow: tests, version gate, PyPI publish and GitHub release. Zenodo archives each GitHub release under the concept DOI.

### Changed

- Benchmark metric is `fact_retention_delta`, replacing `word_count_reduction_pct` (0.7.0). Output length is no longer the headline number ([#28](https://github.com/domattioli/structured-gist/issues/28)).
- The `block` line budget follows the terminal: `width auto` resolves to the terminal width minus 8, clamped to 32-120, and 64 when no width is known (0.8.0).
- Citation metadata names Dominik O. Mattioli with ORCID 0000-0002-7327-6337.
