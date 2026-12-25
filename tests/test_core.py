#!/usr/bin/env python3
"""GSDF 2.0 core tests. Each test covers a CLASS of bug from the 1.x log, not one example.
Run: python3 -m unittest tests/test_core.py   (GSDF_CORPUS=<dir> adds the real-plan corpus test)"""
import importlib.machinery, importlib.util, io, json, os, random, re, shlex, shutil, signal, subprocess, sys, tempfile, time, unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "gsdf"
_l = importlib.machinery.SourceFileLoader("gsdf", str(BIN))
g = importlib.util.module_from_spec(importlib.util.spec_from_loader("gsdf", _l)); _l.exec_module(g)

PLAN = """---
phase: {ph}
plan: {pp}
depends_on: {deps}
requirements: []
estimated_tokens: 40000
---
# Plan {ph}-{pp}

## Tasks

<task name="do it">
<files>src/{ph}_{pp}.txt</files>
<verify>test -f src/{ph}_{pp}.txt</verify>
<fails_when>the file is missing</fails_when>
<done>file exists</done>
</task>

## Try it
Open the thing.
"""

KIT_SKILL_NAME = g.KIT_SKILL
# The GSDF SDK is its own repo since 3.0: GSDF_KIT, the installed checkout, or a gsdf-sdk checkout beside this one.
KIT = g.kit_root()

FROM_SDK = """## From the SDK
- output mute: `gsdf::OutputGuard` (`<gsdf/output_guard.h>`)
- leak check: searched: leak, denylist, secret scan — nothing
"""

class Tree:
    """A throwaway project. Every helper writes the strict 2.0 format."""
    def __init__(self, ids=(), order=None):
        self.root = Path(tempfile.mkdtemp(prefix="gsdf-t-"))
        self.pl = self.root / ".planning"
        (self.pl / "phases").mkdir(parents=True)
        self.roadmap([(str(g.PhaseId(i)), "phase " + i) for i in (order or ids)])
        g.save_config(self.pl, {"verify": {}})
        g.save_mstate(self.pl, {"active": "", "mode": "idle"})
    def roadmap(self, items, level="##"):
        g.write(self.pl / "ROADMAP.md", "# Roadmap\n\n" + "\n".join("%s Phase %s: %s\n\n**Goal:** goal of %s\nStatus: planned\n" % (level, i, n, i) for i, n in items))
    def dir(self, i):
        p = g.PhaseId(i)
        have = g.phase_dirs(self.pl)[0].get(p)
        if have: return have
        d = self.pl / "phases" / ("%s-%s" % (p, g.slug("phase " + i))); d.mkdir(exist_ok=True); return d
    def plan(self, i, pp="01", deps="[]", body=None):
        p = g.PhaseId(i); f = self.dir(i) / ("%s-%s-PLAN.md" % (p, pp))
        g.write(f, body if body is not None else PLAN.format(ph=p, pp=pp, deps=deps)); return f
    def summary(self, i, pp="01", status="complete"):
        p = g.PhaseId(i); g.write(self.dir(i) / ("%s-%s-SUMMARY.md" % (p, pp)), "---\nstatus: %s\n---\n# s\n## Delivered\n- did %s\n## Try it\nlook\n" % (status, pp))
    def approve(self, i):
        p = g.PhaseId(i); g.write(self.dir(i) / ("%s-ITERATIONS.md" % p), "---\nstatus: approved\n---\n")
    def skip(self, i):
        p = g.PhaseId(i); g.write(self.dir(i) / ("%s-SKIPPED.md" % p), "skipped\n")
    def active(self, i, mode="execute"): g.save_mstate(self.pl, {"active": str(g.PhaseId(i)), "mode": mode})
    def next(self):
        v, p, _ = g.route(self.pl); return v if not p else "%s %s" % (v, p.id)
    def cli(self, *args, cwd=None):
        env = dict(os.environ, GSDF_BUGLOG=str(self.root / "bugs.jsonl"))
        r = subprocess.run([sys.executable, str(BIN), *args], cwd=cwd or self.root, capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr
    def snapshot(self):
        out = {}
        for f in sorted(self.root.rglob("*")):
            if f.is_file(): out[str(f.relative_to(self.root))] = f.read_bytes()
        return out
    def cleanup(self): shutil.rmtree(self.root, ignore_errors=True)


class PhaseIdClass(unittest.TestCase):
    """R1: every awkward id through every command. 1.x failed 12 reports in this class."""
    IDS = ["01", "2.1", "6.2", "7.5", "8.2", "20.1", "20.2", "20.10", "20.2.1", "20.25", "56.05", "100"]

    def test_canonical(self):
        self.assertEqual(str(g.PhaseId("2.1")), "02.1")
        self.assertEqual(g.PhaseId("2.1"), g.PhaseId("02.1"))
        self.assertNotEqual(g.PhaseId("20.10"), g.PhaseId("20.1"))
        self.assertNotEqual(g.PhaseId("56.05"), g.PhaseId("56.5"))
        self.assertEqual(str(g.PhaseId("20.2.1")), "20.2.1")
        for bad in ("", "x", "2.", ".2", "2..1", "MS-27", "2.1a"):
            with self.assertRaises(g.GsdfError): g.PhaseId(bad)

    def test_every_id_round_trips_through_every_command(self):
        order = self.IDS[:]; random.Random(7).shuffle(order)   # ROADMAP order is NOT numeric order
        t = Tree(order=order)
        try:
            ph = g.phases(t.pl)
            self.assertEqual([str(p.id) for p in ph], [str(g.PhaseId(i)) for i in order], "order must be ROADMAP order")
            for p in ph:
                d = g.make_dir(t.pl, p)
                self.assertEqual(g.phase_dirs(t.pl)[0][p.id], d, "phase dir %s must resolve back" % p.id)
                t.plan(str(p.id))
            for p in g.phases(t.pl):
                pls = g.plans_of(p)
                self.assertEqual(len(pls), 1, "plan in %s must be visible" % p.id)
                self.assertEqual(g.waves(pls), [["01"]])
                buf = io.StringIO()
                with redirect_stdout(buf): g.cmd_context(t.pl, p)
                ctx = buf.getvalue()
                self.assertIn("Phase %s:" % p.id, ctx)
                others = [q for q in ph if q.id != p.id]
                for q in others: self.assertNotIn("## Phase %s:" % q.id, ctx, "context of %s leaked %s" % (p.id, q.id))
            target = g.find(t.pl, "20.10")
            with redirect_stdout(io.StringIO()): g.cmd_phase_advance(t.pl, target)
            states = {str(p.id): g.phase_state(t.pl, p) for p in g.phases(t.pl)}
            self.assertEqual([k for k, v in states.items() if v == "complete"], ["20.10"], "advance must touch only its own phase")
            self.assertEqual(g.phase_dirs(t.pl)[1], [])
        finally: t.cleanup()

    def test_duplicates_and_ambiguity_are_errors_naming_both(self):
        t = Tree(order=["56.05", "56.5", "2.1", "02.1"])
        try:
            _, errs = g.roadmap(t.pl)
            self.assertTrue(any("56.05" in e and "56.5" in e and "ambiguous" in e for e in errs), errs)
            self.assertTrue(any("02.1" in e and "twice" in e for e in errs), errs)
        finally: t.cleanup()

    def test_roadmap_spelling_is_free_identity_is_canonical(self):
        t = Tree(order=[])
        try:
            g.write(t.pl / "ROADMAP.md", "## Phase 7.5: x\n\n## Phase 1: y\n")
            self.assertEqual(g.roadmap(t.pl)[1], [], "a human writing `Phase 1` is not an error")
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], ["07.5", "01"])
            self.assertEqual(g.make_dir(t.pl, g.phases(t.pl)[0]).name, "07.5-x", "what gsdf writes is canonical")
        finally: t.cleanup()

    def test_noncanonical_dirs_and_symlinks_are_reported_not_read(self):
        t = Tree(order=["2.1"])
        try:
            (t.pl / "phases" / "2.1-x").mkdir()
            (t.pl / "phases" / "link").symlink_to(t.pl / "phases" / "2.1-x")
            _, errs = g.phase_dirs(t.pl)
            self.assertTrue(any("should be spelled 02.1-x" in e for e in errs), errs)
            self.assertTrue(any("symlink" in e for e in errs), errs)
        finally: t.cleanup()


class Routing(unittest.TestCase):
    """R2: one row per real-world scenario from the 1.x log; expectations come from CORE-MODEL §5."""
    def run_case(self, order, setup, want):
        t = Tree(order=order)
        try:
            setup(t); self.assertEqual(t.next(), want)
        finally: t.cleanup()

    def test_table(self):
        P, S, A, K = "plan", "summary", "approve", "skip"
        cases = [
            ("no headings", [], lambda t: None, "new-project"),
            ("unplanned", ["01"], lambda t: None, "plan 01"),
            ("planned", ["01"], lambda t: t.plan("01"), "execute 01"),
            ("executed", ["01"], lambda t: (t.plan("01"), t.summary("01")), "iterate 01"),
            ("blocked", ["01"], lambda t: (t.plan("01"), t.summary("01", status="blocked")), "blocked 01"),
            ("partial is blocked", ["01"], lambda t: (t.plan("01"), t.summary("01", status="partial")), "blocked 01"),
            ("half executed", ["01"], lambda t: (t.plan("01"), t.plan("01", "02", '["01"]'), t.summary("01")), "execute 01"),
            ("next after complete", ["01", "02"], lambda t: t.approve("01"), "plan 02"),
            ("#23 plans written ahead do not skip", ["02", "03"], lambda t: (t.plan("02"), t.summary("02"), t.plan("03")), "iterate 02"),
            ("#22 ROADMAP order, not number", ["16", "17", "08"], lambda t: (t.approve("16"), t.approve("17")), "plan 08"),
            ("#22b out-of-order in progress", ["16", "08"], lambda t: (t.plan("16"), t.plan("16", "02", '["01"]'), t.summary("16")), "execute 16"),
            ("#42 active pointer wins", ["17.6", "17.7", "19"], lambda t: (t.plan("17.6"), t.summary("17.6"), t.plan("19"), t.active("17.6", "iterate")), "iterate 17.6"),
            ("#43 20.62 is not 20.6", ["20.6", "20.62"], lambda t: (t.approve("20.6"), t.plan("20.62"), t.summary("20.62"), t.active("20.62", "iterate")), "iterate 20.62"),
            ("#21 later phase approved earlier", ["05", "14"], lambda t: (t.approve("14"), t.plan("05"), t.summary("05")), "iterate 05"),
            ("#46 skipped phase", ["09", "10"], lambda t: t.skip("09"), "plan 10"),
            ("#25 superseded plan", ["01"], lambda t: (t.plan("01"), t.summary("01", status="superseded"), t.plan("01", "02"), t.summary("01", "02")), "iterate 01"),
            ("active on a complete phase falls back", ["01", "02"], lambda t: (t.approve("01"), t.active("01")), "plan 02"),
            ("all done", ["01", "02"], lambda t: (t.approve("01"), t.skip("02")), "milestone-done"),
            ("1.x dir spelling routes to migrate", ["2.1"], lambda t: (t.pl / "phases" / "2.1-x").mkdir(), "migrate"),
            ("1.x project without state.json", ["01"], lambda t: (t.plan("01"), (t.pl / "state.json").unlink()), "migrate"),
            # 1.x signals with no phase dirs at all (an old project whose phases all went to milestones/)
            ("1.x STATE.md front matter", ["01"], lambda t: g.write(t.pl / "STATE.md", "---\ncurrent_phase: 01\npercent: 40\n---\n# State\n"), "migrate"),
            ("1.x STATE.md phase key", [], lambda t: g.write(t.pl / "STATE.md", "---\nphase: 32\n---\n# State\n"), "migrate"),
            ("1.x config key", ["01"], lambda t: g.save_config(t.pl, {"verify": {}, "commit_docs": True}), "migrate"),
            ("1.x checklist with open work and no heading", [], lambda t: g.write(t.pl / "ROADMAP.md", "# Roadmap\n\n- [x] Phase 1: A\n- [ ] Phase 2: B\n"), "migrate"),
            ("2.0 STATE.md mentioning percent in prose", ["01"], lambda t: g.write(t.pl / "STATE.md", "# State\n\npercent: of the bundle sold\n"), "plan 01"),
            ("closed checklist only is a closed milestone", [], lambda t: g.write(t.pl / "ROADMAP.md", "# Roadmap\n\n- [x] Phase 1: A\n<details>\n<summary>✅ v1.0 — SHIPPED</summary>\n\n- [ ] Phase 5: Later (deferred)\n\n</details>\n"), "new-project"),
        ]
        for name, order, setup, want in cases:
            with self.subTest(name): self.run_case(order, setup, want)

    def test_property_never_routes_to_closed_phase(self):
        rnd = random.Random(3)
        for _ in range(60):
            ids = ["%02d" % i for i in range(1, 6)]
            t = Tree(order=ids)
            try:
                for i in ids:
                    s = rnd.choice(["none", "plan", "exec", "done", "skip", "block"])
                    if s in ("plan", "exec", "block"): t.plan(i)
                    if s == "exec": t.summary(i)
                    if s == "block": t.summary(i, status="blocked")
                    if s == "done": t.approve(i)
                    if s == "skip": t.skip(i)
                if rnd.random() < .5: t.active(rnd.choice(ids))
                v, p, _ = g.route(t.pl)
                if p:
                    self.assertNotIn(g.phase_state(t.pl, p), ("complete", "skipped"))
                    act = g.mstate(t.pl).get("active")
                    if act:
                        ap = g.find(t.pl, act)
                        if g.phase_state(t.pl, ap) not in ("complete", "skipped"): self.assertEqual(p.id, ap.id, "open active pointer must win")
            finally: t.cleanup()


