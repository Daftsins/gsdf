---
description: Build on its own — the rest of the roadmap, or one request
argument-hint: "[\"<request>\"]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Agent, Skill, Monitor, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

Typing this is the go-ahead for everything below: the normal commands, without the pauses between them.
Don't spend time that can be avoided.

**With a request**, say in one sentence which kind it is:
- **A correction to the phase in iterate mode:** do it under `/gsdf:iterate`'s rules, `gsdf rebuild`,
  then the handoff.
- **New capability:** approve a phase in iterate mode first (`/gsdf:approve`), then spawn one
  `gsdf-planner` in mode `extend` with the request verbatim, print each new phase in one line, and
  run the loop.

**With no request:** a phase in iterate mode means "carry on" (not a yes to the sound): approve it, then
run the loop.

**The loop.** Repeat `gsdf next`:

| `gsdf next` | do |
|---|---|
| `migrate` | stop: show the `gsdf migrate` dry run and ask for the OK. |
| `plan N` | `/gsdf:plan N --auto`. |
| `execute N` | `/gsdf:execute N` through its check and rebuild. |
| then, a mockup phase | the first planned stop: open the mockups, "Pick one and tell me what to change. Say **approved** and I'll build the rest." End the turn. |
| then, `gsdf cfg tune` names a file and the phase changed the sound | the second planned stop: say the last line of `gsdf rebuild`. End the turn. |
| then, more phases to come | `/gsdf:approve N` without questions; review findings that need the user's call are a stop. One line: "Phase N built and checked: <goal>." Loop. |
| then, the last phase | stay in iterate mode, give the handoff. Approving is the user's call. |
| `blocked N` | fix the plan in this session as `/gsdf:execute` says; a plan that is wrong is a stop. |
| `waiting N` | stop: say which other project's phase it waits for. |
| `milestone-done` | the handoff if this run built anything; closing it is the user's call. |
| `new-project` | stop: "Start with `/gsdf:new-project`." |

**Stops:** the mockups, a plugin ready to tune, a check you couldn't cure in two tries, a wrong
plan, a decision only the user can make, build output about to be committed. At a stop: what happened in
one sentence, the choices with a recommendation; the phase stays in iterate mode.

**The handoff.** `gsdf rebuild` (failing is a stop), then from `gsdf tryit`:

```
Built <phases>. Rebuilt and installed: <where to find it>.
What to try:
- <one action and what should happen>
Needs your eyes/ears:
- <the human-check items>
Tell me what to change, or say **approved**.
```
