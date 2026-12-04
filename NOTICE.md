# NOTICE

GSDF was conceived and designed by Daftsins (https://github.com/Daftsins).
Copyright (c) 2026 Daftsins. MIT.

GSDF is an independent workflow. It vendors no code from either project below, but it is
directly descended from both and borrows their wording, their artifact formats, and several
of their hard-won rules. Both are MIT licensed.

## get-shit-done

Copyright (c) 2025 Lex Christopherson — https://github.com/gsd-build/get-shit-done — MIT.

The `.planning/` directory layout, the `NN-MM-PLAN.md` / `NN-MM-SUMMARY.md` naming, XML
`<task>` plans, atomic per-task commits, the executor's deviation rules (auto-fix bugs,
auto-add missing critical behaviour, stop on anything that changes the plan's shape), and
the discuss guardrail that phase boundaries are fixed and scope creep gets captured rather
than absorbed.

## gsd-core

Copyright (c) 2026 Open GSD — https://github.com/open-gsd/gsd-core — MIT.

The `<fails_when>` requirement and its rationale — *a command with no expressible failure mode
is not an acceptance test*, and the authoring test *"if this command were silently doing
nothing, what in its output would tell me?"* — plus `effort:` command frontmatter, `wave:` /
`depends_on:` plan frontmatter, and the plan-checker's fits-a-fresh-context and
requirement-coverage checks, which GSDF folds into the planner's own self-check.

## Compatibility

GSDF reads and writes the same `.planning/` layout as both projects and is designed to pick
up a project mid-phase under either one without a migration step. It never renames, moves or
deletes a file it did not create. Where the two projects' formats differ, GSDF reads both and
writes back in whichever format the file already uses.

## GSDF SDK (plugin kit), derived from the Sonore SDK

Sonore SDK: Copyright Sonorie — https://github.com/SonorieAI/sonore-sdk — Apache-2.0.

`plugin-kit/framework/` is the GSDF SDK, a derived work of the Sonore SDK taken at upstream
commit 530e3662ef20 (`plugin-kit/framework/ORIGIN`), redistributed under Apache-2.0 with its
LICENSE, NOTICE and THIRD_PARTY_NOTICES.md. Every file was modified by Daftsins (renamed to
`gsdf`, marketplace licensing removed, and the changes in `plugin-kit/framework/sdk/CHANGELOG.md`).
"Sonore" and "Sonorie" are Sonorie's names, used only to credit the origin; the GSDF SDK is not an
official Sonore distribution and is not endorsed by Sonorie.