class PlanParser(unittest.TestCase):
    """R3: the only reader of plan text. 10 reports in 1.x came from per-command regexes."""
    def parse(self, body, ph="03"):
        t = Tree(order=[ph]); self.t = t
        return g.parse_plan(t.plan(ph, body=body), g.PhaseId(ph))
    def tearDown(self): getattr(self, "t", None) and self.t.cleanup()

    def test_task_mentions_in_code_are_not_tasks(self):
        body = PLAN.format(ph="03", pp="01", deps="[]") + "\nCommit as `feat(NN-MM): <task>`.\n```\n<task>\nexample\n</task>\n```\n"
        p = self.parse(body)
        self.assertEqual(len(p.tasks), 1); self.assertEqual(p.errors, [])

    def test_task_tag_in_prose_is_named_not_counted(self):
        p = self.parse(PLAN.format(ph="03", pp="01", deps="[]") + "\nThe placeholder <task name> goes here.\n")
        self.assertEqual(len(p.tasks), 1)
        self.assertTrue(any("stray" in e for e in p.errors), p.errors)

    def test_tasks_container_ok(self):
        p = self.parse(PLAN.format(ph="03", pp="01", deps="[]").replace("<task name", "<tasks>\n<task name").replace("</task>", "</task>\n</tasks>"))
        self.assertEqual(len(p.tasks), 1); self.assertEqual(p.errors, [])

    def test_none_files_are_not_paths(self):
        p = self.parse(PLAN.format(ph="03", pp="01", deps="[]").replace("src/03_01.txt", "(none: run only)"))
        self.assertEqual(p.files, [])

    def test_cross_phase_ref_keeps_its_phase(self):
        p = self.parse(PLAN.format(ph="03", pp="02", deps='["13-03", "20.2.1-04", "01"]'))
        self.assertEqual([str(d) for d in p.depends], ["13-03", "20.2.1-04", "03-01"])

    def test_nested_estimate_and_empty_requirements(self):
        fm = g.yaml_lite("estimate:\n  tokens: 70000\nrequirements: []\ndepends_on:\n  - 01\n  - 02\n")
        self.assertEqual(fm["estimate"]["tokens"], "70000"); self.assertEqual(fm["requirements"], []); self.assertEqual(fm["depends_on"], ["01", "02"])

    def test_agent_verify_kind_and_inline_code_in_command(self):
        p = self.parse(PLAN.format(ph="03", pp="01", deps="[]").replace("<verify>test -f src/03_01.txt</verify>",
                       '<verify kind="agent">press play in the Moss editor</verify>\n<verify>grep -q `echo x` f</verify>'))
        self.assertEqual(p.tasks[0].verifies, [("agent", "press play in the Moss editor"), ("shell", "grep -q `echo x` f")])

    def test_legacy_automated_is_an_error(self):
        p = self.parse(PLAN.format(ph="03", pp="01", deps="[]").replace("<verify>test", "<verify><automated>test").replace("</verify>", "</automated></verify>"))
        self.assertTrue(any("automated" in e for e in p.errors))

    def test_lint_unknown_deps(self):
        t = Tree(order=["06", "08"]); self.t = t
        t.plan("06")
        t.plan("08", "07", deps='["06"]')
        t.plan("08", "01", deps='["06-01"]')
        buf = io.StringIO()
        with redirect_stdout(buf), self.assertRaises(SystemExit): g.cmd_lint(t.pl, g.find(t.pl, "08"))
        out = buf.getvalue()
        self.assertIn("08-07: depends_on 08-06 — no such plan", out)
        self.assertNotIn("08-01", out, "a dependency on another phase's plan is ordered by the roadmap, not refused")

    def test_corpus(self):
        root = os.environ.get("GSDF_CORPUS")
        if not root: self.skipTest("set GSDF_CORPUS=<dir> to parse every real PLAN.md under it")
        n = 0
        for f in Path(root).rglob("*-PLAN.md"):
            if any(x in f.parts for x in ("node_modules", "build", ".git")): continue
            m = __import__("re").match(r"^(\d+(?:\.\d+)*)-\d+-PLAN\.md$", f.name)
            if not m: continue
            ph = m.group(1)
            p = g.parse_plan(f, g.PhaseId(ph)); n += 1
            for k in p.tasks:
                for x in k.files: self.assertFalse(x.startswith("(none"), f)
        print("\ncorpus: parsed %d plans" % n)


class Args(unittest.TestCase):
    """R4: --help and bad flags never write anything."""
    def test_help_and_bogus_flags_write_nothing(self):
        t = Tree(order=["01"]); t.plan("01")
        try:
            before = t.snapshot()
            paths = [["next"], ["state"], ["note"], ["defer"], ["check"], ["phase"], ["phase", "list"], ["phase", "dir"], ["phase", "start"],
                     ["phase", "advance"], ["phase", "skip"], ["plans"], ["waves"], ["lint"], ["context"], ["tryit"], ["verify"], ["iter"], ["iter", "log"], ["quick"], ["cfg"], ["init"],
                     ["migrate"], ["bug"], ["bugs"], ["commit-check"], ["update"], ["rebuild"], ["rules"], ["milestone"], ["kit"], ["core"]]
            for p in paths:
                code, out = t.cli(*p, "--help")
                self.assertEqual(code, 0, "%s --help: %s" % (p, out[:200]))
                code, _ = t.cli(*p, "--bogus-flag")
                self.assertNotEqual(code, 0, "%s --bogus-flag must fail" % p)
            self.assertEqual(t.snapshot(), before, "a --help or a bad flag changed files")
        finally: t.cleanup()


class Verify(unittest.TestCase):
    """R5: every key accounted for, run from the project root, agent steps recorded not shelled."""
    def test_every_step_accounted_and_root_cwd(self):
        t = Tree(order=["01"])
        try:
            g.save_config(t.pl, {"verify": {"build": "true", "where": "test \"$(pwd -P)\" = \"%s\"" % t.root.resolve(),
                                            "editor": {"agent": "open the editor and press play"}, "release": {"skip": "milestone only"},
                                            "bad": ["not", "a", "command"]}})
            (t.root / "sub").mkdir()
            code, out = t.cli("verify", "01", cwd=t.root / "sub")
            for k in ("PASS build", "PASS where", "AGENT editor", "SKIP release", "FAIL bad"): self.assertIn(k, out)
            self.assertEqual(code, 1)
            cfg = g.config(t.pl); cfg["verify"].pop("bad"); g.save_config(t.pl, cfg)
            code, out = t.cli("verify", "01")
            self.assertEqual(code, 0, out); self.assertIn("1 agent step(s) for you: editor", out, "an agent step is handed to Claude, by name")
        finally: t.cleanup()

    def test_failure_is_quiet_with_log(self):
        t = Tree(order=["01"])
        try:
            g.save_config(t.pl, {"verify": {"noisy": "for i in $(seq 500); do echo line $i; done; echo 'error: boom'; exit 1"}})
            code, out = t.cli("verify", "01")
            self.assertEqual(code, 1); self.assertIn("error: boom", out); self.assertLess(len(out.splitlines()), 50)
            self.assertIn("line 1\n", (t.pl / "logs" / "verify-noisy.log").read_text())
        finally: t.cleanup()

