"""The markdown layer must match the CLI it drives: every `gsdf …` named in a command, agent,
the CLAUDE block or a template exists in bin/gsdf, every /gsdf: link has a file, no 1.x terms
survive, and the always-loaded prose stays within its word budget."""
import argparse, importlib.machinery, importlib.util, re, shlex, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CL = ROOT / ".claude"
_l = importlib.machinery.SourceFileLoader("gsdf_docs", str(ROOT / "bin" / "gsdf"))
_s = importlib.util.spec_from_loader(_l.name, _l)
gsdf = importlib.util.module_from_spec(_s)
_l.exec_module(gsdf)

COMMANDS = sorted((CL / "commands" / "gsdf").glob("*.md"))
AGENTS = sorted((CL / "agents").glob("gsdf-*.md"))
BLOCK = CL / "CLAUDE.gsdf.md"
TEMPLATES = sorted((CL / "skills" / "gsdf-templates").rglob("*.md"))
BUDGETED = COMMANDS + AGENTS + [BLOCK]
ALL = BUDGETED + TEMPLATES
WORD_BUDGET = 4800   # 2.3.1 carried 7420 words; 3.0 keeps the always-read prose short

BANNED = [("vault", re.I), ("Living Brain", re.I), ("FINDINGS", 0), ("FINDING:", 0), ("params.lock", 0),
          ("gsdf params", 0), ("gsdf trace", 0), ("gsdf adopt", 0), ("state set", 0), ("state position", 0),
          ("plugin_validate", 0), ("Co-Authored", re.I)]


def subparsers(p):
    for a in p._actions:
        if isinstance(a, argparse._SubParsersAction):
            return a.choices
    return {}


def options(p):
    return {o for a in p._actions for o in a.option_strings}


def code_spans(text):
    """Fenced blocks line by line, plus inline code spans outside them."""
    out, rest = [], []
    fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        (out if fence else rest).append(line)
    out += re.findall(r"`([^`\n]+)`", "\n".join(rest))
    return out


def gsdf_calls(text):
    """(command, sub-or-None, [--flags]) for every `gsdf <cmd>` inside code."""
    calls = []
    for span in code_spans(text):
        for m in re.finditer(r"(?:^|[\s(;&|$])(?:\.claude/bin/)?gsdf[ \t]+([^\n]*)", span):
            seg = re.split(r"&&|\|\||[|;]|\bgsdf\b", m.group(1))[0]
            try:
                toks = shlex.split(seg)
            except ValueError:
                toks = seg.split()
            if not toks or toks[0].startswith(("<", "-")) or not re.match(r"^[a-z]", toks[0]):
                continue
            calls.append(toks)
    return calls


class Docs(unittest.TestCase):
    def test_files_exist(self):
        names = {f.stem for f in COMMANDS}
        self.assertEqual(names, {"approve", "auto", "execute", "help", "iterate", "new-project",
                                 "pause", "plan", "progress", "quick", "resume", "update"})
        self.assertTrue(BLOCK.exists())
        self.assertFalse((CL / "skills" / "gsdf-templates" / "FINDINGS.template.md").exists())
        self.assertEqual({f.stem for f in AGENTS}, {"gsdf-planner", "gsdf-executor", "gsdf-reviewer"})

    def test_every_gsdf_call_resolves(self):
        top = subparsers(gsdf.build_parser())
        bad = []
        for f in ALL:
            for toks in gsdf_calls(f.read_text()):
                cmd = toks[0]
                where = "%s: gsdf %s" % (f.relative_to(ROOT), " ".join(toks)[:60])
                if cmd not in top:
                    bad.append(where + " — no command %r" % cmd); continue
                p, rest = top[cmd], toks[1:]
                subs = subparsers(p)
                if subs:
                    if not rest or rest[0].startswith("<"):
                        continue
                    if rest[0] not in subs:
                        bad.append(where + " — no sub-command %r" % rest[0]); continue
                    p, rest = subs[rest[0]], rest[1:]
                for t in rest:
                    if t.startswith("--") and t.split("=")[0] not in options(p):
                        bad.append(where + " — no flag %s" % t)
        self.assertEqual(bad, [], "\n".join(bad))

    def test_slash_links_resolve(self):
        names = {f.stem for f in COMMANDS}
        bad = ["%s: /gsdf:%s" % (f.relative_to(ROOT), n) for f in ALL
               for n in re.findall(r"/gsdf:([a-z][a-z-]*)", f.read_text()) if n not in names]
        self.assertEqual(bad, [], "\n".join(bad))

    def test_banned_terms(self):
        bad = []
        for f in ALL:
            t = f.read_text()
            for term, flags in BANNED:
                if re.search(re.escape(term), t, flags):
                    bad.append("%s: %s" % (f.relative_to(ROOT), term))
        self.assertEqual(bad, [], "\n".join(bad))

    def test_word_budget(self):
        n = sum(len(f.read_text().split()) for f in BUDGETED)
        self.assertLessEqual(n, WORD_BUDGET, "commands + agents + CLAUDE block are %d words" % n)

    def test_agent_frontmatter(self):
        ex = (CL / "agents" / "gsdf-executor.md").read_text()
        fm = ex.split("---")[1]
        self.assertRegex(fm, r"(?m)^model: opus$")
        self.assertRegex(fm, r"(?m)^tools: ")
        for f in AGENTS: self.assertRegex(f.read_text().split("---")[1], r"(?m)^effort: medium$", f.name)
        rv = (CL / "agents" / "gsdf-reviewer.md").read_text().split("---")[1]
        tools = re.search(r"(?m)^tools: (.*)$", rv).group(1)
        self.assertNotRegex(tools, r"\b(Write|Edit)\b", "the reviewer reads, it never edits")


