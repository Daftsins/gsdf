#!/usr/bin/env python3
"""No shipped plugin reads or carries a tuning file. Stdlib only.

  --build-dir <dir>   (a) inside every .clap, .vst3, .component and .app under it (check_branding.py's walk): no
                      *.gsdf, no *.extras.json, no folder named tuning
  --root <GSDF root>  (b) no shipped plugin source (sdk/tests/plugins/test, test_instrument, sdk/examples) and no SDK
                      header (sdk/include) has a C/C++ string literal naming a tuning file
  --binary <file>     (c) repeatable: the bytes of a shipped binary (or bundle) hold none of bin/gsdf's TUNING_MARKS (the
                      dev reader's tag, the tuning file's path); needs --root for bin/gsdf, which owns the list
  --self-test         plants each kind in a temp tree; each must fail naming the file

Each failure names the file.
"""
import argparse
import importlib.machinery
import importlib.util
import os
import re
import sys
import tempfile

EXTS = (".clap", ".vst3", ".component", ".app")  # check_branding.py's bundle kinds
SDK = os.path.join("plugin-kit", "framework", "sdk")
# The shipped plugin sources and every SDK header, relative to the GSDF root.
SHIPPED = [os.path.join(SDK, "tests", "plugins", p) for p in ("test", "test_instrument")]
SHIPPED.append(os.path.join(SDK, "examples"))
SHIPPED.append(os.path.join(SDK, "include"))
SOURCE_EXTS = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".m", ".mm")
# A tuning-file reader is a string literal naming a .gsdf, an .extras.json or a tuning folder. Only literals match
# (the quotes are in the pattern), so comments, "x.gsdfpreset" and the JS object window.gsdf do not.
READER = re.compile(r'"[^"\n]*(?:\.gsdf"|\.extras\.json"|\btuning[/\\][^"\n]*")')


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
            if name.endswith(".gsdf") or name.endswith(".extras.json") or name in ("values.json", "status.txt"):
                problems.append(f"{os.path.join(r, name)}: a tuning file inside a bundle")
    return problems, len(bundles)