class Limits(unittest.TestCase):
    """REQ-51: a step's time limit stops the step AND everything it started, in every shape a
    command can start work. Before run_limited, subprocess.run killed only the shell and then
    waited without a limit for a grandchild holding the output pipe (a 900 s limit ran 4614 s)."""
    LIMIT = 2
    # Time `python3 bin/gsdf verify 01` takes for a step `true`: slowest of 10 runs on this Mac,
    # 2026-12-10, was 0.072 s; x5 (the margin rule in bin/gsdf) = 0.36 s, rounded up to a second.
    SPAWN_SLACK_S = 1
    UNIT = "sh unit.sh"        # records its pid in ./pids, then becomes `sleep 30` (exec keeps the pid)

    def tree(self, config):
        t = Tree(order=["01"])
        g.write(t.root / "unit.sh", "echo $$ >> pids\nexec sleep 30\n")
        g.save_config(t.pl, config)
        return t

    def alive(self, pids):
        out = []
        for pid in pids:
            try: os.kill(pid, 0); out.append(pid)
            except ProcessLookupError: pass
            except PermissionError: out.append(pid)
        return out

    def leftovers(self, roots):
        pids = []
        for r in roots:
            f = r / "pids"
            if f.exists(): pids += [int(x) for x in f.read_text().split()]
        for _ in range(20):                      # launchd reaps orphans; give it up to 1 s
            left = self.alive(pids)
            if not left: break
            time.sleep(0.05)
        for pid in left: os.kill(pid, signal.SIGKILL)
        return pids, left

    def run_case(self, step, plan_check=None, red=False, ignores_term=False, extra_roots=()):
        t = self.tree({"verify": {} if plan_check else {"hang": step}, "verify_timeout": self.LIMIT})
        try:
            if plan_check:
                t.plan("01", body=PLAN.format(ph="01", pp="01", deps="[]").replace("test -f src/01_01.txt", plan_check))
            args = ("red", "01-01") if red else (("verify", "01", "--plans") if plan_check else ("verify", "01"))
            t0 = time.monotonic(); code, out = t.cli(*args); secs = time.monotonic() - t0
            self.assertLess(secs, self.LIMIT + g.STOP_GRACE_S + self.SPAWN_SLACK_S, "took %.1f s; output:\n%s" % (secs, out))
            if not ignores_term: self.assertLess(secs, self.LIMIT + 3, "SIGTERM should have ended it: %.1f s" % secs)
            pids, left = self.leftovers((t.root, *extra_roots))
            self.assertTrue(pids, "the unit never started")
            self.assertEqual(left, [], "still running after the limit: %s" % left)
            self.assertNotIn("done", [l.strip() for l in out.splitlines()])
            return code, out
        finally: t.cleanup()

    def named(self, code, out, what="hang"):
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL %s: stopped at its %d s limit (verify_timeout)" % (what, self.LIMIT), out)

    def test_direct_child(self): self.named(*self.run_case("%s; echo done" % self.UNIT))
    def test_background_child_holding_the_pipe(self):
        self.named(*self.run_case("(%s; echo done) & echo started" % self.UNIT))
    def test_background_child_detached_from_the_pipe(self):
        # the shell exits 0 at once: the step passes, but the leftover must still be gone
        t = self.tree({"verify": {"hang": "(%s; echo done) >/dev/null 2>&1 & while [ ! -s pids ]; do sleep 0.05; done; echo started" % self.UNIT}, "verify_timeout": self.LIMIT})
        try:
            t0 = time.monotonic(); code, out = t.cli("verify", "01"); secs = time.monotonic() - t0
            self.assertLess(secs, self.LIMIT + self.SPAWN_SLACK_S, out)
            pids, left = self.leftovers((t.root,))
            self.assertTrue(pids, "the unit never started")
            self.assertEqual(left, [], "detached leftover survived the step: %s" % left)
        finally: t.cleanup()
    def test_rebuild_keeps_what_it_started_after_a_normal_end(self):
        # 2026-12-11 report: a project's rebuild starts `nohup php artisan serve &` and must leave it serving; clearing
        # the group after a normal end (right for checks) killed it. A build that installs may start a server.
        t = self.tree({"rebuild": "(%s) >/dev/null 2>&1 & while [ ! -s pids ]; do sleep 0.05; done; echo up" % self.UNIT})
        try:
            code, out = t.cli("rebuild"); self.assertEqual(code, 0, out)
            pids = [int(x) for x in (t.root / "pids").read_text().split()]
            time.sleep(0.3)
            self.assertEqual(self.alive(pids), pids, "the server the rebuild started is gone")
        finally:
            for pid in self.alive([int(x) for x in (t.root / "pids").read_text().split()] if (t.root / "pids").exists() else []): os.kill(pid, signal.SIGKILL)
            t.cleanup()
    def test_release_is_its_own_command(self):
        """A plugin's rebuild installs the tuning build while a phase is open; approve installs the release
        with `gsdf rebuild --release`, which runs `release` and never `rebuild`."""
        t = self.tree({"rebuild": "echo tune > which", "release": "echo release > which"})
        try:
            code, out = t.cli("rebuild", "--release"); self.assertEqual(code, 0, out)
            self.assertEqual((t.root / "which").read_text().strip(), "release")
            code, out = t.cli("rebuild"); self.assertEqual(code, 0, out)
            self.assertEqual((t.root / "which").read_text().strip(), "tune")
            g.save_config(t.pl, {"verify": {}, "rebuild": "true"})
            code, out = t.cli("rebuild", "--release"); self.assertEqual(code, 0, out)
            self.assertIn("no separate release build", out, "without `release`, the rebuild is the release")
        finally: t.cleanup()
    def test_grandchild_through_a_nested_shell(self):
        self.named(*self.run_case("""bash -c 'bash -c "%s; echo done"'""" % self.UNIT))
    # Report #5f2d: Playwright starts its web server in a session of its own, so a signal to the step's group missed it.
    OWN_SESSION = """%s -c "import subprocess,time; subprocess.Popen(['sh','unit.sh'], start_new_session=True); time.sleep(30)" """ % shlex.quote(sys.executable)
    def test_child_in_a_session_of_its_own(self):
        self.named(*self.run_case(self.OWN_SESSION))
    def test_child_in_a_session_of_its_own_when_gsdf_is_stopped(self):
        t = self.tree({"verify": {"unit": self.OWN_SESSION}, "verify_timeout": 60})
        try:
            gs = subprocess.Popen([sys.executable, str(BIN), "verify", "01"], cwd=t.root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  env=dict(os.environ, GSDF_BUGLOG=str(t.root / "bugs.jsonl")))
            for _ in range(100):
                if (t.root / "pids").exists() and (t.root / "pids").read_text().strip(): break
                time.sleep(0.05)
            gs.send_signal(signal.SIGINT); gs.wait(timeout=g.STOP_GRACE_S + self.SPAWN_SLACK_S)
            pids, left = self.leftovers((t.root,))
            self.assertTrue(pids, "the unit never started"); self.assertEqual(left, [])
        finally: t.cleanup()
    def test_child_ignoring_sigterm(self):
        self.named(*self.run_case('trap "" TERM; %s; echo done' % self.UNIT, ignores_term=True))
    def test_plan_check_under_verify_plans(self):
        code, out = self.run_case(None, plan_check="%s; echo done" % self.UNIT)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL plan 01: stopped at its %d s limit (verify_timeout)" % self.LIMIT, out)
        self.assertIn("sh unit.sh", out)
    def test_ctrl_c_and_a_closed_terminal_stop_everything(self):
        # Deferred 2026-12-10 as "needs a person": Ctrl-C sends SIGINT, closing the terminal SIGHUP. Both must stop the
        # check and everything it started, as SIGTERM does.
        for sig in (signal.SIGINT, signal.SIGHUP):
            t = self.tree({"verify": {"unit": self.UNIT}, "verify_timeout": 60})
            try:
                env = dict(os.environ, GSDF_BUGLOG=str(t.root / "bugs.jsonl"))
                gs = subprocess.Popen([sys.executable, str(BIN), "verify", "01"], cwd=t.root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(100):
                    if (t.root / "pids").exists() and (t.root / "pids").read_text().strip(): break
                    time.sleep(0.05)
                gs.send_signal(sig)
                try: gs.wait(timeout=g.STOP_GRACE_S + self.SPAWN_SLACK_S)
                except subprocess.TimeoutExpired: gs.kill(); self.fail("gsdf ignored %s" % sig.name)
                pids, left = self.leftovers((t.root,))
                self.assertTrue(pids, "the unit never started")
                self.assertEqual(left, [], "%s left running: %s" % (sig.name, left))
            finally: t.cleanup()

    def test_nested_gsdf_is_stopped_with_its_children(self):
        inner = self.tree({"verify": {"unit": self.UNIT}, "verify_timeout": 60})
        try:
            step = "cd %s && %s %s verify 01" % (shlex.quote(str(inner.root)), shlex.quote(sys.executable), shlex.quote(str(BIN)))
            self.named(*self.run_case(step, extra_roots=(inner.root,)))
        finally: inner.cleanup()


class NoUnlimitedCalls(unittest.TestCase):
    """REQ-52: every subprocess call in bin/gsdf has a time limit whose number has a source."""
    LAUNCHERS = {"run_limited": 1, "spawn_detached": 1, "run_quiet": 3}      # name -> position of its timeout argument

    def problems(self, src):
        import ast
        tree = ast.parse(src); lines = src.splitlines()
        constants = {}                      # UPPER_CASE *_TIMEOUT[_S] names assigned at module level with a # comment
        for n in tree.body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                nm = n.targets[0].id
                if re.fullmatch(r"[A-Z][A-Z0-9_]*_TIMEOUT(_S)?", nm) and "#" in lines[n.lineno - 1]: constants[nm] = n.lineno
        # a constant may take its comment from the comment block directly above its assignment
        for n in tree.body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
               and re.fullmatch(r"[A-Z][A-Z0-9_]*_TIMEOUT(_S)?", n.targets[0].id) and n.targets[0].id not in constants \
               and n.lineno > 1 and lines[n.lineno - 2].lstrip().startswith("#"): constants[n.targets[0].id] = n.lineno
        bad = []
        def visit(node, fn_params, in_runner):
            for ch in ast.iter_child_nodes(node):
                p, r = fn_params, in_runner
                if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    p = {a.arg for a in ch.args.args + ch.args.kwonlyargs}; r = in_runner or ch.name in ("run_limited", "spawn_detached")
                if isinstance(ch, ast.Call): check(ch, p, r)
                visit(ch, p, r)
        def dotted(f):
            parts = []
            while isinstance(f, ast.Attribute): parts.append(f.attr); f = f.value
            if isinstance(f, ast.Name): parts.append(f.id)
            return ".".join(reversed(parts))
        def check(c, params, in_runner):
            name = dotted(c.func)
            if (name.startswith("subprocess.") and name not in ("subprocess.TimeoutExpired", "subprocess.SubprocessError")) \
               or re.fullmatch(r"os\.(system|popen|exec\w*|spawn\w*)", name):
                if not in_runner and not name.startswith("subprocess.PIPE"): bad.append("bin/gsdf:%d: %s(...) outside run_limited/spawn_detached" % (c.lineno, name))
                return
            pos = self.LAUNCHERS.get(name)
            if pos is None: return
            t = next((k.value for k in c.keywords if k.arg == "timeout"), c.args[pos] if len(c.args) > pos else None)
            if t is None: bad.append("bin/gsdf:%d: %s(...) has no timeout" % (c.lineno, name)); return
            if isinstance(t, ast.Name) and (t.id in constants or t.id in params and t.id == "timeout"): return
            if isinstance(t, ast.Call) and dotted(t.func) == "setting" and len(t.args) == 2 \
               and isinstance(t.args[1], ast.Constant) and str(t.args[1].value).endswith("_timeout"): return
            bad.append("bin/gsdf:%d: %s(...) timeout %s is not a commented *_TIMEOUT constant, a *_timeout setting or a pass-through parameter" % (c.lineno, name, ast.unparse(t)))
        visit(tree, set(), False)
        return bad

    def test_every_subprocess_call_has_a_time_limit(self):
        bad = self.problems(BIN.read_text())
        self.assertEqual(bad, [], "calls without a sourced limit:\n" + "\n".join(bad))

    def test_the_check_can_fail(self):
        """Rule 8: the check names a call with no limit, a bare subprocess call, and a limit with no source."""
        src = ("import subprocess\nA_TIMEOUT = 5\nB_TIMEOUT = 5  # measured\n"
               "def run_limited(a, timeout): subprocess.Popen(a)\n"
               "def f(x):\n    subprocess.run(x)\n    run_limited(x)\n    run_limited(x, A_TIMEOUT)\n    run_limited(x, 30)\n    run_limited(x, B_TIMEOUT)\n")
        bad = self.problems(src)
        self.assertEqual(sorted(int(b.split(":")[1]) for b in bad), [6, 7, 8, 9], bad)


class Gates(unittest.TestCase):
    def test_blocked_names_the_plan_and_both_ways_on(self):
        # Report #3514: a partial the owner had accepted (an outside blocker) kept the phase 'blocked' with only
        # "re-plan it" on offer; --supersede already moves it on, but nothing said so.
        t = Tree(order=["01"])
        try:
            t.plan("01"); g.write(g.find(t.pl, "01").dir / "01-01-SUMMARY.md", "---\nstatus: partial\n---\n# S\n")
            code, out = t.cli("next")
            self.assertIn("blocked 01", out); self.assertIn("01-01 is partial", out)
            self.assertIn("finish it in this session", out); self.assertIn("/gsdf:plan 01 if the plan itself is wrong", out)
            g.write(g.find(t.pl, "01").dir / "01-01-SUMMARY.md", "---\nstatus: complete\n---\n# S\nfinished in the session\n")
            self.assertNotIn("blocked", t.cli("next")[1], "finishing the plan in the session unblocks the phase")
        finally: t.cleanup()

    def test_commit_hook_reads_every_message_part(self):
        t = Tree(order=["01"])
        try:
            cases = [('git commit -m "x\n\nCo-Authored-By: Claude"', 2), ("git commit -m 'fix the knob' -m 'Co-Authored-By: Claude <noreply@anthropic.com>'", 2),
                     ("git commit -m \"$(cat <<'EOF'\nfix the knob\n\nCo-Authored-By: Claude\nEOF\n)\"", 2), ("git commit -m 'fix the knob, faster meters'", 0),
                     ("git add .claude/agents && git commit -m 'agents get shorter'", 0), ("git commit --message='Fixed it'", 2),
                     ("git commit -m'feat: x'", 2), ("git commit --amend --no-edit", 0), ("git status", 0),
                     # 2026-12-11: a heredoc in a LATER command is not the commit's message
                     ("git commit -q -m \"gsdf 2.3.1\" && git tag v2.3.1 && cat > notes.md <<'EOF'\n## Changed\n- two\nEOF", 0),
                     ("git commit -F - <<'EOF'\nfix the knob\n\nCo-Authored-By: Claude\nEOF", 2),
                     # 2026-12-20: -m bundled with other short flags (-qm, -am, -qam, -qmText) is still the message
                     ("git commit -qm 'fix the knob'", 0), ("git commit -qm 'Co-Authored-By: Claude'", 2), ("git commit -am 'feat: x'", 2),
                     ("git add -A; git commit -qam 'fix the knob'", 0), ("git commit -qm'Fixed it'", 2), ("git commit -q 'not a message' -m 'ok then'", 0),
                     # 2026-12-20: a later command whose text shlex can't split (an apostrophe in a heredoc) was judged as the message
                     ("git commit -m \"tuning panel in\" 2>&1 | tail -1; cat >> ~/.claude/notes.md <<'EOF'\nit hasn't been tried\nEOF", 0)]
            for cmd, want in cases:
                r = subprocess.run([sys.executable, str(BIN), "hook", "commit"], input=json.dumps({"cwd": str(t.root), "tool_input": {"command": cmd}}), capture_output=True, text=True)
                self.assertEqual(r.returncode, want, cmd)
            g.save_mstate(t.pl, {"active": "01", "mode": "iterate"})
            self.assertTrue(any("once per phase" in x for x in g.commit_problems("fix the knob", t.pl)), "no commits mid-iterate")
        finally: t.cleanup()

    def test_a_hook_this_version_dropped_does_nothing(self):
        """2026-12-20: after the 3.0 install, an open session still ran 2.x's `gsdf hook context` after every tool
        call, and argparse refused the name: a blocking error on every call until a restart."""
        for name in ("context", "anything-new"):
            r = subprocess.run([sys.executable, str(BIN), "hook", name], input='{"session_id": "x"}', capture_output=True, text=True, timeout=30)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), name)

    def test_commit_hook_judges_the_repo_git_commits_in(self):
        """Session cwd in a project mid-plan; the command commits in ANOTHER repo (cd / git -C /
        pushd / a subshell). The hook must judge that repo's mode, not the session's."""
        busy, other = Tree(order=["01"]), Tree(order=["01"])
        try:
            g.save_mstate(busy.pl, {"active": "01", "mode": "plan"})
            g.save_mstate(other.pl, {"active": None, "mode": "quick"})
            o = shlex.quote(str(other.root)); b = shlex.quote(str(busy.root))
            cases = [("cd %s && git commit -m 'fix the knob'" % o, 0), ("git -C %s commit -m 'fix the knob'" % o, 0),
                     ("(cd %s && git add -A && git commit -m 'fix the knob')" % o, 0), ("pushd %s && git commit -m 'fix the knob'" % o, 0),
                     ("cd %s; git commit -m 'fix the knob'" % o, 0),
                     ("git commit -m 'fix the knob'", 2), ("cd %s && git commit -m 'fix the knob'" % b, 2),
                     ("cd %s && ls && cd %s && git commit -m 'fix the knob'" % (o, b), 2),
                     # only a real commit counts: text that mentions one is data
                     ("python3 - <<'EOF'\nprint('git add -A && git commit -m x')\nEOF", 0),
                     ("echo 'then run git commit -m x'", 0), ("grep -n 'git commit' notes.md", 0),
                     ("GIT_AUTHOR_NAME=me git commit -m 'fix the knob'", 2)]
            for cmd, want in cases:
                r = subprocess.run([sys.executable, str(BIN), "hook", "commit"], input=json.dumps({"cwd": str(busy.root), "tool_input": {"command": cmd}}), capture_output=True, text=True)
                self.assertEqual(r.returncode, want, cmd + "\n" + r.stderr)
        finally: busy.cleanup(); other.cleanup()

    def test_kit_tools_never_modify_an_installed_tool(self):
        """macOS App Management refuses any change to a downloaded .app, even chmod. Running
        `gsdf kit tools` again must leave the installed tool alone, not re-extract over it."""
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            i = zipfile.ZipInfo("pluginval.app/Contents/MacOS/pluginval"); i.external_attr = 0o755 << 16
            z.writestr(i, "#!/bin/sh\n")
        url = "https://example.invalid/v1/pluginval_macOS.zip"
        with tempfile.TemporaryDirectory() as t:
            tools = Path(t) / "tools"
            where, fresh = g.install_tool(tools, "pluginval", url, lambda u: buf.getvalue())
            self.assertTrue(fresh and g.find_program(where, "pluginval"))
            real_chmod, real_extract = os.chmod, zipfile.ZipFile.extract
            def guarded(fn):
                def inner(*a, **k):
                    if str(where) in " ".join(str(x) for x in a): raise PermissionError(1, "Operation not permitted")
                    return fn(*a, **k)
                return inner
            os.chmod = guarded(real_chmod); zipfile.ZipFile.extract = guarded(real_extract)
            try:
                again, fresh2 = g.install_tool(tools, "pluginval", url, lambda u: self.fail("must not download again"))
            finally: os.chmod, zipfile.ZipFile.extract = real_chmod, real_extract
            self.assertEqual((again, fresh2), (where, False))
            # a new pinned version goes to its own folder, never over the old one
            v2, f3 = g.install_tool(tools, "pluginval", url.replace("v1", "v2"), lambda u: buf.getvalue())
            self.assertTrue(f3 and v2 != where and g.find_program(where, "pluginval"))
            # a broken archive leaves nothing half-installed
            with self.assertRaises(g.GsdfError):
                g.install_tool(tools, "clap-validator", url.replace("pluginval", "cv"), lambda u: buf.getvalue())
            self.assertEqual(sorted(p.name for p in tools.iterdir() if p.name.startswith(".")), [])

    def test_nested_gsdf_in_a_check_does_not_deadlock(self):
        """A plan check that calls gsdf (e.g. `gsdf rebuild && gsdf kit validate`) runs inside a
        gsdf that holds the project lock; the inner gsdf must not wait on its own parent."""
        t = Tree(order=["01"])
        try:
            inner = "%s %s state >/dev/null && false" % (shlex.quote(sys.executable), shlex.quote(str(BIN)))
            t.plan("01", body=PLAN.format(ph="01", pp="01", deps="[]").replace("<verify>test -f src/01_01.txt</verify>", "<verify>%s</verify>" % inner))
            env = dict(os.environ, GSDF_BUGLOG=str(t.root / "b.jsonl"))
            try:
                r = subprocess.run([sys.executable, str(BIN), "verify", "01", "--plans"], cwd=t.root, capture_output=True, text=True, env=env, timeout=30)
            except subprocess.TimeoutExpired:
                self.fail("gsdf verify --plans deadlocked on a plan check that calls gsdf")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr); self.assertIn("FAIL plan 01", r.stdout)
            g.save_config(t.pl, {"verify": {"inner": "%s %s check" % (shlex.quote(sys.executable), shlex.quote(str(BIN)))}})
            try:
                r = subprocess.run([sys.executable, str(BIN), "verify", "01"], cwd=t.root, capture_output=True, text=True, env=env, timeout=30)
            except subprocess.TimeoutExpired:
                self.fail("gsdf verify deadlocked on a step that calls gsdf")
        finally: t.cleanup()

    def test_secret_guard(self):
        for path, bad in ((".env", True), ("a/.env.local", True), (".env.example", False), ("key.pem", True), ("README.md", False)):
            self.assertEqual(bool(g.hook_secret({"tool_name": "Read", "tool_input": {"file_path": path}})), bad, path)
        self.assertTrue(g.hook_secret({"tool_name": "Bash", "tool_input": {"command": "cat .env | grep KEY"}}))
        self.assertFalse(g.hook_secret({"tool_name": "Bash", "tool_input": {"command": "ls -la .env && git status"}}))

    def test_commit_rules(self):
        ok = "style guide gets product colours, header and footer"
        self.assertEqual(g.commit_problems(ok, None), [])
        for bad in ("feat(02): approve phase 02", "Added stuff", ok + "\n\nCo-Authored-By: Claude <noreply@anthropic.com>",
                    ok + " 🤖 Generated with Claude Code"):
            self.assertTrue(g.commit_problems(bad, None), bad)


