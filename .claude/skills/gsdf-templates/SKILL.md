---
name: gsdf-templates
description: GSDF 3 file shapes (PLAN, SUMMARY, ITERATIONS, PROJECT, ROADMAP, STATE) and the rules every change follows (RULES.md, presets/). Read when writing one of these files.
---

# gsdf-templates

The shapes GSDF reads. `gsdf` parses plans strictly: keep the frontmatter keys, `<task>` tags and
headings as shown.

| Writing | Template | Lands at |
|---|---|---|
| A phase plan | `PLAN.template.md` | `.planning/phases/<id>-<slug>/<id>-<pp>-PLAN.md` |
| A plan summary | `SUMMARY.template.md` | beside the plan, `<id>-<pp>-SUMMARY.md` |
| Iterate log (written by `gsdf iter log`) | `ITERATIONS.template.md` | `<id>-ITERATIONS.md` |
| Project brief | `PROJECT.template.md` | `.planning/PROJECT.md` |
| Roadmap | `ROADMAP.template.md` | `.planning/ROADMAP.md` |
| Human notes | `STATE.template.md` | `.planning/STATE.md` |

`gsdf phase dir <id>` gives a phase's folder. Quick tasks write `SUMMARY.md` in
`.planning/quick/NNN-slug/`. `RULES.md` plus `presets/<type>/RULES.md` are the rules; `gsdf rules`
prints both for the current project. `presets/<type>/config.json` holds what `gsdf init --preset`
starts from.
