# structured-gist agent instructions

This repository contains the `structured-gist` agentic-AI skill. It renders explanations and process recaps as nested outlines. The source of truth is `skills/structured-gist/SKILL.md`, which holds the format contract (marker roles, render modes, line budget). Read it before changing the skill.

- Invoke: `/structured-gist [block [width N|auto]|responsive]`. See SKILL.md `## Activation` and `## Render modes`.
- The skill changes structure only. It does not change wording or invoke a text compression layer. Which caveman wording rules apply to `↪` leaves is set in DomI `.claude/policies/communication-style.md`, not here.
- Install, layout and examples: `README.md`. Tests, linter, release checks and the version bump rule: `CONTRIBUTING.md`.
- The plugin skill entry is a symlink to `skills/structured-gist/`; do not duplicate the skill there.
- This repo is a downstream consumer of `domattioli/DomI`. Git, secrets, session lifecycle and communication rules live in DomI `.claude/policies/`. Spec-kit artifacts live in DomI `specs/consumers/structured-gist/`; work in `<repo>/.specify/` while drafting and move them to DomI at the end.