class Commands(unittest.TestCase):
    """The bug log of 2026-12-04..08: each test covers the bug's family, not the one report."""

    def test_cfg_reaches_every_key_agents_need(self):
        """Verify steps and the preset could only be changed by hand-editing config.json, which is
        how keys got lost. Every one of them goes through `gsdf cfg` now."""
        t = Tree(order=["01"])
        try:
            g.save_config(t.pl, {"preset": "generic", "verify": {"build": "make"}, "rebuild": "make install"})
            self.assertEqual(t.cli("cfg", "verify.build")[1].strip(), "make")
            self.assertEqual(t.cli("cfg", "verify.build", "cmake", "--build", "build")[0], 0)
            self.assertEqual(t.cli("cfg", "verify.ear", "agent:", "listen", "to", "the", "tail")[0], 0)
            self.assertEqual(t.cli("cfg", "verify.release", "skip:", "milestone", "only")[0], 0)
            v = g.config(t.pl)["verify"]
            self.assertEqual(v, {"build": "cmake --build build", "ear": {"agent": "listen to the tail"}, "release": {"skip": "milestone only"}})
            self.assertEqual(t.cli("cfg", "verify.release", "remove")[0], 0)
            self.assertNotIn("release", g.config(t.pl)["verify"])
            code, out = t.cli("cfg", "verify"); self.assertEqual(code, 0); self.assertIn("build", out); self.assertIn("ear", out)
            self.assertNotEqual(t.cli("cfg", "verify.nothing")[0], 0, "reading a missing step says so")
            code, out = t.cli("cfg", "preset", "website"); self.assertEqual(code, 0, out)
            c = g.config(t.pl)
            self.assertEqual(c["preset"], "website"); self.assertEqual(c["rebuild"], "make install", "a preset never overwrites what is set")
            self.assertEqual(t.cli("cfg", "preset")[1].strip(), "website")
            code, out = t.cli("cfg", "preset", "nonsense"); self.assertNotEqual(code, 0); self.assertIn("website", out)
        finally: t.cleanup()

    def test_statusline_shows_claude_codes_own_context_number(self):
        def shown(ctx, **env):
            r = subprocess.run([sys.executable, str(BIN), "statusline"], input=json.dumps({"context_window": ctx}),
                               capture_output=True, text=True, timeout=20, env={**os.environ, **env})
            m = re.search(r"(\d+)%", r.stdout); return int(m.group(1)) if m else None
        # 77: a real Opus 5.6 session, 308K tokens of its 400K auto-compact window (shown as 92 before)
        for used in (0, 34, 77, 100):
            self.assertEqual(shown({"used_percentage": used, "remaining_percentage": 100 - used}), used)
        self.assertEqual(shown({"used_percentage": 34, "remaining_percentage": 66}, CLAUDE_CODE_AUTO_COMPACT_WINDOW="400000"), 34,
                         "the window is already in the number, never applied twice")
        r = subprocess.run([sys.executable, str(BIN), "statusline"], input="{}", capture_output=True, text=True, timeout=20)
        self.assertIn("gsdf " + g.VERSION, r.stdout)
        self.assertIsNone(shown({"used_percentage": None, "remaining_percentage": None}), "no number yet, no bar")

    def test_a_superseded_plans_checks_are_skipped_out_loud(self):      # report #bb2d
        t = Tree(order=["01"])
        try:
            t.plan("01"); t.summary("01", status="superseded"); t.plan("01", "02", body=PLAN.format(ph="01", pp="02", deps="[]").replace("test -f src/01_02.txt", "true")); t.summary("01", "02")
            code, out = t.cli("verify", "01", "--plans"); self.assertEqual(code, 0, out)
            self.assertIn("SKIP plan 01: superseded", out); self.assertIn("PASS plan 02", out)
        finally: t.cleanup()

    def test_free_text_commands_do_not_swallow_subcommands(self):
        t = Tree(order=["01"])
        try:
            self.assertEqual(t.cli("note", "DECISION: black ground everywhere")[0], 0, "a quoted sentence is one argument, many words")
            self.assertEqual(t.cli("defer", "phone", "layout", "later")[0], 0)
            before = (t.pl / "STATE.md").read_text()
            for cmd in ("note", "defer"):
                code, out = t.cli(cmd, "list"); self.assertEqual(code, 0, out)
                self.assertIn("black ground" if cmd == "note" else "phone layout", out)
                for word in ("show", "ls"): self.assertEqual(t.cli(cmd, word)[0], 0)
                self.assertNotEqual(t.cli(cmd, "oops")[0], 0, "a one-word %s is never a decision" % cmd)
            self.assertEqual((t.pl / "STATE.md").read_text(), before, "listing or refusing wrote STATE.md")
            code, out = t.cli("bug", "list"); self.assertNotEqual(code, 0); self.assertIn("gsdf bugs", out)
            self.assertFalse((t.root / "bugs.jsonl").exists())
        finally: t.cleanup()

    def test_a_deferred_item_can_be_settled(self):
        # The deferred list could only grow (2026-12-11: items settled long ago or retired with the Bench stayed).
        t = Tree(order=["01"])
        try:
            t.cli("defer", "phone", "layout", "later"); t.cli("defer", "tablet", "layout", "later")
            self.assertNotEqual(t.cli("defer", "--done", "layout", "--how", "shipped in quick 012")[0], 0, "two items match: refuse")
            self.assertNotEqual(t.cli("defer", "--done", "watch", "--how", "shipped in quick 012")[0], 0, "nothing matches")
            self.assertNotEqual(t.cli("defer", "--done", "phone")[0], 0, "--how is required")
            code, out = t.cli("defer", "--done", "phone", "--how", "shipped in quick 012"); self.assertEqual(code, 0, out)
            st = (t.pl / "STATE.md").read_text()
            dfr = g.section(st, "Deferred")
            self.assertNotIn("phone layout", dfr); self.assertIn("tablet layout", dfr)
            self.assertIn("phone layout later — shipped in quick 012", g.section(st, "Settled"))
            self.assertNotIn("phone layout", g.section(st, "Decisions"), "a settled item is history, not a decision for briefings")
        finally: t.cleanup()

    def test_long_commands_never_block_readers(self):
        t = Tree(order=["01"])
        try:
            t.plan("01"); g.save_config(t.pl, {"verify": {"ok": "true"}, "rebuild": "true"})
            holder = subprocess.Popen([sys.executable, "-c", "import fcntl,sys,time; f=open(sys.argv[1],'w'); fcntl.flock(f, fcntl.LOCK_EX); print('held', flush=True); time.sleep(30)", g.lock_path(t.pl)],
                                      stdout=subprocess.PIPE, text=True)
            try:
                self.assertEqual(holder.stdout.readline().strip(), "held")
                env = dict(os.environ, GSDF_BUGLOG=str(t.root / "bugs.jsonl"))
                for args in (["state"], ["check"], ["plans", "01"], ["context", "01"], ["cfg", "rebuild"], ["cfg"], ["phase", "list"],
                             ["iter", "list", "01"], ["quick"], ["waves", "01"], ["lint", "01"], ["tryit", "01"], ["note", "list"],
                             ["verify", "01"], ["verify", "01", "--plans"], ["rebuild"]):
                    try: subprocess.run([sys.executable, str(BIN), *args], cwd=t.root, capture_output=True, text=True, env=env, timeout=10)
                    except subprocess.TimeoutExpired: self.fail("`gsdf %s` waited for another gsdf's lock" % " ".join(args))
                with self.assertRaises(subprocess.TimeoutExpired, msg="writers must still wait for the lock"):
                    subprocess.run([sys.executable, str(BIN), "note", "DECISION:", "x", "y"], cwd=t.root, capture_output=True, env=env, timeout=3)
            finally: holder.kill(); holder.wait(); holder.stdout.close()
        finally: t.cleanup()

    def test_verify_plans_runs_a_shared_step_once(self):
        t = Tree(order=["01"])
        try:
            g.write(t.root / "build.sh", "echo run >> runs.log\n")
            g.write(t.root / "sub" / "x", "")
            g.save_config(t.pl, {"verify": {"build": "bash build.sh"}})
            checks = ["bash build.sh && test -f build.sh", "bash build.sh && cd sub && test -f x", "test -f build.sh && bash build.sh",
                      "bash build.sh && test -f missing"]
            for i, c in enumerate(checks, 1):
                t.plan("01", "%02d" % i, body=PLAN.format(ph="01", pp="%02d" % i, deps="[]").replace("test -f src/01_%02d.txt" % i, c))
            code, out = t.cli("verify", "01", "--plans")
            self.assertEqual(code, 1, out); self.assertIn("FAIL plan 04", out)
            self.assertEqual((t.root / "runs.log").read_text().count("run"), 1, "a step that passed in this run reran:\n" + out)
            for i in (1, 2, 3): self.assertIn("PASS plan %02d" % i, out)
        finally: t.cleanup()

    def test_secret_guard_blocks_reads_not_words(self):
        t = Path(tempfile.mkdtemp(prefix="gsdf-sec-"))
        try:
            (t / "server.key").write_text("k")
            def hook(cmd): return g.hook_secret({"tool_name": "Bash", "cwd": str(t), "tool_input": {"command": cmd}})
            self.assertTrue(hook("cat server.key"))
            self.assertTrue(hook("cat ./server.key | base64"))
            self.assertTrue(hook("cat .env | grep KEY"), "names that are always secret need no file on disk")
            self.assertTrue(hook("cat ~/.ssh/id_rsa"))
            for words in ("""python3 -c "print('ducker.key')" """, "grep -n ducker.key src/test.cpp", "ctest -R saturator.key",
                          "cat > t.cpp <<'EOF'\nauto k = ducker.key;\nEOF",
                          "python3 - <<'EOF'\nopen('t.py').write('assertIn(server.key)')\nEOF"):
                self.assertFalse(hook(words), words)
        finally: shutil.rmtree(t, ignore_errors=True)

class Migrate(unittest.TestCase):
    def _mig(self, roadmap, dirs, state=""):
        t = Tree(order=[]); g.write(t.pl / "ROADMAP.md", roadmap)
        for name, files in dirs.items():
            d = t.pl / "phases" / name; d.mkdir(parents=True)
            for f, body in files.items(): g.write(d / f, body)
        if state: g.write(t.pl / "STATE.md", state)
        code, out = t.cli("migrate", "--apply"); self.assertEqual(code, 0, out)
        self.assertEqual(t.cli("check")[0], 0, t.cli("check")[1])
        self.assertIn("nothing to migrate", t.cli("migrate")[1], "migrate must be idempotent")
        return t

    def test_checklist_only_roadmap_all_done(self):          # shape: a 1.x checklist-only roadmap
        t = self._mig("## Phases\n- [x] Phase 1: A (1/1) — done\n- [x] Phase 2: B — done\n",
                      {"01-a": {"01-01-PLAN.md": "x", "01-01-SUMMARY.md": "---\nstatus: complete\n---\n"}, "02-b": {"02-01-PLAN.md": "x", "02-01-SUMMARY.md": "x"}})
        try: self.assertEqual(t.next(), "milestone-done")
        finally: t.cleanup()

    def test_old_milestone_headings_and_orphans(self):       # shape: old milestones left in a 1.x roadmap
        rm = ("## Phases\n- [x] **Phase 1: Old** - shipped\n- [x] **Phase 18: Measure** - done\n- [ ] **Phase 22: Ear pass** - open\n"
              "- [x] **Phase 23: Face** - approved\n- [ ] **Phase 24: Next**\n\n### Phase 23: Face\nStatus: complete\n\n### Phase 24: Next\n**Goal:** g\n\n"
              "<details>\n\n### Phase 01: Old\n**Goal:** archived\n</details>\n")
        t = self._mig(rm, {"18-measure": {"18-01-PLAN.md": "x", "18-01-SUMMARY.md": "x"}, "22-ear-pass": {"22-01-PLAN.md": "x", "22-01-SUMMARY.md": "x"},
                           "MS-23-face": {"23-01-PLAN.md": "x", "23-01-SUMMARY.md": "x"}},
                      state="---\ncurrent_phase: 01\n---\n# State\n")
        try:
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], ["22", "23", "24"], "history out, open orphan in, in checklist order")
            self.assertTrue((t.pl / "milestones" / "migrated-phases" / "18-measure").is_dir())
            self.assertIn("Phase 01: Old", (t.pl / "milestones" / "migrated-roadmap-history.md").read_text())
            self.assertEqual(g.mstate(t.pl).get("active"), "", "a pointer at an archived phase must not survive")
            self.assertEqual(t.next(), "iterate 22")
        finally: t.cleanup()

    SHIPPED_HISTORY = ("# Roadmap\n\n## Milestones\n\n- ✅ **v1.0 MVP** — Phases 1-8 (shipped)\n\n## Phases\n\n"
        "<details>\n<summary>✅ v1.0 MVP (Phases 1-8) — SHIPPED</summary>\n\n- [x] Phase 1: Foundation (4 plans)\n"
        "- [ ] Phase 5: Performance and Launch (deferred — PERF-01..04 pending)\n- [x] Phase 6: Homepage (2 plans)\n\n</details>\n\n"
        "### Standalone Phases\n\n- [x] Phase 14: Bug Report Page (2 plans) — 2026-03-19\n"
        "- [x] Phase 1 (standalone): Product Categories (7 plans) — 2026-04-08\n\n"
        "<details>\n<summary>✅ v6.0 Theme Independence (Phases 30-32) — SHIPPED 2026-08-04</summary>\n\n"
        "- [x] Phase 32: Backup and Retire Divi (6/6 plans) — completed 2026-08-04\n\n</details>\n\n"
        "### Phase 1 (standalone): product categories\n\n**Goal:** g\n\n## Next Milestone\n\nNot yet defined.\n")

    def test_shipped_checklist_history_is_a_closed_milestone(self):   # shape: a real website project, 2026-12-08
        t = self._mig(self.SHIPPED_HISTORY, {}, state="---\nphase: 32\npercent: 100\n---\n# State\n")
        try:
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], [], "finished history and deferred items of shipped milestones are not current work")
            self.assertEqual(g.mstate(t.pl).get("active"), "", "a pointer at a finished phase must not survive")
            self.assertEqual(t.next(), "new-project")
        finally: t.cleanup()

    def test_open_checklist_items_become_phases_once(self):
        rm = ("# Roadmap\n\n<details>\n<summary>v2.0 (in progress)</summary>\n\n- [x] Phase 1: Old\n- [x] Phase 1 (standalone): Older\n"
              "- [ ] Phase 3: Open in an unshipped block\n\n</details>\n\n- [ ] Phase 4: Open\n- [x] Phase 2: Done with a dir\n")
        t = self._mig(rm, {"02-done": {"02-01-PLAN.md": "x", "02-01-SUMMARY.md": "---\nstatus: complete\n---\n"}})
        try:
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], ["03", "04", "02"], "open items and finished ones with work on disk; no duplicate 01")
            self.assertEqual(t.next(), "plan 03")
        finally: t.cleanup()

    def test_open_checklist_item_without_heading_next_to_headings(self):
        rm = "# Roadmap\n\n- [x] Phase 1: A\n- [ ] Phase 2: B\n- [ ] Phase 3: C\n\n## Phase 03: C\n**Goal:** g\n"
        t = self._mig(rm, {})
        try:
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], ["02", "03"], "open work listed only in the checklist is kept, in checklist order")
        finally: t.cleanup()

    def test_same_id_open_twice_is_a_conflict(self):
        t = Tree(order=[])
        try:
            g.write(t.pl / "ROADMAP.md", "# Roadmap\n\n- [ ] Phase 1: A\n- [ ] Phase 1 (standalone): B\n")
            before = t.snapshot()
            code, out = t.cli("migrate", "--apply")
            self.assertNotEqual(code, 0, out); self.assertIn("CONFLICT", out)
            self.assertEqual(t.snapshot(), before, "a conflict changes nothing")
        finally: t.cleanup()

    def test_legacy_verify_leftovers_are_cleaned_in_every_plan(self):
        # Reports #7d8c, #8a92, #df2b (a 1.x project, 2026-12): migrate unwrapped <automated> only in plans with no SUMMARY,
        # left <human-check> inside <verify> and kept 1.x's escaped &amp;&amp;, so `verify --plans` ran them as broken shell.
        t = Tree(order=["17"])
        try:
            t.plan("17"); d = g.find(t.pl, "17").dir
            body = PLAN.format(ph="17", pp="01", deps="[]").replace(
                "<verify>test -f src/17_01.txt</verify>",
                "<verify><automated>test -d src &amp;&amp; test -f src/17_01.txt</automated>\n<human-check>listen: no click</human-check></verify>")
            g.write(d / "17-01-PLAN.md", body); g.write(d / "17-01-SUMMARY.md", "---\nstatus: complete\n---\n")
            code, out = t.cli("migrate", "--apply"); self.assertEqual(code, 0, out)
            text = (d / "17-01-PLAN.md").read_text()
            self.assertIn("<verify>test -d src && test -f src/17_01.txt</verify>", text)
            self.assertIn('<verify kind="agent">listen: no click</verify>', text)
            for left in ("<automated>", "<human-check>", "&amp;"): self.assertNotIn(left, text)
            self.assertIn("nothing to migrate", t.cli("migrate")[1], "idempotent")
        finally: t.cleanup()

    def test_an_open_phase_is_not_history_because_an_older_milestone_reused_its_number(self):
        # Report #9822 (moss, 2026-12-19): open phases 11-13 were archived, older milestones had finished 11-13 of their own.
        t = Tree(order=[])
        try:
            for d in ("v2.0/11-juice", "v2.1/11-push", "v2.0/12-light", "v2.0/09-menus"): (t.pl / "milestones" / d).mkdir(parents=True)
            g.write(t.pl / "ROADMAP.md", "# Roadmap\n\n- [x] **Phase 9: Menus**\n- [ ] **Phase 11: The first packs**\n\n### Phase 9: Menus\n**Goal:** g\n\n"
                    "### Phase 11: The first packs\n**Goal:** g\n\n### Phase 12: The proof\n**Goal:** in no checklist, and not the archived 12\n")
            code, out = t.cli("migrate", "--apply"); self.assertEqual(code, 0, out)
            self.assertEqual([str(p.id) for p in g.phases(t.pl)], ["11", "12"], "open work stays, the finished 09 goes")
            self.assertIn("**Goal:** in no checklist", (t.pl / "ROADMAP.md").read_text(), "with its text, not a bare heading")
            self.assertIn("nothing to migrate", t.cli("migrate")[1])
        finally: t.cleanup()

    def test_the_removed_protect_step_leaves_old_plan_checks(self):
        # Report #64fa: 3.0 removed `gsdf protect`; plans written under 2.x still chain it into their checks.
        for old, new in (("ctest -R a && gsdf protect status | grep -q 'protected files unchanged' && git diff --quiet", "ctest -R a && git diff --quiet"),
                         ("ctest -R a && gsdf protect status", "ctest -R a"), ("gsdf protect status && ctest -R a", "ctest -R a")):
            self.assertEqual(g.legacy_verify_clean("<verify>%s</verify>" % old), "<verify>%s</verify>" % new)
        prose = "<action>run gsdf protect status && go</action>"
        self.assertEqual(g.legacy_verify_clean(prose), prose)

    def test_1x_project_becomes_clean(self):
        t = Tree(order=[])
        try:
            g.write(t.pl / "ROADMAP.md", "# Roadmap\n\n- [x] **Phase 1: Base**\n- [ ] **Phase 2.1: Look**\n\n### Phase 1: Base\n**Goal:** g\n\n### **Phase 2.1: Look**\n**Goal:** g\n\n### Phase 27: Face\n**Goal:** g\n")
            d = t.pl / "phases" / "2.1-look"; d.mkdir()
            (t.pl / "phases" / "02.1-look").symlink_to(d)
            g.write(d / "2.1-01-PLAN.md", PLAN.format(ph="2.1", pp="01", deps="[]").replace("<verify>test", "<verify><automated>test").replace("</verify>", "</automated></verify>"))
            m = t.pl / "phases" / "MS-27-face"; m.mkdir(); g.write(m / "27-01-PLAN.md", PLAN.format(ph="27", pp="01", deps="[]")); g.write(m / "27-01-SUMMARY.md", "---\nstatus: done\n---\n")
            b = t.pl / "phases" / "01-base"; b.mkdir(); g.write(b / "01-UAT.md", "status: passed\n")
            g.write(t.pl / "STATE.md", "---\ncurrent_phase: 2.1\npercent: 40\n---\n# State\n\n## Decisions\n- keep\n")
            g.save_config(t.pl, {"verify": {"build": "true"}, "project_code": "MS"})
            code, out = t.cli("migrate"); self.assertEqual(code, 0, out); self.assertIn("Dry run", out)
            self.assertTrue((t.pl / "phases" / "2.1-look").exists(), "dry run must not change anything")
            code, out = t.cli("migrate", "--apply"); self.assertEqual(code, 0, out)
            self.assertEqual(t.cli("check")[0], 0, t.cli("check")[1])
            self.assertEqual(t.next(), "execute 02.1")
            self.assertEqual(t.cli("lint", "02.1")[0], 0, t.cli("lint", "02.1")[1])
            self.assertIn("- keep", (t.pl / "STATE.md").read_text())
            self.assertNotIn("percent", (t.pl / "STATE.md").read_text())
            self.assertEqual(t.cli("migrate")[1].strip(), "nothing to migrate — this project is already in the 2.0 format")
        finally: t.cleanup()


