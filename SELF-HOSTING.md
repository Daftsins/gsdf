# Working on GSDF itself

## The trap: you are editing the tool that is running

The installed copy in `~/.claude` is what every session uses. Editing this repo changes nothing
until you install it, and a broken install breaks every project at once. So:

```bash
python3 -m unittest tests/test_core.py tests/test_docs.py   # must be green first
GSDF_CORPUS="$HOME/path/to/projects" python3 -m unittest tests.test_core.PlanParser.test_corpus
./install.sh --global                                         # only then
```

`gsdf update` is for users: run from a checkout with uncommitted changes it refuses, because it
would overwrite your work with GitHub's copy.

## The bug log is this repo's inbox

`gsdf bugs` groups reports by class (`phase-id`, `routing`, `plan-parse`, `verify`, `args`, `gates`,
`migrate`, `docs`). A class with three or more distinct reports is a design problem, not three
bugs. Fix it the way the rules say:

1. Find the mechanism the reports share, and every place it lives.
2. Write a test for the **class** — a table, a property, or a corpus run — that fails now.
3. Fix it in the one owner (`PhaseId`, `route`, `parse_plan`, `verify`), never in a caller.
4. `gsdf bugs --fixed <id> "<commit>"` for each report the fix closes.

Never widen a regex in one place while the other readers keep their own — that is how three 1.x
fixes caused the next round of bugs. Tolerant reading of old layouts belongs only in `migrate`.

## A private name isn't committed

This repo and gsdf-sdk are public. In a new clone of either, once:

```bash
sh hooks/install.sh
```

It links two hooks into the clone's `.git/hooks/`. `pre-commit` reads what the commit would hold from git's index,
`commit-msg` reads the message; both run `tests/checks/leakcheck.py`. The private names are in
`~/.config/gsdf/denylist.txt` (or the file `$GSDF_DENYLIST` names), one on each line. Without that list no commit goes
through. A find names the file and the number of the entry, never the name.

If another hook is there, `install.sh` changes nothing and says so. Where `core.hooksPath` is set for all repos, the hooks
there have to go on to `.git/hooks/`; `install.sh` tries that and says if they don't. `hooks/` and `leakcheck.py` are the
same in both repos: change both.

## Testing a change for real

The unit tests run the CLI against throwaway projects. For a change to routing, plan parsing or
migrate, also run it against copies of real projects (never the originals):

```bash
cp -R /path/to/project/.planning /tmp/try/.planning && cd /tmp/try
gsdf migrate && gsdf migrate --apply && gsdf check && gsdf next --why
```

## Things that are deliberately the way they are

- **One file.** `bin/gsdf` is a single Python file with no dependencies, so install is a copy.
- **Order comes from ROADMAP.md, never from phase numbers** — people number phases both as
  versions (`20.10` after `20.9`) and as decimals (`20.25` between `20.2` and `20.3`).
- **`state.json` is gsdf's; STATE.md is the user's.** gsdf never edits prose it doesn't own.
- **Checks print one line when they pass.** Every line printed is paid for in every session.
- **No commits during execute or iterate.** One commit per phase, at approve, in the user's voice.
- **Instructions over gates.** 2.x grew 108 refusals and four root-cause commands; measured, a fix
  through them took a median 9.4 minutes against 0.3 for a plain turn, and the model found the
  causes without them. A new rule starts as a plain sentence in `RULES.md` or a command; it becomes
  a CLI refusal only if real sessions show the sentence is ignored, and the time it costs is
  measured first. Prompts stay plain: no capitals or "IMPORTANT", no "think hard" (effort is a
  setting in each agent's frontmatter).
- **The SDK is its own repo** (`gsdf-sdk`). GSDF pins the version it installs in `SDK_REF`; an SDK
  change ships in gsdf-sdk first (its `tests/test_sdk.sh` and `tests/test_kit.sh` green), then
  `SDK_REF` moves in a GSDF release.