def load_gsdf(root):
    """bin/gsdf of the GSDF root as a module (tests/test_docs.py's way): it owns TUNING_MARKS and tuning_marks_in."""
    loader = importlib.machinery.SourceFileLoader("gsdf_marks", os.path.join(root, "bin", "gsdf"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(mod)
    return mod


def check_binaries(root, binaries):
    gsdf = load_gsdf(root)
    problems = []
    for b in binaries:
        for mark in gsdf.tuning_marks_in(b):
            problems.append(f"{b}: holds {mark.decode()} — a release must not read a tuning file")
    return problems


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
                    problems.append(f"{path}: names a tuning file ({m.group(0)}): no shipped plugin source or SDK header reads one")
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
        open(os.path.join(res, "planted.gsdf"), "w").close()
        p, _ = check_bundles(build)
        expect(any("planted.gsdf" in x for x in p), "a .gsdf in a bundle fails naming it", p)
        os.remove(os.path.join(res, "planted.gsdf"))
        open(os.path.join(res, "v1.extras.json"), "w").close()
        p, _ = check_bundles(build)
        expect(any("v1.extras.json" in x for x in p), "an .extras.json in a bundle fails naming it", p)
        os.remove(os.path.join(res, "v1.extras.json"))
        for planted in ("values.json", "status.txt"):
            open(os.path.join(res, planted), "w").close()
            p, _ = check_bundles(build)
            expect(any(planted in x for x in p), f"a {planted} in a bundle fails naming it", p)
            os.remove(os.path.join(res, planted))
        os.makedirs(os.path.join(build, "Y.vst3", "Contents", "tuning"))
        p, _ = check_bundles(build)
        expect(any("tuning" in x for x in p), "a tuning folder in a bundle fails naming it", p)
        # Next to a bundle, not in it: a plugin's own tuning folder in the build tree is not shipped.
        os.rmdir(os.path.join(build, "Y.vst3", "Contents", "tuning"))
        os.makedirs(os.path.join(build, "tuning"))
        open(os.path.join(build, "tuning", "planted.gsdf"), "w").close()
        p, _ = check_bundles(build)
        expect(p == [], "a .gsdf outside every bundle is not a bundle's", p)

        root = os.path.join(t, "root")
        for top in SHIPPED:
            os.makedirs(os.path.join(root, top))
        src = os.path.join(root, SHIPPED[0], "plugin.cpp")

        def plugin(text):
            with open(src, "w") as f:
                f.write(text)
            return check_sources(root)

        p, n = plugin('#include <gsdf/blocks.h>\nstatic const char* k = "Fixture.gsdfpreset";\n')
        expect(p == [] and n == 1, "a plugin on the blocks alone passes", p)
        p, _ = plugin('#include <cstdio>\nvoid f() { std::fopen("tuning/planted.gsdf", "rb"); }\n')
        expect(any("plugin.cpp" in x for x in p), "a plugin naming a .gsdf fails naming the file", p)
        p, _ = plugin('static const char* k = "v1.extras.json";\n')
        expect(any("plugin.cpp" in x for x in p), "a plugin naming an .extras.json fails naming the file", p)
        p, _ = plugin('// tuning/planted.gsdf\n')
        expect(p == [], "a comment naming a .gsdf is not a reader", p)
        hdr = os.path.join(root, SDK, "include", "gsdf", "planted.h")
        os.makedirs(os.path.dirname(hdr))
        with open(hdr, "w") as f:
            f.write('static const char* k = "planted.gsdf";\n')
        p, _ = check_sources(root)
        expect(any("planted.h" in x for x in p), "an SDK header naming a tuning file fails naming it", p)
    root_here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    gsdf = load_gsdf(root_here)
    with tempfile.TemporaryDirectory() as t:
        def planted(name, data):
            path = os.path.join(t, name)
            with open(path, "wb") as f:
                f.write(data)
            return check_binaries(root_here, [path])

        p = planted("dev_tag", b"\0\0" + gsdf.TUNING_MARKS[0] + b"1\0")
        expect(any("dev_tag" in x and "holds gsdf-tuning-reader" in x for x in p), "a binary holding the reader's tag fails naming it", p)
        p = planted("dev_path", b"\0/src/x/tuning/values.json\0")
        expect(any("dev_path" in x and "holds tuning/values.json" in x for x in p), "a binary holding the file path fails naming it", p)
        p = planted("clean", b"\0\0a release binary\0")
        expect(p == [], "a clean binary passes", p)
    print("self-test " + ("passed" if fails == 0 else f"FAILED ({fails})"))
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build-dir")
    ap.add_argument("--root")
    ap.add_argument("--binary", action="append", default=[])
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.binary and not a.root:
        raise SystemExit("--binary needs --root (bin/gsdf owns the marks)")
    if not a.binary and (not a.build_dir or not a.root):
        raise SystemExit("needs --build-dir and --root, or --binary and --root")
    problems, bundles, sources = [], 0, 0
    if a.build_dir:
        pb, bundles = check_bundles(a.build_dir)
        problems += pb
    if a.root and a.build_dir:
        ps, sources = check_sources(a.root)
        problems += ps
    if a.binary:
        problems += check_binaries(a.root, a.binary)
    if a.build_dir and bundles == 0:
        problems.append(f"no bundle under {a.build_dir}: a check that looks at nothing must not pass")
    for p in problems:
        print("FAIL " + p)
    if problems:
        return 1
    if a.binary and not a.build_dir:
        print(f"ok none of {len(a.binary)} binaries holds a tuning mark")
        return 0
    print(f"ok no tuning in {bundles} bundles, and none of {sources} shipped sources and SDK headers names a tuning file"
          + (f", and none of {len(a.binary)} binaries holds a tuning mark" if a.binary else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