class Restructure(unittest.TestCase):
    """Changing a roadmap after work began: waiting on another project, retiring a phase's old
    work, superseding plans that never ran -- each through gsdf, never by hand."""

    def test_waits_for_another_projects_phase(self):
        up, down = Tree(order=["01", "02"]), Tree(order=["01", "02"])
        try:
            rel = os.path.relpath(up.root, down.root)
            t = g.read(down.pl / "ROADMAP.md").replace("**Goal:** goal of 01\n", "**Goal:** goal of 01\n**Waits for**: %s 02\n" % rel)
            g.write(down.pl / "ROADMAP.md", t)
            v, p, why = g.route(down.pl)
            self.assertEqual((v, str(p.id)), ("waiting", "01")); self.assertIn("02", why)
            code, out = down.cli("next"); self.assertEqual(out.strip().splitlines()[0], "waiting 01")
            up.approve("01")
            self.assertEqual(down.next(), "waiting 01", "02 over there is not approved yet")
            up.approve("02")
            self.assertEqual(down.next(), "plan 01")
            up.skip("02"); self.assertEqual(down.next(), "plan 01", "skipped counts as done")
            # work already under way is never stopped by a wait
            g.write(down.pl / "ROADMAP.md", t); shutil.rmtree(up.dir("02")); down.plan("01"); down.active("01")
            self.assertEqual(down.next(), "execute 01")
            # check names a wait that points nowhere
            g.write(down.pl / "ROADMAP.md", t.replace("%s 02" % rel, "../no-such-project 02"))
            code, out = down.cli("check"); self.assertNotEqual(code, 0); self.assertIn("no-such-project", out)
            g.write(down.pl / "ROADMAP.md", t.replace("%s 02" % rel, "%s 07" % rel))
            code, out = down.cli("check"); self.assertNotEqual(code, 0); self.assertIn("07", out)
        finally: up.cleanup(); down.cleanup()

    def test_wait_of_an_approved_phase_is_history(self):
        """A finished phase's wait was met when it started; the project it waited for may be gone
        since (absorbed and deleted). check and next must not hold that against it."""
        up, down = Tree(order=["01", "02"]), Tree(order=["01", "02"])
        try:
            rel = os.path.relpath(up.root, down.root)
            t = g.read(down.pl / "ROADMAP.md").replace("**Goal:** goal of 01\n", "**Goal:** goal of 01\n**Waits for**: %s 02\n" % rel)
            g.write(down.pl / "ROADMAP.md", t)
            up.approve("01"); up.approve("02")
            down.plan("01"); down.summary("01"); down.approve("01")
            up.cleanup()                                      # the project it waited for is deleted
            code, out = down.cli("check"); self.assertEqual(code, 0, out)
            self.assertEqual(down.next(), "plan 02")
            # an open phase still says when its wait points nowhere
            g.write(down.pl / "ROADMAP.md", t.replace("**Goal:** goal of 02\n", "**Goal:** goal of 02\n**Waits for**: %s 02\n" % rel))
            code, out = down.cli("check"); self.assertNotEqual(code, 0); self.assertIn("phase 02 waits for", out)
        finally: down.cleanup()

class Kit(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "needs a C compiler to build the fixture plugins")
    def test_clap_probe_proves_a_lone_switch_takes_a_value(self):
        """clap-validator's param-set-events and param-set-no-cookies give each parameter a random value
        from a fixed seed; a plugin whose ONLY parameter is two-state (a bypass, or any on/off switch) can
        get its own value back, and the tests say 'did not change' about a switch that works. `gsdf kit
        validate` runs them on every other plugin; on a lone switch it runs clap-probe in their place, which sets the opposite
        value through flush and through process, with and without the cookie, and must catch a bypass
        that takes nothing."""
        inc = KIT / "framework" / "sdk" / "third_party" / "clap" / "include"
        with tempfile.TemporaryDirectory() as d:
            built = {}
            for name, flags in (("works", []), ("ignores", ["-DIGNORE_EVENTS"])):
                out = Path(d) / ("%s.clap" % name)
                subprocess.run(["cc", "-shared", "-fPIC", "-I", str(inc), *flags, str(ROOT / "tests" / "fixtures" / "lone_bypass.c"),
                                "-o", str(out)], check=True)
                built[name] = out
            r = subprocess.run([sys.executable, str(BIN), "kit", "clap-probe", str(built["works"])], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            got = json.loads(r.stdout)
            self.assertTrue(got["lone_switch"], got)
            self.assertEqual(got["switch_takes_values"], True, got)
            r = subprocess.run([sys.executable, str(BIN), "kit", "clap-probe", str(built["ignores"])], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("did not take", r.stdout)

    def test_cfg_with_only_a_name_reads_and_never_writes(self):
        """`gsdf cfg <setting>` shows the value. Once it saved an empty string over the rebuild
        command and told a bool setting it 'is on or off' instead of showing it."""
        t = Tree(order=["01"])
        try:
            g.save_config(t.pl, {"verify": {}, "rebuild": "make install", "review": True})
            before = (t.pl / "config.json").read_text()
            for k, want in (("rebuild", "make install"), ("review", "True")):
                code, out = t.cli("cfg", k)
                self.assertEqual((code, out.strip()), (0, want), k)
            self.assertEqual((t.pl / "config.json").read_text(), before, "reading a setting wrote config.json")
            self.assertEqual(t.cli("quick")[0], 0)
            self.assertFalse((t.pl / "quick").exists() and any((t.pl / "quick").iterdir()), "bare `gsdf quick` started a task")
        finally: t.cleanup()

    def test_sdk_first_lives_in_the_kit_skill(self):
        """The SDK-first procedure (search by concept, use what exists, build only what is missing,
        a general piece goes into the SDK) lives in one place: the kit's own skill. Its Workflow
        checklist carries the step; the planner and rule P8 point at it instead of restating it."""
        skill = (KIT / "framework" / "skills" / KIT_SKILL_NAME / "SKILL.md").read_text()
        flow = g.section(skill, "Workflow")
        self.assertRegex(flow, r"(?i)- \[ \] .*SDK already", "the Workflow checklist asks whether the SDK already does it")
        sdk_first = " ".join(g.section(skill, "Use what the SDK already does").split())
        for need in ("gsdf_headers", "gsdf_search", "only what the SDK lacks", "belongs in the SDK"):
            self.assertIn(need, sdk_first)
        pointer = "Use what the SDK already does"
        planner = (ROOT / ".claude" / "agents" / "gsdf-planner.md").read_text()
        rules = (ROOT / ".claude" / "skills" / "gsdf-templates" / "presets" / "plugin" / "RULES.md").read_text()
        for name, text in (("planner", planner), ("plugin rules", rules)):
            self.assertIn(pointer, " ".join(text.split()), "%s points at the skill's section" % name)

    def test_kit_help_is_offline_and_pinned(self):
        """The kit's skill, llms files and lookup server work without the internet and describe
        this SDK: no link may lead to the Sonore repo it was derived from (other code, not ours)."""
        fw = KIT / "framework"
        live = re.compile(r"github\.com/SonorieAI/sonore-sdk(?!/(blob|tree)/[0-9a-f]{40}/)")
        texts = [fw / "llms.txt", fw / "llms-full.txt"] + sorted((fw / "skills").rglob("*.md"))
        hits = ["%s: %s" % (f.relative_to(fw), m.group(0)) for f in texts for m in live.finditer(f.read_text())]
        self.assertEqual(hits, [], "%d live links, e.g. %s" % (len(hits), hits[:3]))
        srv = (fw / "scripts" / "mcp-server.mjs").read_text()
        self.assertEqual(re.findall(r"from \"(?!node:(fs|path|url|readline|process)\")[^\"]+\"", srv), [], "server imports only node built-ins")
        self.assertNotRegex(srv, r"\bfetch\(|https?\.request|net\.connect", "server never touches the network")

    def test_kit_status_says_when_node_is_missing(self):
        t = Tree(order=["01"])
        try:
            env = dict(os.environ, PATH="/usr/bin:/bin", GSDF_BUGLOG=str(t.root / "b.jsonl"))
            r = subprocess.run([sys.executable, str(BIN), "kit", "status"], cwd=t.root, capture_output=True, text=True, env=env)
            if shutil.which("node", path="/usr/bin:/bin"): self.skipTest("node is in /usr/bin here")
            self.assertIn("Node", r.stdout + r.stderr); self.assertIn("llms-full.txt", r.stdout + r.stderr)
            r = subprocess.run([sys.executable, str(BIN), "kit", "status"], cwd=t.root, capture_output=True, text=True)
            if shutil.which("node"): self.assertIn("lookup server", r.stdout)
        finally: t.cleanup()

    def test_toolchain_sets_itself_up(self):
        """A fresh Mac has no CMake and no Node. The kit installs the pinned official builds,
        verified by SHA-256, into its own folder and links them beside gsdf; a good-enough tool
        already on PATH is left alone; a wrong checksum is refused and leaves nothing behind."""
        import hashlib, tarfile
        def tgz(files):
            b = io.BytesIO()
            with tarfile.open(fileobj=b, mode="w:gz") as tf:
                for name, body in files:
                    i = tarfile.TarInfo(name); data = body.encode(); i.size = len(data); i.mode = 0o755
                    tf.addfile(i, io.BytesIO(data))
            return b.getvalue()
        node = tgz([("node-v9-darwin-arm64/bin/node", "#!/bin/sh\necho v9\n")])
        cmake = tgz([("cmake-9-macos-universal/CMake.app/Contents/MacOS/CMake", "#!/bin/sh\necho the gui\n"),  # same name on a case-blind disk
                     ("cmake-9-macos-universal/CMake.app/Contents/bin/cmake", "#!/bin/sh\necho cmake version 9.0.0\n"),
                     ("cmake-9-macos-universal/CMake.app/Contents/bin/ctest", "#!/bin/sh\n")])
        sha = lambda b: hashlib.sha256(b).hexdigest()
        pins = {"node": [("arm64", "https://x.invalid/node-v9-darwin-arm64.tar.gz", sha(node))],
                "cmake": [(None, "https://x.invalid/cmake-9-macos-universal.tar.gz", sha(cmake))]}
        blobs = {pins["node"][0][1]: node, pins["cmake"][0][1]: cmake}
        with tempfile.TemporaryDirectory() as t:
            tools, links = Path(t) / "tools", Path(t) / "bin"; links.mkdir()
            kw = dict(pins=pins, machine="arm64", system="Darwin")
            path, how = g.ensure_tool("node", tools, links, blobs.__getitem__, have=lambda n: None, **kw)
            self.assertEqual(how, "installed"); self.assertTrue((links / "node").resolve().samefile(path))
            path2, how2 = g.ensure_tool("node", tools, links, lambda u: self.fail("no second download"), have=lambda n: None, **kw)
            self.assertEqual((path2, how2), (path, "ready"))
            # a usable tool on PATH wins; nothing is downloaded or linked
            p3, how3 = g.ensure_tool("node", Path(t) / "t2", Path(t) / "b2", lambda u: self.fail("download"), have=lambda n: "/usr/local/bin/node", **kw)
            self.assertEqual((str(p3), how3), ("/usr/local/bin/node", "found"))
            # CMake older than the SDK's minimum is replaced by the pinned one
            p4, how4 = g.ensure_tool("cmake", tools, links, blobs.__getitem__, have=lambda n: "/old/cmake", version=lambda p: (3, 16), **kw)
            self.assertEqual(how4, "installed"); self.assertTrue((links / "cmake").exists() and (links / "ctest").exists())
            self.assertEqual((links / "cmake").resolve().parent.name, "bin", "the command-line cmake, not the GUI app")
            p5, how5 = g.ensure_tool("cmake", Path(t) / "t3", Path(t) / "b3", lambda u: self.fail("download"), have=lambda n: "/new/cmake", version=lambda p: (4, 3), **kw)
            self.assertEqual(how5, "found")
            # relative folders still give working links (targets are absolute)
            cwd = os.getcwd(); os.chdir(t)
            try:
                g.ensure_tool("node", "rel-tools", "rel-bin", blobs.__getitem__, have=lambda n: None, **kw)
                self.assertTrue(os.access(Path("rel-bin") / "node", os.X_OK), "link must resolve")
            finally: os.chdir(cwd)
            # a download that does not match its pinned checksum is refused, nothing left behind
            bad = {"node": [("arm64", "https://x.invalid/evil.tar.gz", "0" * 64)]}
            with self.assertRaises(g.GsdfError) as e:
                g.ensure_tool("node", Path(t) / "t4", Path(t) / "b4", lambda u: node, have=lambda n: None, pins=bad, machine="arm64", system="Darwin")
            self.assertIn("checksum", str(e.exception))
            self.assertFalse((Path(t) / "t4").exists() and any((Path(t) / "t4").iterdir()))
        # the real pins are official, exact and fingerprinted
        for name, rows in g.TOOLCHAIN["Darwin"].items():
            for arch, url, digest in rows:
                self.assertRegex(url, r"^https://(nodejs\.org/dist|github\.com/Kitware/CMake/releases/download)/")
                self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_warns_about_cloud_synced_folders(self):
        """A build inside iCloud Drive (incl. Desktop & Documents), Dropbox, Google Drive or OneDrive
        gets '<name> 2' conflict copies and file-provider attributes that break code signing."""
        home = Path("/Users/x")
        marked = {str(home / "Documents"): {"com.apple.file-provider-domain-id": b"com.apple.CloudDocs.iCloudDriveFileProvider/X"}}
        attrs = lambda p: marked.get(str(p), {})
        for path, cloudy in [(home / "Documents/PLUGIN DEV/acme", True), (home / "Developer/acme", False),
                             (home / "Library/Mobile Documents/com~apple~CloudDocs/acme", True),
                             (home / "Library/CloudStorage/Dropbox/acme", True), (home / "Dropbox/acme", True),
                             (home / "Google Drive/My Drive/acme", True), (home / "OneDrive/acme", True), (home / "Music/acme", False)]:
            why = g.cloud_folder(path, home=home, attrs=attrs)
            self.assertEqual(bool(why), cloudy, "%s -> %r" % (path, why))
        self.assertIn("~/Developer", g.cloud_folder(home / "Documents/x", home=home, attrs=attrs))
        # the real reader on this machine (a fake one hid that Python has no listxattr on macOS)
        if sys.platform == "darwin":
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["xattr", "-w", "org.gsdf.test", "1", t], check=True)   # provider marks can't be set by hand
                self.assertIn("org.gsdf.test", g.xattrs(t), "the real reader sees a folder's attributes")
            docs = Path.home() / "Documents"
            if "com.apple.file-provider-domain-id" in subprocess.run(["xattr", str(docs)], capture_output=True, text=True).stdout:
                self.assertTrue(g.cloud_folder(docs / "proj"), "this Mac's iCloud-managed Documents is found for real")

    def test_builders_may_use_the_kit_lookup_server(self):
        name = g.kit_mcp_name(KIT)
        for agent in ("gsdf-executor", "gsdf-planner"):
            fm = (ROOT / ".claude" / "agents" / (agent + ".md")).read_text().split("---")[1]
            tools = re.search(r"^tools:(.*)$", fm, re.M).group(1)
            self.assertIn("mcp__%s__*" % name, tools, agent)

    def test_link_wires_one_project_only(self):
        t = Tree(order=["01"])
        try:
            g.save_config(t.pl, {"preset": "plugin", "verify": {"pluginval": {"skip": "old"}}})
            g.write(t.root / ".mcp.json", json.dumps({"mcpServers": {"plugin-kit": {"command": "node"}, "sonore-sdk": {"command": "node"}, "other": {"command": "x"}}}))
            code, out = t.cli("kit", "link"); self.assertEqual(code, 0, out)
            # the server name is the one the kit's own skill tells Claude to look for
            skill = (t.root / ".claude" / "skills" / "gsdf-sdk" / "SKILL.md").read_text()
            want = sorted(set(re.findall(r"mcp__([a-z0-9-]+)__gsdf_", skill)))
            self.assertEqual(len(want), 1, "the skill names one MCP server")
            servers = json.loads((t.root / ".mcp.json").read_text())["mcpServers"]
            self.assertIn(want[0], servers); self.assertNotIn("plugin-kit", servers, "old name removed on relink")
            self.assertNotIn("sonore-sdk", servers, "the name before the GSDF SDK is removed on relink")
            self.assertIn("other", servers, "someone else's server is kept")
            mcp = servers[want[0]]
            self.assertTrue(Path(mcp["args"][0]).is_file(), "MCP server path must exist")
            self.assertTrue((t.root / ".claude" / "skills" / "gsdf-sdk" / "SKILL.md").exists())
            cfg = g.config(t.pl)
            self.assertEqual(cfg["verify"]["validate"], "gsdf kit validate"); self.assertNotIn("pluginval", cfg["verify"])
            self.assertRegex(cfg["kit"]["sdk_version"], r"^\d+\.\d+\.\d+$")
            self.assertEqual(t.cli("kit", "link")[0], 0, "linking twice is fine")
        finally: t.cleanup()

    def test_core_is_remembered_and_recorded_by_plugins(self):
        t = Tree(order=["01"]); core = Path(tempfile.mkdtemp(prefix="gsdf-core-"))
        old = os.environ.get("GSDF_CORE_FILE"); os.environ["GSDF_CORE_FILE"] = str(t.root / "core.json")
        try:
            self.assertIn("no core yet", t.cli("core")[1])
            self.assertEqual(t.cli("core", "set", "acme", "CORE", "--path", str(core))[0], 0)
            self.assertEqual(t.cli("core", "path")[1].strip(), str(core.resolve()))
            # a new core is a valid empty core: the build file the SDK requires is made, never overwritten
            made = core / "gsdf-core.cmake"
            self.assertTrue(made.is_file(), "core set makes gsdf-core.cmake in a folder without one")
            self.assertIn("add_library(gsdf_core INTERFACE)", made.read_text())
            made.unlink(); self.assertIn("gsdf-core.cmake MISSING", t.cli("core")[1])
            made.write_text("# the maker's own\nadd_library(gsdf_core INTERFACE)\n")
            self.assertNotIn("MISSING", t.cli("core")[1])
            self.assertEqual(t.cli("core", "set", "acme", "CORE", "--path", str(core))[0], 0)
            self.assertEqual(made.read_text(), "# the maker's own\nadd_library(gsdf_core INTERFACE)\n")
            g.save_config(t.pl, {"preset": "plugin", "verify": {}})
            t.cli("kit", "link")
            self.assertEqual(g.config(t.pl)["core"]["name"], "acme CORE")
        finally:
            if old is None: os.environ.pop("GSDF_CORE_FILE", None)
            else: os.environ["GSDF_CORE_FILE"] = old
            shutil.rmtree(core, ignore_errors=True); t.cleanup()

    def test_no_marketplace_licensing(self):
        inc = g.kit_root() / "framework" / "sdk" / "include" / "gsdf"
        self.assertFalse((inc / "license.h").exists() or (inc / "license_runtime.h").exists())
        self.assertNotIn("LICENSED_BUILD", (inc / "clap_wrapper.h").read_text())

    def test_sdk_is_ours_and_credits_its_origin(self):
        """Renamed throughout (Apache-2.0 s.6: no Sonore/Sonorie name on the product), with the
        credit kept where the licence requires it (NOTICE, s.4(d))."""
        fw = KIT / "framework"
        credit = {"LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md", "ORIGIN", "sonore-history.md", "README.md", "CHANGELOG.md"}
        # The SDK's content is what git would ship: tracked files and new ones it does not ignore.
        # Build output (sdk/build/, ignored by the kit's .gitignore) is a product of a run, not the SDK.
        listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                cwd=fw, capture_output=True, text=True, check=True).stdout.split("\0")
        files = [fw / n for n in listed if n]
        hits = [str(f.relative_to(fw)) for f in files if f.is_file() and "third_party" not in f.parts
                and f.name not in credit and re.search(r"(?i)sonor", f.read_text(errors="ignore"))]
        self.assertEqual(hits, [], "Sonore/Sonorie names left in: %s" % hits[:5])
        self.assertIn("Sonorie", (fw / "NOTICE").read_text())
        self.assertFalse((fw / "sdk" / "include" / "sonore").exists())


