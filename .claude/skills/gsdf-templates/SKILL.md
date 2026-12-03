---
name: gsdf-templates
description: GSDF 2.0 artifact templates (PLAN, SUMMARY, ITERATIONS, CONTEXT, PROJECT, ROADMAP, STATE), the root-cause rules (RULES.md, presets/) and the approve review rules (REVIEW.md).
---

# gsdf-templates

The exact shapes GSDF writes. Read the one you need; don't guess a format. `gsdf` parses these
strictly, so keep the headings, tags and frontmatter keys as shown.

| Writing | Template | Lands at |
|---|---|---|
| A phase plan | `PLAN.template.md` | `.planning/phases/<id>-<slug>/<id>-<pp>-PLAN.md` |
| A plan summary | `SUMMARY.template.md` | `.planning/phases/<id>-<slug>/<id>-<pp>-SUMMARY.md` |
| Iterate log (written by `gsdf iter`/`gsdf fix`) | `ITERATIONS.template.md` | `<id>-ITERATIONS.md` |
| Discuss output | `CONTEXT.template.md` | `<id>-CONTEXT.md` |
| Project brief | `PROJECT.template.md` | `.planning/PROJECT.md` |
| Roadmap | `ROADMAP.template.md` | `.planning/ROADMAP.md` |
| Human notes | `STATE.template.md` | `.planning/STATE.md` |

Phase ids are spelled as in ROADMAP.md (`02`, `02.1`, `20.10`); `gsdf phase dir <id>` gives
the directory. Quick tasks use unprefixed `SUMMARY.md` in `.planning/quick/NNN-slug/`.

- `RULES.md` — the rules every change follows; `presets/<type>/RULES.md` adds a project type's.
  `gsdf rules` prints both for the current project.
- `REVIEW.md` — what the approve review (`/code-review`) checks the phase's diff for.
- `presets/<type>/config.json` — the defaults `gsdf init --preset <type>` starts from.