class WhatRunsWhen(unittest.TestCase):
    """The 3.0 loop, as the commands say it. The behaviour itself is tested in test_core.py; every gsdf call
    these files name is resolved by Docs.test_every_gsdf_call_resolves."""
    def words(self, rel):
        return " ".join((ROOT / rel).read_text().split())

    def test_execute_builds_one_plan_in_the_session(self):
        t = self.words(".claude/commands/gsdf/execute.md")
        self.assertIn("**One plan to build** (the normal case): build it yourself, in this session", t)
        self.assertIn("one `gsdf-executor` per plan, all in one message", t)
        self.assertIn("fix it here, in this session", t, "a blocked plan is finished where the context is, not re-planned")
        self.assertIn("`gsdf verify N` runs the verify steps for what changed", t)

    def test_approve_has_a_fresh_eyes_reviewer(self):
        t = self.words(".claude/commands/gsdf/approve.md")
        self.assertIn("`gsdf verify N --plans`", t)
        self.assertIn("Spawn one `gsdf-reviewer`", t)
        self.assertNotIn("/code-review", t)
        r = self.words(".claude/agents/gsdf-reviewer.md")
        self.assertIn("A patch over a symptom", r); self.assertIn("No style", r)

    def test_iterate_finds_the_cause_without_a_gate(self):
        t = self.words(".claude/commands/gsdf/iterate.md")
        self.assertIn("Find the mechanism", t); self.assertIn("--cause", t)
        self.assertIn("Two tries that didn't cure it: stop patching that spot", t)
        for gone in ("gsdf fix", "gsdf red", "third fix"): self.assertNotIn(gone, t)

    def test_progress_closes_the_milestone_and_picks_up_a_pause(self):
        t = self.words(".claude/commands/gsdf/progress.md")
        self.assertIn('`gsdf milestone close "<name>"`', t); self.assertIn("continue-here.md", t)

    def test_every_way_to_a_release_goes_through_the_stop(self):
        """With `gsdf cfg tune` set: each command that hands over or releases says so, and only approve releases."""
        for name in ("auto", "execute", "iterate", "approve"):
            self.assertIn("`gsdf cfg tune`", self.words(".claude/commands/gsdf/%s.md" % name), name)
        for name in ("auto", "execute", "iterate"):
            self.assertIn("last line of `gsdf rebuild`", self.words(".claude/commands/gsdf/%s.md" % name), name)
        self.assertEqual([f.stem for f in COMMANDS if "rebuild --release" in f.read_text()], ["approve"])
        a = self.words(".claude/commands/gsdf/approve.md")
        self.assertIn("Are you happy with how it sounds?", a); self.assertIn("Never say yes for them", a)
        self.assertLess(a.index("Are you happy"), a.index("`gsdf tune yes`"))
        t = self.words(".claude/commands/gsdf/auto.md")
        self.assertLess(t.index("the second planned stop"), t.index("then, more phases to come")); self.assertNotIn("the one planned stop", t)
        self.assertIn("ready to tune: ", (ROOT / "bin" / "gsdf").read_text())

    def test_core_model(self):
        t = self.words("docs/CORE-MODEL.md")
        for need in ("`verify_timeout`", "SIGTERM", "SIGKILL after 10 s", "`paths`", "`milestone`", "gsdf cfg verify.<step>.paths",
                     "skipped with its reason", "`gsdf verify --full`", "`full_suite`", "`gsdf milestone close`"):
            self.assertIn(need, t)
        for gone in ("verify-record", "gsdf protect accept", "gsdf fix start", "--supersede"): self.assertNotIn(gone, t)
        self.assertRegex(t, r"## 8\. Root causes \(no gates since 3\.0\).*are gone")