GIT_ID = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
def git_in(root, *args):
    return subprocess.run(["git", *GIT_ID, *args], cwd=root, capture_output=True, text=True, check=True).stdout


class StepPaths(unittest.TestCase):
    """REQ-54/56: a step declares the paths it covers and whether it is milestone-only; verify runs the steps
    the change touches, every plan check, and names each skipped step with its reason."""
    def repo(self, steps, files=("bin/x", "plugin-kit/y", "a b/c.txt", "src/01_01.txt"), commit=True):
        t = Tree(order=["01"])
        for f in files: g.write(t.root / f, "one\n")
        g.save_config(t.pl, {"verify": steps})
        if commit:
            git_in(t.root, "init", "-q"); git_in(t.root, "add", "-A"); git_in(t.root, "commit", "-q", "-m", "first")
        return t

    def test_cfg_sets_paths_and_milestone(self):
        t = self.repo({"a": "true"}, commit=False)
        try:
            self.assertEqual(t.cli("cfg", "verify.a.paths", "bin/", "tests/test_core.py")[0], 0)
            self.assertEqual(g.config(t.pl)["verify"]["a"], {"run": "true", "paths": ["bin/", "tests/test_core.py"]})
            t.cli("cfg", "verify.a", "echo new")
            self.assertEqual(g.config(t.pl)["verify"]["a"], {"run": "echo new", "paths": ["bin/", "tests/test_core.py"]}, "a new command keeps the paths")
            t.cli("cfg", "verify.a.milestone", "on")
            self.assertEqual(g.config(t.pl)["verify"]["a"]["milestone"], True)
            before = (t.pl / "config.json").read_bytes()
            code, out = t.cli("cfg", "verify.a.paths"); self.assertEqual(out.splitlines(), ["bin/", "tests/test_core.py"])
            code, out = t.cli("cfg", "verify"); self.assertIn("paths: bin/, tests/test_core.py", out); self.assertIn("milestone-only", out)
            self.assertIn("on", t.cli("cfg", "verify.a.milestone")[1])
            self.assertEqual((t.pl / "config.json").read_bytes(), before, "a read never writes the config")
            t.cli("cfg", "verify.a.milestone", "off"); self.assertNotIn("milestone", g.config(t.pl)["verify"]["a"])
            t.cli("cfg", "verify.a.paths", "remove"); self.assertEqual(g.config(t.pl)["verify"]["a"], "echo new")
            self.assertNotEqual(t.cli("cfg", "verify.a.milestone", "maybe")[0], 0)
            self.assertNotEqual(t.cli("cfg", "verify.nope.paths", "x")[0], 0)
        finally: t.cleanup()

    def run_verify(self, t, *extra):
        return t.cli("verify", "01", *extra)

    def steps(self):
        return {"cli": {"run": "true", "paths": ["bin/"]}, "kit": {"run": "true", "paths": ["plugin-kit/"]},
                "all": "true", "full": {"run": "true", "milestone": True},
                "glob": {"run": "true", "paths": ["bin/*"]}, "spaced": {"run": "true", "paths": ["a b/"]}}

    def test_selection_by_changed_files(self):
        t = self.repo(self.steps())
        try:
            g.write(t.root / "bin/x", "two\n")                    # modified, tracked
            code, out = self.run_verify(t)
            self.assertEqual(code, 0, out)
            for k in ("PASS cli", "PASS all", "PASS glob"): self.assertIn(k, out)
            self.assertIn("SKIP kit: no changed file under plugin-kit/", out)
            self.assertIn("SKIP spaced: no changed file under a b/", out)
            self.assertIn("SKIP full: milestone-only — runs in gsdf verify --full", out)
            self.assertIn("verify 01: ran 3 (3 passed, 0 failed), skipped 3 (2 by paths, 1 milestone-only)", out)
            self.assertLess(out.index("verify 01: ran"), out.index("verify 01: all steps pass"))
        finally: t.cleanup()

    def test_untracked_deleted_renamed_and_spaced_paths_count(self):
        for what in ("untracked", "deleted", "renamed new name", "renamed old name", "spaced"):
            t = self.repo(self.steps())
            try:
                if what == "untracked": g.write(t.root / "plugin-kit/new.txt", "n\n"); want = "kit"
                elif what == "deleted": (t.root / "plugin-kit/y").unlink(); want = "kit"
                elif what == "renamed new name": git_in(t.root, "mv", "bin/x", "plugin-kit/x"); want = "kit"
                elif what == "renamed old name": git_in(t.root, "mv", "bin/x", "plugin-kit/x"); want = "cli"
                else: g.write(t.root / "a b/c.txt", "two\n"); want = "spaced"
                out = self.run_verify(t)[1]
                self.assertIn("PASS " + want, out, "%s\n%s" % (what, out))
            finally: t.cleanup()

    def test_a_failed_step_blocks_beside_skipped_ones_and_plans_run_whatever_the_paths_say(self):
        s = self.steps(); s["cli"] = {"run": "false", "paths": ["bin/"]}
        t = self.repo(s)
        try:
            g.write(t.root / "bin/x", "two\n")
            code, out = self.run_verify(t)
            self.assertEqual(code, 1); self.assertIn("FAIL cli", out); self.assertIn("SKIP kit", out)
            self.assertIn("ran 3 (2 passed, 1 failed), skipped 3", out)
            s["cli"] = {"run": "true", "paths": ["nothing/"]}; g.save_config(t.pl, {"verify": s})
            t.plan("01")
            code, out = self.run_verify(t, "--plans")
            self.assertIn("SKIP cli: no changed file under nothing/", out)
            self.assertIn("PASS plan 01: test -f src/01_01.txt", out)
            g.save_config(t.pl, {"verify": {"cli": {"run": "true", "paths": ["nothing/"]}}})
            (t.root / "src/01_01.txt").unlink()
            code, out = self.run_verify(t, "--plans")
            self.assertEqual(code, 1); self.assertIn("FAIL plan 01", out)
        finally: t.cleanup()

    def test_without_git_or_a_commit_every_step_runs_and_says_why(self):
        t = self.repo(self.steps(), commit=False)
        try:
            out = self.run_verify(t)[1]
            self.assertIn("every step runs: not a git repository", out); self.assertIn("PASS kit", out); self.assertIn("PASS spaced", out)
            self.assertIn("SKIP full: milestone-only", out)
            git_in(t.root, "init", "-q")
            out = self.run_verify(t)[1]
            self.assertIn("every step runs: no commit yet", out); self.assertIn("PASS kit", out)
        finally: t.cleanup()

    def test_step_matches_forms(self):
        ch = {"bin/gsdf", "a b/c.txt", "tests/test_core.py"}
        for paths, want in [(["bin/"], True), (["bin"], False), (["bin/gsdf"], True), (["tests/*.py"], True), (["plugin-kit/"], False),
                            (["a b/"], True), (["bi/"], False), (["nothing", "tests/test_core.py"], True)]:
            self.assertEqual(g.step_matches(paths, ch), want, paths)

    def test_gsdf_steps_for_a_cli_only_change(self):
        verify = json.loads((ROOT / ".planning" / "config.json").read_text())["verify"]
        self.assertEqual(set(verify), {"test", "leaks", "leaks_changed"}, "the SDK's steps live in gsdf-sdk since 3.0")
        skipped = {k: g.step_skip(s, {"bin/gsdf"}) for k, s in verify.items()}
        self.assertIsNone(skipped["test"]); self.assertIsNone(skipped["leaks_changed"])
        self.assertEqual(skipped["leaks"][0], "milestone")
        self.assertEqual(g.step_skip(verify["test"], {"README.md"})[0], "paths", "a README change runs no unit tests")


