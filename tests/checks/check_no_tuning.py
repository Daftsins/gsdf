#!/usr/bin/env python3
"""No shipped plugin reads or carries a tuning file. Stdlib only.

  --build-dir <dir>   (a) inside every .clap, .vst3, .component and .app under it (check_branding.py's walk): no
                      *.gsdf, no *.extras.json, no folder named tuning
  --root <GSDF root>  (b) no source of the shipped plugins (sdk/tests/plugins/test, test_instrument, tests/apply and
                      sdk/examples) includes <gsdf/chain_file.h> or <gsdf/block_chain.h>: GSDF Bench
                      (sdk/tools/bench) is their one reader
  --self-test         plants one of each in a temp tree; each must fail naming the file

Each failure names the file.
"""
import argparse
import os
import re
import sys
import tempfile

EXTS = (".clap", ".vst3", ".component", ".app")  # check_branding.py's bundle kinds
SDK = os.path.join("plugin-kit", "framework", "sdk")
# The shipped plugins' sources, relative to the GSDF root. The Bench (sdk/tools/bench) is not among them: it is the
# one reader of a .gsdf.
SHIPPED = [os.path.join(SDK, "tests", "plugins", p) for p in ("test", "test_instrument", os.path.join("tests", "apply"))]
SHIPPED.append(os.path.join(SDK, "examples"))
SOURCE_EXTS = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".m", ".mm")
READER = re.compile(r'^\s*#\s*include\s*[<"]gsdf/(chain_file|block_chain)\.h[>"]', re.M)


def bundle_root(parts):
    """Index of the outermost bundle folder in a path's parts, or None (check_branding.py's)."""
    for i, p in enumerate(parts):
        if p.endswith(EXTS):
            return i
    return None


def check_bundles(build_dir):
    problems, bundles = [], set()
    for r, dirs, files in os.walk(build_dir, followlinks=False):
        dirs[:] = [d for d in dirs if d != "CMakeFiles"]
        rel_parts = os.path.relpath(r, build_dir).split(os.sep)
        i = bundle_root(rel_parts)
        if i is None:
            continue
        bundles.add("/".join(rel_parts[:i + 1]))
        for d in dirs:
            if d.lower() == "tuning":
                problems.append(f"{os.path.join(r, d)}: a tuning folder inside a bundle")
        for name in files:
            if name.endswith(".gsdf") or name.endswith(".extras.json"):
                problems.append(f"{os.path.join(r, name)}: a tuning file inside a bundle")
    return problems, len(bundles)


def check_sources(root):
    problems, seen = [], 0
    for top in SHIPPED:
        base = os.path.join(root, top)
        if not os.path.isdir(base):
            problems.append(f"{base}: not there (the list of shipped sources is out of date)")
            continue
        for r, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ("build", "CMakeFiles", ".git")]
            for name in files:
                if not name.endswith(SOURCE_EXTS):
                    continue
                path = os.path.join(r, name)
                seen += 1
                with open(path, encoding="utf-8", errors="replace") as f:
                    m = READER.search(f.read())
                if m:
                    problems.append(f"{path}: includes <gsdf/{m.group(1)}.h>, which only GSDF Bench may read")
    return problems, seen


def self_test():
    fails = 0

    def expect(ok, what, got):
        nonlocal fails
        print(f"  {'ok' if ok else 'FAIL'}  {what}: {got}")
        if not ok:
            fails += 1

    with tempfile.TemporaryDirectory() as t:
        build = os.path.join(t, "build")
        res = os.path.join(build, "X.clap", "Contents", "Resources")
        os.makedirs(res)
        open(os.path.join(res, "readme.txt"), "w").close()
        p, n = check_bundles(build)
        expect(p == [] and n == 1, "a clean bundle passes", p)
        open(os.path.join(res, "current.gsdf"), "w").close()
        p, _ = check_bundles(build)
        expect(any("current.gsdf" in x for x in p), "a .gsdf in a bundle fails naming it", p)
        os.remove(os.path.join(res, "current.gsdf"))
        open(os.path.join(res, "v1.extras.json"), "w").close()
        p, _ = check_bundles(build)
        expect(any("v1.extras.json" in x for x in p), "an .extras.json in a bundle fails naming it", p)
        os.remove(os.path.join(res, "v1.extras.json"))
        os.makedirs(os.path.join(build, "Y.vst3", "Contents", "tuning"))
        p, _ = check_bundles(build)
        expect(any("tuning" in x for x in p), "a tuning folder in a bundle fails naming it", p)
        # Next to a bundle, not in it: a plugin's own tuning folder in the build tree is not shipped.
        os.rmdir(os.path.join(build, "Y.vst3", "Contents", "tuning"))
        os.makedirs(os.path.join(build, "tuning"))
        open(os.path.join(build, "tuning", "current.gsdf"), "w").close()
        p, _ = check_bundles(build)
        expect(p == [], "a .gsdf outside every bundle is not a bundle's", p)

        root = os.path.join(t, "root")
        for top in SHIPPED:
            os.makedirs(os.path.join(root, top))
        src = os.path.join(root, SHIPPED[0], "plugin.cpp")
        with open(src, "w") as f:
            f.write("#include <gsdf/blocks.h>\n")
        p, n = check_sources(root)
        expect(p == [] and n == 1, "a plugin on the blocks alone passes", p)
        for header in ("chain_file", "block_chain"):
            with open(src, "w") as f:
                f.write(f"#include <gsdf/blocks.h>\n#  include \"gsdf/{header}.h\"\n")
            p, _ = check_sources(root)
            expect(any("plugin.cpp" in x and header in x for x in p),
                   f"a plugin including {header}.h fails naming the file", p)
    print("self-test " + ("passed" if fails == 0 else f"FAILED ({fails})"))
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir")
    ap.add_argument("--root")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.build_dir or not a.root:
        raise SystemExit("needs --build-dir and --root")
    pb, bundles = check_bundles(a.build_dir)
    ps, sources = check_sources(a.root)
    problems = pb + ps
    if bundles == 0:
        problems.append(f"no bundle under {a.build_dir}: a check that looks at nothing must not pass")
    for p in problems:
        print("FAIL " + p)
    if problems:
        return 1
    print(f"ok no tuning in {bundles} bundles, and none of {sources} shipped sources includes the reader")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
