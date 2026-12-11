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
WORD_BUDGET = 7500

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
        self.assertEqual(names, {"approve", "auto", "cfg", "discuss", "execute", "help", "iterate", "new-project",
                                 "pause", "plan", "progress", "quick", "resume", "tune", "update"})
        self.assertTrue(BLOCK.exists())
        self.assertFalse((CL / "skills" / "gsdf-templates" / "FINDINGS.template.md").exists())
        self.assertTrue((CL / "skills" / "gsdf-templates" / "REVIEW.md").exists())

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
        self.assertRegex(fm, r"(?m)^model: sonnet$")
        self.assertRegex(fm, r"(?m)^tools: ")


class WhatRunsWhen(unittest.TestCase):
    """REQ-55/57: the commands and the model doc say which steps run when. The behaviour itself is tested in
    test_core.py (Limits, StepPaths, ProductBundles, FullSuite); every gsdf call these files name is resolved
    by Docs.test_every_gsdf_call_resolves, which reads all of them."""
    def words(self, rel):
        return " ".join((ROOT / rel).read_text().split())

    def test_approve(self):
        t = self.words(".claude/commands/gsdf/approve.md")
        self.assertIn("runs every plan's shell checks and only the steps for the areas the phase touched", t)
        self.assertIn("lists each skipped step with its reason", t)
        self.assertIn("a step that ran and failed blocks", t)
        self.assertNotIn("runs every config step", t)

    def test_iterate(self):
        t = self.words(".claude/commands/gsdf/iterate.md")
        self.assertIn("tests next to what you touched", t)
        self.assertIn("approve runs the steps for the areas you touched", t)
        self.assertIn("the full suite runs at milestone close", t)
        self.assertNotIn("it runs everything before anything is committed", t)

    def test_execute(self):
        t = self.words(".claude/commands/gsdf/execute.md")
        self.assertIn("`gsdf verify N` runs the steps for what the phase touched", t)
        self.assertIn("a step stopped at its limit is a FAIL", t)

    def test_auto(self):
        row = next(l for l in (ROOT / ".claude/commands/gsdf/auto.md").read_text().splitlines() if l.startswith("| `milestone-done`"))
        self.assertIn("gsdf milestone close", row); self.assertIn("full suite", row); self.assertIn("the user's call", row)

    def test_progress(self):
        t = self.words(".claude/commands/gsdf/progress.md")
        self.assertIn('`gsdf milestone close "<name>"`', t)
        self.assertIn("runs `gsdf verify --full` and refuses on a failure", t)
        self.assertIn("exit 3", t)
        self.assertIn("listening check in a DAW", t)
        self.assertIn('`gsdf verify-record <key> pass|fail "<what you saw>" --full`', t)
        self.assertNotIn("plain `mv`", t)

    def test_core_model(self):
        t = self.words("docs/CORE-MODEL.md")
        for need in ("`verify_timeout`", "SIGTERM", "SIGKILL after 10 s", "`paths`", "`milestone`", "gsdf cfg verify.<step>.paths",
                     "skipped with its reason", "`gsdf verify --full`", "`FULL-VERIFY.json`", "`full_suite`", "`gsdf milestone close`"):
            self.assertIn(need, t)
        self.assertRegex(t, r"(?s)## 1\. Layout.*FULL-VERIFY\.json.*milestones/<name>/.*## 2\.")
        self.assertNotIn("default 900 s", t)