class ProductBundles(unittest.TestCase):
    """REQ-55 / bug 7f6b: kit validate and kit install take the bundles the build declared, name every fixture."""
    def build(self):
        t = Tree(order=["01"]); b = t.root / "build"
        for n in ("A.clap", "A.vst3", "Fix.clap"): (b / n).mkdir(parents=True)
        (b / "CMakeFiles" / "Junk.clap").mkdir(parents=True)
        return t, b

    def manifest(self, b, names=("A.clap", "A.vst3")):
        ext = {"clap": "clap", "vst3": "vst3"}
        g.write(b / "gsdf-products-Release.json", json.dumps({"format": 1, "products": [
            {"plugin": "A", "target": n, "format": n.rsplit(".", 1)[1], "path": str((b / n).resolve())} for n in names]}))

    def validate(self, t):
        calls = []
        def fake_run_quiet(cmd, root, log, timeout): calls.append(cmd); return 0, "ok", 1, False
        saved = (g.tool_path, g.run_quiet, g.run_clap_probe)
        g.tool_path = lambda name: Path("/bin/" + name)
        g.run_quiet = fake_run_quiet
        g.run_clap_probe = lambda b: (0, {"lone_switch": False, "failures": []}, False, "")
        buf = io.StringIO()
        try:
            with redirect_stdout(buf): rc = g.cmd_kit_validate(t.pl, KIT, {"version": "x"})
        finally: g.tool_path, g.run_quiet, g.run_clap_probe = saved
        return rc, buf.getvalue(), calls

    def test_validate_takes_only_the_products_and_names_fixtures(self):
        t, b = self.build()
        try:
            self.manifest(b)
            rc, out, calls = self.validate(t)
            self.assertEqual(rc, 0, out)
            self.assertEqual(len(calls), 2, calls); self.assertTrue(all("Fix.clap" not in c and "Junk" not in c for c in calls))
            self.assertIn("SKIP fixture Fix.clap: not a product (not in build/gsdf-products-Release.json)", out)
            self.assertIn("validate: 2 product bundle(s) validated (A.clap, A.vst3), 1 fixture(s) skipped (Fix.clap)", out)
        finally: t.cleanup()

    def test_no_manifest_is_a_failure_never_every_bundle(self):
        t, b = self.build()
        try:
            rc, out, calls = self.validate(t)
            self.assertEqual(rc, 1); self.assertEqual(calls, [])
            self.assertIn("FAIL validate: build/ declares no products (no build/gsdf-products-*.json) — reconfigure the build with GSDF SDK 3.1.0 or later", out)
        finally: t.cleanup()

    def test_install_copies_only_the_products(self):
        t, b = self.build()
        try:
            self.manifest(b)
            dest = t.root / "dest"; saved = g.install_destinations
            g.install_destinations = lambda: {"clap": str(dest / "clap"), "vst3": str(dest / "vst3")}
            buf = io.StringIO()
            try:
                with redirect_stdout(buf): n = g.kit_install(t.root)
            finally: g.install_destinations = saved
            self.assertEqual(n, 2)
            self.assertEqual(sorted(p.name for p in dest.rglob("*") if p.suffix in (".clap", ".vst3")), ["A.clap", "A.vst3"])
            self.assertIn("SKIP fixture Fix.clap: not a product", buf.getvalue())
            (b / "gsdf-products-Release.json").unlink()
            g.install_destinations = lambda: {"clap": str(dest / "clap")}
            try:
                with self.assertRaises(g.GsdfError) as e: g.kit_install(t.root)
            finally: g.install_destinations = saved
            self.assertIn("declares no products", str(e.exception))
        finally: t.cleanup()


class FullSuite(unittest.TestCase):
    """REQ-55/57: `gsdf verify --full` runs every step (not old plan checks) and records when it
    passed; `gsdf milestone close` runs it first and archives only on a pass."""
    def repo(self, steps, track=True, ids=("01", "02")):
        t = Tree(order=list(ids))
        for i in ids:
            p = g.PhaseId(i); t.plan(i); t.summary(i); t.approve(i); g.write(t.root / "src" / ("%s_01.txt" % p), "x\n")
        g.save_config(t.pl, {"verify": steps})
        git_in(t.root, "init", "-q")
        if track: git_in(t.root, "add", "-A")
        else: g.write(t.root / ".gitignore", ".planning/\n"); git_in(t.root, "add", ".gitignore", "src")
        git_in(t.root, "commit", "-q", "-m", "first")
        return t

    STEPS = {"nomatch": {"run": "touch ran_nomatch", "paths": ["nothing/"]}, "only": {"run": "touch ran_only", "milestone": True},
             "plain": "touch ran_plain"}

    def test_full_runs_everything(self):
        t = self.repo(self.STEPS)
        try:
            code, out = t.cli("verify", "--full"); self.assertEqual(code, 0, out)
            for m in ("nomatch", "only", "plain"): self.assertTrue((t.root / ("ran_" + m)).exists(), m)
            self.assertNotIn("plan 01-01", out); self.assertNotIn("SKIP", out)
            self.assertNotEqual(t.cli("verify", "--full", "01")[0], 0); self.assertNotEqual(t.cli("verify", "--full", "--plans")[0], 0)
        finally: t.cleanup()

    def test_full_fails_on_a_failing_step(self):
        t = self.repo({"plain": "true"})
        try:
            g.save_config(t.pl, {"verify": {"plain": "false"}})
            code, out = t.cli("verify", "--full"); self.assertEqual(code, 1); self.assertIn("FAIL plain", out)
            self.assertIn("not passed yet", t.cli("state")[1], "a failing run records nothing")
        finally: t.cleanup()

    def test_a_pass_on_an_unchanged_tree_is_not_run_again(self):
        # 2026-12-11: execute's `verify N` and approve's `verify N --plans` ran the same 10 minutes of steps on the same
        # tree. A step whose command passed on this exact tree (HEAD, the diff, untracked files; .planning/ aside) is
        # reported as passed, not run; any change, --fresh or --full runs it.
        t = self.repo({"count": "echo x >> .count && true"})
        try:
            g.write(t.root / ".gitignore", ".planning/\n.count\n")
            git_in(t.root, "add", "-A"); git_in(t.root, "commit", "-q", "-m", "ignore count")
            runs = lambda: len((t.root / ".count").read_text().split()) if (t.root / ".count").exists() else 0
            code, out = t.cli("verify", "01"); self.assertEqual(code, 0, out); self.assertEqual(runs(), 1)
            code, out = t.cli("verify", "01", "--plans"); self.assertEqual(code, 0, out); self.assertEqual(runs(), 1, out)
            self.assertIn("PASS count (unchanged since", out)
            g.write(t.root / "src" / "01_01.txt", "changed\n")
            t.cli("verify", "01"); self.assertEqual(runs(), 2, "a tracked change runs it again")
            g.write(t.root / "src" / "new.txt", "y\n")
            t.cli("verify", "01"); self.assertEqual(runs(), 3, "an untracked file runs it again")
            t.cli("verify", "01"); self.assertEqual(runs(), 3)
            t.cli("verify", "01", "--fresh"); self.assertEqual(runs(), 4, "--fresh runs it")
            t.cli("verify", "--full"); self.assertEqual(runs(), 5, "the full suite never reuses")
        finally: t.cleanup()

    def test_full_does_not_replay_old_plan_checks(self):
        # 2026-12-10: --full re-ran every plan check of the milestone, but a plan's check proves that plan's work at
        # the time it was approved (phase 01's checked SDK "3.0.0", phase 02 then made it 3.1.0), so the milestone
        # suite failed on later phases' legitimate changes. The full suite is the verify steps: what must always hold.
        t = self.repo({"plain": "true"})
        try:
            (t.root / "src" / "01_01.txt").unlink()          # a later phase changed what plan 01-01 checked
            code, out = t.cli("verify", "--full"); self.assertEqual(code, 0, out)
            self.assertNotIn("plan 01-01", out); self.assertIn("PASS plain", out)
        finally: t.cleanup()

    def agent_steps(self):
        return {"plain": "true", "listen": {"agent": "listen in a DAW", "milestone": True}}

    def test_close_refuses_then_archives(self):
        for track in (True, False):
            t = self.repo({"plain": "true", "listen": {"agent": "listen in a DAW", "milestone": True}}, track=track)
            try:
                cfg = g.config(t.pl); cfg["verify"]["plain"] = "false"; g.save_config(t.pl, cfg)
                code, out = t.cli("milestone", "close", "v1 fast"); self.assertEqual(code, 1); self.assertIn("not closed: the full suite failed (plain)", out)
                self.assertTrue((t.pl / "ROADMAP.md").exists()); self.assertEqual(len(list((t.pl / "phases").iterdir())), 2)
                cfg["verify"]["plain"] = "true"; g.save_config(t.pl, cfg)
                (t.pl / "milestones" / "v1-fast").mkdir(parents=True)
                self.assertNotEqual(t.cli("milestone", "close", "v1 fast")[0], 0); self.assertTrue((t.pl / "ROADMAP.md").exists())
                (t.pl / "milestones" / "v1-fast").rmdir()
                code, out = t.cli("milestone", "close", "v1 fast"); self.assertEqual(code, 0, out)
                self.assertIn("AGENT listen", out, "an agent step is named for Claude or the user to do, not silently passed")
                m = t.pl / "milestones" / "v1-fast"
                self.assertTrue((m / "ROADMAP.md").exists()); self.assertFalse((t.pl / "ROADMAP.md").exists())
                self.assertIn("quick_floor", g.mstate(t.pl), "close records which quick tasks belong to the closed milestone")
                self.assertEqual(sorted(x.name for x in m.iterdir() if x.is_dir()), ["01-phase-01", "02-phase-02"]); self.assertEqual(list((t.pl / "phases").iterdir()), [])
                self.assertEqual(g.mstate(t.pl)["active"], ""); self.assertEqual(t.cli("next")[1].split()[0], "new-project")
                if track: self.assertIn("v1-fast/ROADMAP.md", git_in(t.root, "status", "--short"), "git mv staged the move")
            finally: t.cleanup()

    def test_close_refuses_with_a_phase_open(self):
        t = self.repo({"plain": "touch ran_plain"})
        try:
            (t.dir("02") / "02-ITERATIONS.md").unlink()
            code, out = t.cli("milestone", "close", "v1"); self.assertEqual(code, 1); self.assertIn("not closed", out)
            self.assertFalse((t.root / "ran_plain").exists(), "nothing ran"); self.assertTrue((t.pl / "ROADMAP.md").exists())
        finally: t.cleanup()


class KitInstall(unittest.TestCase):
    def test_kit_install_takes_the_named_build_folder(self):
        t = Tree(order=["01"]); b = t.root / "build-other"
        try:
            (b / "A.clap").mkdir(parents=True)
            g.write(b / "gsdf-products-Release.json", json.dumps({"format": 1, "products": [{"plugin": "A", "target": "A", "format": "clap", "path": str((b / "A.clap").resolve())}]}))
            prods, _, mans = g.product_bundles(t.root, build="build-other")
            self.assertEqual([p[0].name for p in prods], ["A.clap"]); self.assertEqual(mans, ["gsdf-products-Release.json"])
            self.assertEqual(g.product_bundles(t.root)[2], [], "the default stays build/")
            dest = t.root / "dest"; saved = g.install_destinations
            g.install_destinations = lambda: {"clap": str(dest)}
            try:
                with redirect_stdout(io.StringIO()): n = g.kit_install(t.root, build="build-other")
            finally: g.install_destinations = saved
            self.assertEqual(n, 1); self.assertTrue((dest / "A.clap").exists())
            args = g.build_parser().parse_args(["kit", "install", "--build", "build-other"]); self.assertEqual(args.build, "build-other")
        finally: t.cleanup()


