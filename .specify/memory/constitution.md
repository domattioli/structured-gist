# structured-gist Constitution

**Version**: 1.0.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12 | **Status**: Ratified

## Purpose

structured-gist is an agentic-AI skill that renders explanations and process recaps as nested outlines. This constitution is derived from `AGENTS.md`, `CONTRIBUTING.md`, `skills/structured-gist/SKILL.md` and the CI workflows.

## Core Principles

### I. SKILL.md is the source of truth

`skills/structured-gist/SKILL.md` holds the format contract (marker roles, render modes, line budget). Behavior MUST NOT change without a matching change to it. The plugin skill entry under `plugins/structured-gist/` MUST remain a symlink to `skills/structured-gist/` and MUST NOT duplicate the skill.

Rationale: one specification prevents drift between the skill, the linter and the plugin.

### II. Structure only, never wording

The skill MUST change structure only. It MUST NOT change wording or invoke a text compression layer. Which wording rules apply to `↪` leaves is set in DomI `.claude/policies/communication-style.md`, not here.

Rationale: the `↪` explanation node stays full prose regardless of other wording work.

### III. Every rule has fixtures

A linter rule change MUST ship a passing and a failing fixture (`good_*.md`, `bad_*.md`) and a test asserting both. A rule MUST NOT be relaxed to make one bad example pass. Exceptions are named inside the rule, not added as a new mode.

Rationale: a rule nobody can prove fires, or does not fire, is unverifiable.

### IV. Tests pass before merge

`pytest skills/structured-gist/tests/` and `bash skills/structured-gist/tests/smoke.sh` MUST pass, as in `.github/workflows/tests.yml`. The linter MUST keep zero runtime dependencies (stdlib only). Render-mode default changes MUST be checked in both `block` and `responsive` output.

Rationale: a fix for one surface has broken the other before.

### V. Measured behavior changes

A behavior change MUST bump `version:` in the `SKILL.md` frontmatter and add a row with a real measured number to `skills/structured-gist/tests/benchmark.md`. Before a release, `bash skills/structured-gist/scripts/validate_plugin.sh` MUST pass.

Rationale: benchmark rows are the evidence the skill works; skill and plugin versions must agree.

### VI. One rule, one pull request

A linter-rule change and a docs fix MUST be separate pull requests. Behavior changes MUST start with an issue.

Rationale: small reviewable changes keep the rule history clear.

### VII. Releases deposit to Zenodo through CI

Releases deposit as new versions under the concept DOI through the `zenodo-concept` job in `.github/workflows/release.yml`. The Zenodo GitHub switch for this repo MUST stay off.

Rationale: the job checks the concept and refuses a version filed under another one.

## Governance

- **Authority**: this constitution guides `/speckit-*` phases. `AGENTS.md` and DomI policies win on conflict.
- **Amendment**: by pull request that updates the version and the Last Amended date.
- **Versioning**: MAJOR when a principle is removed or redefined, MINOR when one is added, PATCH for wording.
- **Compliance**: each plan lists every principle as pass, not applicable, or violated with a written justification.