class ManualTuning(unittest.TestCase):
    """Tuning by ear is manual since 3.0: the value changes in the kTuning table, a rebuild, a listen."""
    def test_no_tune_command_left(self):
        self.assertFalse((CL / "commands" / "gsdf" / "tune.md").exists())
        for f in ALL: self.assertNotIn("/gsdf:tune", f.read_text(), f.name)
        # `gsdf tune` is back since 2026-12-24 as something else: whose lines a tuned file holds and a yes to it. The
        # 2.x tuning machinery (a session, values, saved versions) stays gone: it takes `let` and `yes`, nothing more.
        what = next(a for a in subparsers(gsdf.build_parser())["tune"]._actions if a.dest == "what")
        self.assertEqual(what.choices, ["let", "yes"])

    def test_docs_say_how(self):
        for rel in ("commands/gsdf/iterate.md", "skills/gsdf-templates/presets/plugin/PRESET.md"):
            t = " ".join((CL / rel).read_text().split()); self.assertIn("kTuning", t, rel); self.assertIn("set by ear, <date>", t, rel)
        self.assertIn("set by ear, <date>", (CL / "skills" / "gsdf-templates" / "RULES.md").read_text(), "a by-ear value counts as a source")

DUP = re.compile(r"^(?P<stem>.+) \d+(?P<ext>(\.[^/ ]+)*)$")


def finder_duplicates(paths):
    """'name 2.ext' beside an existing 'name.ext': a Finder/iCloud copy, never a real file."""
    have = set(paths)
    out = []
    for p in paths:
        parent, _, base = p.rpartition("/")
        m = DUP.match(base)
        if m and ((parent + "/" if parent else "") + m.group("stem") + m.group("ext")) in have:
            out.append(p)
    return out




class Hygiene(unittest.TestCase):
    def test_finder_duplicates_detected(self):
        # the check must be able to fail (rule 8)
        self.assertEqual(finder_duplicates(["a/x.md", "a/x 2.md", "b/DEV 2/y.txt", "c 2"]), ["a/x 2.md"])

    def test_no_finder_duplicates_tracked(self):
        import subprocess
        files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True).stdout.decode().split("\0")
        dups = finder_duplicates([f for f in files if f])
        self.assertEqual(dups, [], "%d Finder/iCloud duplicate files are tracked, e.g. %s" % (len(dups), dups[:5]))

    def test_install_needs_a_named_target(self):
        """`bash ../GSDF/install.sh` run from another project once wrote GSDF's files into it. A
        project install names its folder; with no argument nothing is written."""
        import os, subprocess, tempfile
        with tempfile.TemporaryDirectory() as t:
            home, proj = Path(t) / "home", Path(t) / "proj"
            home.mkdir(); proj.mkdir()
            r = subprocess.run(["bash", str(ROOT / "install.sh")], cwd=proj, env=dict(os.environ, HOME=str(home)), capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, r.stdout)
            self.assertIn("--global", r.stdout + r.stderr)
            self.assertEqual(list(proj.iterdir()) + list(home.iterdir()), [], "install with no target wrote files")

    def test_docs_never_send_agents_into_config_json_or_install_sh(self):
        """Hand edits of config.json lost keys; an agent told to run install.sh installed GSDF into
        a project. Commands, agents and skills use `gsdf cfg` and `gsdf update`."""
        import re
        docs = list((ROOT / ".claude").rglob("*.md")) + list((gsdf.kit_root() / "framework" / "skills").rglob("*.md"))
        bad = []
        for f in docs:                       # paragraphs, joined: an instruction wraps across lines
            paras = re.split(r"\n\s*\n", f.read_text())
            for n, line in enumerate((" ".join(p.split()) for p in paras), 1):
                if re.search(r"\b(fill|edit|write|set|add)\b[^.\n]{0,40}`?config\.json`?", line, re.I) and "never" not in line.lower():
                    bad.append("%s ¶%d config.json: %s" % (f.relative_to(ROOT), n, line.strip()[:140]))
                if "install.sh" in line and "never" not in line.lower() and "--global" not in line:
                    bad.append("%s ¶%d install.sh: %s" % (f.relative_to(ROOT), n, line.strip()[:140]))
        self.assertEqual(bad, [])
        self.assertIn("gsdf update", (ROOT / ".claude" / "agents" / "gsdf-executor.md").read_text(), "the builder says how GSDF and its SDK are refreshed")

    def test_install_replaces_what_it_owns(self):
        """A file GSDF stopped shipping must not survive a reinstall in the folders GSDF owns."""
        import os, subprocess, tempfile
        with tempfile.TemporaryDirectory() as t:
            home, proj = Path(t) / "home", Path(t) / "proj"
            home.mkdir(); proj.mkdir()
            env = dict(os.environ, HOME=str(home), GSDF_SDK_REPO=str(gsdf.kit_root()), GSDF_SKIP_TOOLS="1")
            run = lambda: subprocess.run(["bash", str(ROOT / "install.sh"), str(proj)], env=env, capture_output=True, text=True)
            r = run(); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            cl = proj / ".claude"
            stale = [cl / "commands" / "gsdf" / "retired 2.md", cl / "agents" / "gsdf-retired.md",
                     cl / "skills" / "gsdf-templates" / "RULES 2.md"]
            for s in stale: s.write_text("stale")
            keep = cl / "agents" / "someone-elses.md"; keep.write_text("not ours")
            r = run(); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual([str(s) for s in stale if s.exists()], [])
            self.assertTrue(keep.exists(), "install must not touch files it does not own")