class Tune(unittest.TestCase):
    """`gsdf cfg tune <file>`: a person tunes that file by hand. Their lines stay theirs, and a release needs
    their yes to the very text it is made from."""
    FILE = "src/sound.tell"
    TEXT = "drive is 2\ntone is 800\n\nloop\n  play drive\nend\n"

    def setUp(self):
        self.t = Tree(order=["01"]); self.addCleanup(self.t.cleanup)
        g.save_config(self.t.pl, {"verify": {}, "rebuild": "echo tuning >> built", "release": "echo release >> built"})
        self.put(self.TEXT)
    def path(self): return self.t.root / self.FILE
    def put(self, text): g.write(self.path(), text)
    def person(self, old, new):
        text = self.path().read_text(); self.assertIn(old, text); self.put(text.replace(old, new))
    def on(self): self.assertEqual(self.t.cli("cfg", "tune", self.FILE)[0], 0)
    def built(self): f = self.t.root / "built"; return f.read_text().split() if f.exists() else []
    def hook(self, name, tool, ti, cwd=None, id="toolu_1"):
        r = subprocess.run([sys.executable, str(BIN), "hook", name], input=json.dumps({"cwd": str(cwd or self.t.root), "tool_name": tool, "tool_input": ti, "tool_use_id": "%s %s" % (self.t.root, id)}),
                           capture_output=True, text=True, cwd=cwd or self.t.root)
        return r.returncode, r.stderr
    def claude(self, old, new, **more):
        """One Edit the way Claude Code makes it: the hook before, the edit unless it was stopped, the hook after."""
        ti = dict(file_path=str(self.path()), old_string=old, new_string=new, **more)
        code, err = self.hook("tune", "Edit", ti)
        if code: return code, err
        self.put(self.path().read_text().replace(old, new)); self.assertEqual(self.hook("tuned", "Edit", ti), (0, "")); return 0, err
    def shell(self, cmd, during=None):
        """One Bash call the way Claude Code makes it; what the hook after it says. during: what the person does meanwhile."""
        self.assertEqual(self.hook("tune", "Bash", {"command": cmd}), (0, ""), "a command is never stopped")
        subprocess.run("gsdf() { %s %s \"$@\"; }; %s" % (shlex.quote(sys.executable), shlex.quote(str(BIN)), cmd), shell=True, cwd=self.t.root, capture_output=True)
        if during: during()
        code, err = self.hook("tuned", "Bash", {"command": cmd}); self.assertEqual(code, 2 if err else 0); return err
    def theirs(self): return g.tune_state(self.t.pl)["theirs"]

    def test_tune_keeps_the_lines_a_person_changed(self):
        self.on()
        self.person("drive is 2", "drive is 3.5")
        self.assertEqual(self.claude("tone is 800", "tone is 900"), (0, ""), "another line goes through")
        self.assertEqual(self.theirs(), ["drive is 3.5"], "Claude's own line is not theirs")
        code, err = self.claude("drive is 3.5", "drive is 1")
        self.assertEqual(code, 2)
        self.assertEqual(err.strip(), 'The person changed this line: `drive is 3.5`. Ask them first. After their yes: gsdf tune let "drive is 3.5"')
        self.assertIn("drive is 3.5", self.path().read_text())
        code, out = self.t.cli("tune", "let", "drive is 3.5"); self.assertEqual(code, 0, out)
        self.assertEqual(self.claude("drive is 3.5", "drive is 1"), (0, ""))
        self.assertEqual(self.theirs(), [])

    def test_tune_stops_a_whole_new_file_too(self):
        self.on(); self.person("tone is 800", "tone is 650\n-- darker, it hurt")
        ti = {"file_path": str(self.path()), "content": "drive is 2\ntone is 900\n"}
        code, err = self.hook("tune", "Write", ti)
        self.assertEqual(code, 2); self.assertIn("`tone is 650`", err); self.assertIn("`-- darker, it hurt`", err)
        self.assertEqual(self.hook("tune", "Write", dict(ti, content="tone is 650\n   -- darker, it hurt\n"))[0], 0, "their lines are still in it")
        self.assertEqual(self.t.cli("tune", "let", "-- darker, it hurt")[0], 0, "a line may start with a dash")
        self.assertEqual(self.theirs(), ["tone is 650"])
        self.assertNotEqual(self.t.cli("tune", "let", "not a line")[0], 0)

    def test_tune_lines_leave_with_the_person_and_layout_is_nobodys(self):
        self.on(); self.person("drive is 2", "drive is 4"); self.t.cli("tune"); self.assertEqual(self.theirs(), ["drive is 4"])
        self.person("drive is 4\n", ""); self.t.cli("tune"); self.assertEqual(self.theirs(), [])
        self.person("  play drive", "      play drive"); self.t.cli("tune"); self.assertEqual(self.theirs(), [], "only the spaces moved")

    def test_tune_two_lines_that_read_the_same(self):
        """Nobody can say which of the two is theirs, so taking one away is asked."""
        self.put("a is 1\nloop\na is 2\nend\n"); self.on(); self.person("a is 2", "a is 1")
        self.assertEqual(self.claude("a is 1\nloop", "a is 5\nloop")[0], 2)
        self.assertEqual(self.claude("a is 1", "a is 5", replace_all=True)[0], 2)

    def test_tune_quotes_what_the_shell_would_read(self):
        line = 'say "it\'s $5"'
        self.on(); self.person("drive is 2", line)
        code, err = self.claude(line, "x"); self.assertEqual(code, 2)
        cmd = err.strip().split("yes: gsdf ", 1)[1]
        self.assertEqual(self.t.cli(*shlex.split(cmd))[0], 0, cmd); self.assertEqual(self.theirs(), [])

    def test_tune_hook_finds_the_project_from_the_file(self):
        self.on(); self.person("drive is 2", "drive is 3"); other = Tree(order=["01"]); self.addCleanup(other.cleanup)
        self.assertEqual(self.hook("tune", "Edit", {"file_path": str(self.path()), "old_string": "drive is 3", "new_string": "x"}, cwd=other.root)[0], 2)
        self.assertEqual(self.hook("tune", "Edit", {"file_path": self.FILE, "old_string": "drive is 3", "new_string": "x"})[0], 2)
        self.assertEqual(self.hook("tune", "Edit", {"file_path": str(self.t.root / "src" / "plugin.cpp"), "old_string": "drive is 3", "new_string": "x"})[0], 0)

    def test_tune_hook_faults_let_the_edit_through(self):
        self.on(); self.person("drive is 2", "drive is 3")
        for ti in ({}, {"file_path": None}, {"file_path": "/nowhere/at/all"}, {"file_path": str(self.path()), "old_string": 5}):
            for name in ("tune", "tuned"): self.assertEqual(self.hook(name, "Edit", ti)[0], 0, ti)

    def test_tune_a_damaged_record_stops_edits_until_it_is_put_right(self):
        self.on(); self.person("drive is 2", "drive is 3"); self.t.cli("tune"); f = self.t.pl / "tune.json"; good = f.read_text()
        for bad in ("{ broken", "", "[]", '{"theirs": "drive is 3"}', good[:40]):
            f.write_text(bad)
            code, err = self.claude("drive is 3", "drive is 1"); self.assertEqual(code, 2, bad); self.assertIn("tune.json is damaged", err); self.assertIn("ask", err)
            self.assertEqual(self.hook("tune", "Edit", {"file_path": str(f), "old_string": bad, "new_string": good})[0], 0, "it can be put right")
            self.assertIn("tune.json is damaged", self.shell("true"), "a command isn't stopped, but Claude is told")
            for cmd in (["tune"], ["tune", "yes"], ["rebuild"], ["rebuild", "--release"]):
                code, out = self.t.cli(*cmd); self.assertNotEqual(code, 0, cmd); self.assertIn("tune.json is damaged", out)
            self.assertEqual((f.read_text(), self.built()), (bad, []), "nothing written over it, nothing built")
        f.write_text(good); self.assertIn("The person changed this line", self.claude("drive is 3", "drive is 1")[1])

    def test_tune_a_command_that_takes_their_line_is_told(self):
        self.on(); self.person("drive is 2", "drive is 3.5"); sed = "sed -i.bak 's/drive is 3.5/drive is 1/' " + self.FILE
        # On its own, moving the session elsewhere, and with a gsdf command that looks at the file before the hook does.
        for cmd in (sed, sed + " && gsdf rebuild", sed + "; gsdf tune; false"):
            err = self.shell(cmd); self.assertIn("`drive is 3.5`", err, cmd); self.assertIn('gsdf tune let "drive is 3.5"', err)
            code, out = self.t.cli("tune"); self.assertIn("drive is 3.5", out); self.assertEqual(self.shell("true"), "", "told once")
            self.assertEqual(self.claude("drive is 1", "drive is 3.5"), (0, ""), "putting it back needs no yes")
            self.assertEqual(self.theirs(), ["drive is 3.5"]); self.assertEqual(self.claude("drive is 3.5", "drive is 1")[0], 2, "theirs again")
        self.assertIn("`drive is 3.5`", self.shell("mv %s away" % self.FILE)); self.assertEqual(self.shell("mv away " + self.FILE), "")
        self.assertEqual(g.tune_state(self.t.pl)["gone"], {}); self.assertEqual(self.theirs(), ["drive is 3.5"])
        self.shell(sed); self.assertEqual(self.t.cli("tune", "let", "drive is 3.5")[0], 0); self.assertNotIn("3.5", self.t.cli("tune")[1])

    def test_tune_a_command_after_which_the_session_is_elsewhere(self):
        self.on(); self.person("drive is 2", "drive is 3"); other = Tree(order=["01"]); self.addCleanup(other.cleanup)
        self.hook("tune", "Bash", {"command": "x"}); self.person("drive is 3\n", "")
        code, err = self.hook("tuned", "Bash", {"command": "x"}, cwd=other.root); self.assertEqual(code, 2); self.assertIn("`drive is 3`", err)

    def test_tune_commands_side_by_side(self):
        self.on(); self.person("drive is 2", "drive is 3")
        self.hook("tune", "Bash", {}, id="a"); self.person("drive is 3\n", ""); self.hook("tune", "Bash", {}, id="b")
        self.assertEqual(self.hook("tuned", "Bash", {}, id="b"), (0, "")); self.assertIn("`drive is 3`", self.hook("tuned", "Bash", {}, id="a")[1])

    def test_tune_a_command_with_their_yes_or_without_harm_is_quiet(self):
        self.on(); self.person("drive is 2", "drive is 3.5"); self.t.cli("tune")
        self.assertEqual(self.shell("sed -i.bak 's/tone is 800/tone is 9/' " + self.FILE), "")
        self.assertEqual(self.shell("gsdf tune let 'drive is 3.5' && sed -i.bak 's/drive is 3.5/drive is 1/' " + self.FILE), "")
        self.assertIn("drive is 1", self.path().read_text())

    def test_tune_a_person_takes_out_their_own_line(self):
        self.on(); self.person("drive is 2", "drive is 3\nvibe is 4"); self.shell("true")
        self.person("vibe is 4\n", ""); self.assertEqual(self.shell("true"), "", "between two commands: their right")
        self.addCleanup(lambda: g.tune_kept({"tool_use_id": "%s denied" % self.t.root}).unlink(missing_ok=True))
        self.hook("tune", "Bash", {}, id="denied"); self.person("drive is 3\n", ""); self.assertEqual(self.shell("true"), "", "a command that never ran")
        self.assertEqual(g.tune_state(self.t.pl)["gone"], {}); self.assertEqual(self.theirs(), [])
        # While a command runs nobody can tell: it is told as a question, and other lines they saved stay theirs.
        self.person("tone is 800", "tone is 700")
        err = self.shell("true", during=lambda: self.put("tone is 600\n\nloop\n  play loud\nend\n"))
        self.assertIn("may have changed it themselves", err); self.assertEqual(self.theirs(), ["play loud"])

    def test_tune_rebuild_hands_over_and_a_release_needs_a_yes_to_this_text(self):
        self.on()
        code, out = self.t.cli("tune"); self.assertEqual(code, 0, out); self.assertIn("not ready to tune yet", out)
        code, out = self.t.cli("rebuild"); self.assertEqual(code, 0, out)
        self.assertEqual(out.strip().splitlines()[-1], "ready to tune: open the plugin in your DAW, change src/sound.tell, save and listen. Say when you are happy.")
        self.person("drive is 2", "drive is 3")
        code, out = self.t.cli("tune"); self.assertIn("ready to tune since", out); self.assertIn("yes to this text: no", out); self.assertIn("    1  drive is 3", out)
        code, out = self.t.cli("rebuild", "--release"); self.assertEqual(code, 1); self.assertIn("nobody said yes", out)
        self.assertEqual(self.built(), ["tuning"], "without a yes nothing is built")
        self.assertEqual(self.t.cli("tune", "yes")[0], 0); self.assertIn("yes to this text: yes", self.t.cli("tune")[1])
        code, out = self.t.cli("rebuild", "--release"); self.assertEqual(code, 0, out); self.assertNotIn("ready to tune", out)
        self.assertEqual(self.built(), ["tuning", "release"])
        self.person("tone is 800", "tone is 700")
        code, out = self.t.cli("rebuild", "--release"); self.assertEqual(code, 1); self.assertIn("changed since their yes", out)
        self.assertEqual(self.built(), ["tuning", "release"])
        # Tuning again after a release: the same file, their lines still known, and a new yes is needed.
        before = self.path().read_text(); self.assertEqual(self.t.cli("rebuild")[0], 0)
        self.assertEqual(self.path().read_text(), before); self.assertEqual(self.theirs(), ["drive is 3", "tone is 700"])
        self.assertIn("nobody said yes", self.t.cli("rebuild", "--release")[1])

    def test_tune_a_save_while_the_release_builds_is_told(self):
        g.save_config(self.t.pl, {"verify": {}, "release": "echo 'drive is 9' >> %s" % self.FILE}); self.on(); self.t.cli("tune", "yes")
        code, out = self.t.cli("rebuild", "--release"); self.assertEqual(code, 1); self.assertIn("changed while the release was built", out)

    def test_tune_a_failed_rebuild_is_not_ready(self):
        g.save_config(self.t.pl, {"verify": {}, "rebuild": "false"}); self.on()
        code, out = self.t.cli("rebuild"); self.assertEqual(code, 1); self.assertNotIn("ready to tune", out)
        self.assertIn("not ready to tune yet", self.t.cli("tune")[1])

    def test_tune_another_file_starts_afresh(self):
        self.on(); self.person("drive is 2", "drive is 3"); self.t.cli("tune"); g.write(self.t.root / "src" / "b.tell", "x is 1\n")
        self.t.cli("cfg", "tune", self.FILE); self.assertEqual(self.theirs(), ["drive is 3"], "the same file again keeps them")
        self.t.cli("cfg", "tune", "src/b.tell"); st = g.tune_state(self.t.pl); self.assertEqual((st["seen"], st["theirs"]), ("x is 1\n", []))
        os.remove(self.t.root / "src" / "b.tell"); code, out = self.t.cli("rebuild", "--release"); self.assertEqual(code, 1); self.assertIn("isn't there", out)

    def test_tune_unset_changes_nothing(self):
        self.person("drive is 2", "drive is 3"); self.assertEqual(self.claude("drive is 3", "drive is 1"), (0, ""))
        code, out = self.t.cli("rebuild"); self.assertEqual(code, 0); self.assertNotIn("tune", out)
        self.assertEqual(self.t.cli("rebuild", "--release")[0], 0); self.assertEqual(self.built(), ["tuning", "release"])
        self.assertNotEqual(self.t.cli("tune")[0], 0); self.assertEqual(self.shell("rm " + self.FILE), ""); self.assertFalse((self.t.pl / "tune.json").exists())

    def test_tune_hooks_come_with_the_install(self):
        """The settings part of install.sh, run on a made-up settings file, twice: each hook is there once."""
        part = re.search(r"\"\$DEST/bin/gsdf\" <<'PY'\n(.*?)\nPY\n", (ROOT / "install.sh").read_text(), re.S).group(1)
        f = self.t.root / "settings.json"
        for _ in range(2): subprocess.run([sys.executable, "-", str(f), "/x/bin/gsdf"], input=part, text=True, check=True, capture_output=True)
        h = json.loads(f.read_text())["hooks"]
        for ev, name, tools in (("PreToolUse", "tune", "Edit|Write|Bash"), ("PostToolUse", "tuned", "Edit|Write|Bash"), ("PostToolUseFailure", "tuned", "Bash")):
            self.assertEqual([x["matcher"] for x in h.get(ev, []) if x["hooks"][0]["command"].endswith(" hook " + name)], [tools], ev)


class CommitHooks(unittest.TestCase):
    """hooks/: a commit with a private name in a file, a file's name or the message is stopped. A made-up list and
    made-up names, a home folder and git settings of its own."""
    NAME = "Zorblatt"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="gsdf hooks ")); self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.home = self.dir / "home"; self.home.mkdir(); self.repo = self.dir / "a repo"; self.list = self.home / ".config" / "gsdf" / "denylist.txt"
        g.write(self.list, "# made up\nquuxcorp\n%s\n" % self.NAME.lower())
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "GSDF_DENYLIST"}
        self.env.update(HOME=str(self.home), GIT_CONFIG_GLOBAL=str(self.home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
        g.write(self.home / "gitconfig", "[user]\n\tname = t\n\temail = t@example.com\n")
        for d in ("hooks", "tests/checks"): shutil.copytree(ROOT / d, self.repo / d, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-qm", "start")
    def run_(self, *cmd): return subprocess.run(cmd, cwd=self.repo, env=self.env, capture_output=True, text=True)
    def git(self, *a):
        r = self.run_("git", *a); self.assertEqual(r.returncode, 0, r.stderr); return r.stdout
    def install(self): return self.run_("sh", "hooks/install.sh")
    def commit(self, *a):
        """(went through, what it said), and what it said never holds the name."""
        n = self.git("rev-list", "--count", "HEAD"); r = self.run_("git", "commit", *a); out = r.stdout + r.stderr
        self.assertEqual(r.returncode == 0, self.git("rev-list", "--count", "HEAD") != n, out)
        self.assertNotIn(self.NAME.lower(), out.lower()); return r.returncode == 0, out

    def test_a_private_name_is_not_committed(self):
        r = self.install(); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(self.install().returncode, 0, "twice is fine")
        self.assertEqual(self.git("status", "--porcelain"), "", "no file git knows changed")
        g.write(self.repo / "a.txt", "fine\n"); self.git("add", "."); self.assertTrue(self.commit("-qm", "a clean one")[0])
        g.write(self.repo / "a.txt", "made for %s\n" % self.NAME)
        ok, out = self.commit("-qam", "in a file"); self.assertFalse(ok); self.assertIn("a.txt:1: denylist entry #2", out)
        ok, out = self.commit("-qm", "one path", "a.txt"); self.assertFalse(ok, "the index of this commit, not the usual one")
        self.git("add", "a.txt"); g.write(self.repo / "a.txt", "fine\n"); self.assertFalse(self.commit("-qm", "only in the index")[0])
        self.git("add", "a.txt"); g.write(self.repo / ("%s.txt" % self.NAME), "x\n"); self.git("add", ".")
        ok, out = self.commit("-qm", "in a name"); self.assertFalse(ok); self.assertIn("***.txt (name):1: denylist entry #2", out)
        self.git("rm", "-qf", "%s.txt" % self.NAME)
        ok, out = self.commit("--allow-empty", "-qm", "thanks to %s" % self.NAME); self.assertFalse(ok); self.assertIn("commit message:1: denylist entry #2", out)

    def test_no_list_no_commit(self):
        self.install(); self.list.unlink()
        ok, out = self.commit("--allow-empty", "-qm", "x"); self.assertFalse(ok); self.assertIn(str(self.list), out)
        other = self.dir / "other.txt"; g.write(other, "something\n"); self.env["GSDF_DENYLIST"] = str(other)
        self.assertTrue(self.commit("--allow-empty", "-qm", "x")[0], "$GSDF_DENYLIST names another list")

    def test_install_leaves_another_hook_alone(self):
        mine = self.repo / ".git" / "hooks" / "commit-msg"; g.write(mine, "#!/bin/sh\nexit 0\n")
        r = self.install(); self.assertEqual(r.returncode, 1); self.assertIn("another commit-msg hook", r.stderr)
        self.assertEqual(mine.read_text(), "#!/bin/sh\nexit 0\n"); self.assertFalse((mine.parent / "pre-commit").exists(), "nothing half done")

    def test_a_hooks_folder_for_all_repos_has_to_go_on(self):
        every = self.dir / "every repo"; before = "[user]\n\tname = t\n\temail = t@example.com\n[core]\n\thooksPath = \"%s\"\n" % every
        g.write(self.home / "gitconfig", before)
        for h in ("pre-commit", "commit-msg"):
            g.write(every / h, '#!/bin/sh\nexec "$(git rev-parse --git-common-dir)/hooks/%s" "$@"\n' % h); (every / h).chmod(0o755)
        r = self.install(); self.assertEqual(r.returncode, 0, r.stderr); self.assertFalse(self.commit("--allow-empty", "-qm", self.NAME)[0])
        g.write(every / "commit-msg", "#!/bin/sh\nexit 0\n"); (every / "commit-msg").chmod(0o755)
        r = self.install(); self.assertEqual(r.returncode, 1); self.assertIn("commit-msg", r.stderr); self.assertNotIn("pre-commit", r.stderr)
        self.assertEqual((self.home / "gitconfig").read_text(), before)


if __name__ == "__main__":
    unittest.main()