class TuningSource(unittest.TestCase):
    """REQ-63: "set by ear, <date>, tuning session N" is a source; tuned and empirical still flag."""
    SRC = "set by ear, <date>, tuning session N"

    def words(self, rel):
        return " ".join((CL / rel).read_text().split())

    def flag_words(self):
        """The flag words REVIEW.md's 'Unexplained constants' item quotes."""
        text = (CL / "skills/gsdf-templates/REVIEW.md").read_text()
        item = " ".join(text[text.index("2. **Unexplained constants.**"):text.index("\n3. ")].split())
        return [w.lower() for w in re.findall(r'"([a-z]+)"', item)]

    def review_flags(self, comment):
        if "set by ear," in comment and "tuning session" in comment:
            return False
        return any(w in comment.lower() for w in self.flag_words())

    def test_rules_name_the_source(self):
        self.assertIn(self.SRC, self.words("skills/gsdf-templates/RULES.md"))

    def test_review_accepts_it_and_still_flags(self):
        t = self.words("skills/gsdf-templates/REVIEW.md")
        self.assertIn(self.SRC, t)
        for w in ("tuned", "empirical"):
            self.assertIn(w, self.flag_words())

    def test_plugin_rules_say_how_it_differs_from_p1(self):
        t = self.words("skills/gsdf-templates/presets/plugin/RULES.md")
        self.assertIn("set by ear", t)
        self.assertRegex(t, r"(?i)by ear[^.]*P1|P1[^.]*by ear")
        self.assertIn("P5", t)

    def test_the_flag_helper_can_fail(self):
        self.assertTrue(self.review_flags("// tuned by ear"))
        self.assertTrue(self.review_flags("// empirical"))
        self.assertFalse(self.review_flags("// set by ear, 2026-12-11, tuning session 03"))


class TuneStep(unittest.TestCase):
    """REQ-59/64: /gsdf:tune exists and every doc a plugin maker meets describes the step."""
    def text(self, rel):
        return (ROOT / rel).read_text()

    def test_command(self):
        t = self.text(".claude/commands/gsdf/tune.md")
        self.assertIn('argument-hint: "[N]"', t)
        self.assertLessEqual(len(t.split()), 350)

    def test_help_lists_it_between_iterate_and_approved(self):
        t = self.text(".claude/commands/gsdf/help.md")
        self.assertIn("/gsdf:tune", t)
        self.assertRegex(t, r"\[iterate\][^\n]*\[tune\][^\n]*approved")

    def test_docs_mention_it(self):
        for rel in (".claude/commands/gsdf/iterate.md", ".claude/commands/gsdf/approve.md", ".claude/commands/gsdf/new-project.md",
                    ".claude/skills/gsdf-templates/presets/plugin/PRESET.md"):
            self.assertIn("/gsdf:tune", self.text(rel), rel)

    def test_sdk_docs_describe_it(self):
        for rel in ("plugin-kit/framework/skills/gsdf-sdk/SKILL.md", "plugin-kit/framework/sdk/docs/guides/tuning.md"):
            t = self.text(rel)
            for need in ("gsdf::TuningValue", "GSDF_TUNING", "set by ear"):
                self.assertIn(need, t, rel)
        self.assertNotIn("reads no tuning file and the release bakes nothing in",
                         self.text("plugin-kit/framework/skills/gsdf-sdk/SKILL.md"))


if __name__ == "__main__":
    unittest.main()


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
        docs = list((ROOT / ".claude").rglob("*.md")) + list((ROOT / "plugin-kit" / "framework" / "skills").rglob("*.md"))
        bad = []
        for f in docs:                       # paragraphs, joined: an instruction wraps across lines
            paras = re.split(r"\n\s*\n", f.read_text())
            for n, line in enumerate((" ".join(p.split()) for p in paras), 1):
                if re.search(r"\b(fill|edit|write|set|add)\b[^.\n]{0,40}`?config\.json`?", line, re.I) and "never" not in line.lower():
                    bad.append("%s ¶%d config.json: %s" % (f.relative_to(ROOT), n, line.strip()[:140]))
                if "install.sh" in line and "never" not in line.lower() and "--global" not in line:
                    bad.append("%s ¶%d install.sh: %s" % (f.relative_to(ROOT), n, line.strip()[:140]))
        self.assertEqual(bad, [])
        for a in ("gsdf-planner.md", "gsdf-executor.md"):
            self.assertIn("gsdf update", (ROOT / ".claude" / "agents" / a).read_text(), "%s says how GSDF and its kit are refreshed" % a)

    def test_install_replaces_what_it_owns(self):
        """A file GSDF stopped shipping must not survive a reinstall in the folders GSDF owns."""
        import os, subprocess, tempfile
        with tempfile.TemporaryDirectory() as t:
            home, proj = Path(t) / "home", Path(t) / "proj"
            home.mkdir(); proj.mkdir()
            env = dict(os.environ, HOME=str(home))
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
