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
                                 "pause", "plan", "progress", "quick", "resume", "update"})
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


if __name__ == "__main__":
    unittest.main()
