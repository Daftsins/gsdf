#!/usr/bin/env python3
"""The release build of a baked plugin renders like the dev build that played those values. Stdlib only.

  --root <GSDF root>   (default: two folders up from this file)
  --thresholds <json>  the rates, block sizes (tests/thresholds.json) the renders run over
  --self-test          a value baked one float32 step off must be caught: every comparison must report a difference

In a temp folder the check makes four copies of GSDF Test's plugin.cpp (never the real one, whose sound the reference
recordings hold):
  dev/src/plugin.cpp     the original, with dev/src/tuning/values.json = {"duck_attack_ms": 7.3, "duck_release_ms":
                         333.3333} (neither is exact in float32, so the print-and-read-back round trip is exercised)
  baked/src/plugin.cpp   tune_bake_text(original, those values, "03", today) from bin/gsdf (what `gsdf tune bake` writes)
  orig/src/plugin.cpp    the untouched copy
A nested CMake project (the SDK as a subdirectory, tests/plugins as an include folder, as tests/render/tests.cmake does)
builds tests/render/render_plugin.cpp once per copy through gsdf_use_test_host: render_dev (GSDF_TUNING_FILE = the dev
values file), render_baked and render_orig (no define: the release form).

For every rate of rates_hz x block of block_sizes x quality live/offline, each renders 1 s with `--key burst --param
3=60` (a duck deep enough to show): render_dev and render_baked must be byte-identical with the same latency (the
first differing frame and both samples are printed), and render_dev must differ from render_orig (else the dev build
never read the file and the identity proves nothing).

Besides the renders, the baked plugin.cpp's table is read back: every constant must be the float32 the dev build played
(the file's number rounded to float32 as readTuningText's `(float)` does). The renders alone cannot see a constant one
float32 step off: the ducker's coefficients are floats, and a step in a time moves them below their own rounding
(measured 2026-12-11: 0 of 40 random one-step changes of each of duck_attack_ms and duck_release_ms changed one
sample at 48 kHz, block 37). So the constant comparison is what holds the bake bit-identical, and the renders hold
that the release build plays what the dev build played.

--self-test plants two breaks, each of which must be reported:
  one float32 step above the file's duck_release_ms in the baked constant  -> the constant comparison fails
  duck_release_ms baked 10 % above the file's (a change the renders do see) -> every render comparison fails with
                                                                              "differs at frame"
"""
import argparse
import datetime
import importlib.machinery
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# The ducker row the render moves (GSDF Test's table: 0 gain, 1 mix, 2 drive, 3 duck) and how deep: the render hash
# cases' own "moved" duck (tests/render/tests.cmake).
DUCK_PARAM, DUCK_PERCENT = 3, 60
# The values the dev build plays. Neither survives a float32 round trip as typed (7.3 and 333.3333 sit between floats).
VALUES = {"duck_attack_ms": 7.3, "duck_release_ms": 333.3333}
# The planted visible change: 10 % is far above the ducker's float rounding yet inside the row's 10 to 1000 ms range
# (333.3333 -> 366.67), and audible as a longer release.
PLANT_FACTOR = 1.10
# 1 s holds the key's first two bursts (first at 0.1 s, period 0.5 s: helpers/duck_burst.h), as the render hashes do.
SECONDS = 1


def load_gsdf(root):
    """bin/gsdf as a module, so bake has one implementation."""
    loader = importlib.machinery.SourceFileLoader("gsdf_bake_check", os.path.join(root, "bin", "gsdf"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(mod)
    return mod


def next_float32(x):
    """The float32 one step above x (the next bit pattern)."""
    bits = struct.unpack("<I", struct.pack("<f", x))[0]
    return struct.unpack("<f", struct.pack("<I", bits + 1))[0]


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def project(sdk, copies):
    """The nested project's CMakeLists.txt: one render target per copy of plugin.cpp."""
    plugins = sdk.replace("\\", "/") + "/tests/plugins"
    lines = [
        "cmake_minimum_required(VERSION 3.21)",
        "project(BakeCheck VERSION 0.1.0 LANGUAGES C CXX)",
        "set(CMAKE_CXX_STANDARD 17)",
        'add_compile_definitions(GSDF_TEST_PLUGINS_VERSION="${PROJECT_VERSION}")',
        f'add_subdirectory("{sdk.replace(chr(92), "/")}" gsdf-sdk EXCLUDE_FROM_ALL)',
    ]
    for name, (cpp, define) in copies.items():
        lines += [
            f'add_executable(render_{name} "{plugins}/tests/render/render_plugin.cpp" "{cpp.replace(chr(92), "/")}")',
            f'target_include_directories(render_{name} PRIVATE "{plugins}")',
            f"gsdf_use_test_host(render_{name})",
        ]
        if define:
            lines.append(f'target_compile_definitions(render_{name} PRIVATE GSDF_TUNING_FILE="{define.replace(chr(92), "/")}")')
    return "\n".join(lines) + "\n"


def run(cmd, log):
    r = subprocess.run(cmd, capture_output=True, text=True)
    with open(log, "a") as f:
        f.write("$ " + " ".join(cmd) + "\n" + r.stdout + r.stderr)
    return r


def build(src, out, targets, log):
    for cmd in (["cmake", "-G", "Ninja", "-S", src, "-B", out, "-DCMAKE_BUILD_TYPE=Release"],
                ["cmake", "--build", out, "--target", *targets]):
        r = run(cmd, log)
        if r.returncode != 0:
            tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-15:])
            return f"`{' '.join(cmd[:3])}` failed ({r.returncode}):\n{tail}"
    return None


def render(exe, thresholds, rate, block, quality, out):
    """(latency or None, error or None) of one render; the raw float32 stereo goes to `out`."""
    cmd = [exe, "--thresholds", thresholds, "--rate", str(rate), "--block", str(block), "--quality", quality,
           "--seconds", str(SECONDS), "--out", out, "--key", "burst", "--param", f"{DUCK_PARAM}={DUCK_PERCENT}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return None, f"{os.path.basename(exe)} exited {r.returncode}: {r.stderr.strip()[-200:]}"
    for line in r.stdout.splitlines():
        if line.startswith("latency "):
            return int(line.split()[1]), None
    return None, f"{os.path.basename(exe)} printed no latency"


def first_difference(a, b):
    """None when the two raw float32 stereo files are byte-identical; else a sentence naming the first differing frame."""
    with open(a, "rb") as f:
        x = f.read()
    with open(b, "rb") as f:
        y = f.read()
    if x == y:
        return None
    if len(x) != len(y):
        return f"lengths differ ({len(x)} and {len(y)} bytes)"
    i = next(k for k in range(len(x)) if x[k] != y[k])
    frame, ch = i // 8, (i % 8) // 4   # 2 channels x 4 bytes (float32) per frame
    sx = struct.unpack("<f", x[frame * 8 + ch * 4:frame * 8 + ch * 4 + 4])[0]
    sy = struct.unpack("<f", y[frame * 8 + ch * 4:frame * 8 + ch * 4 + 4])[0]
    return f"differs at frame {frame} channel {'LR'[ch]}: {sx!r} and {sy!r}"


def constants_differ(gs, cpp_text, values):
    """Rows of cpp_text's table whose float32 is not the float32 of the file's number: [(name, held, wanted)] as text."""
    bad = []
    for name, val, _lo, _hi, _unit, _line in gs.tuning_rows(cpp_text):
        if name in values and gs.f32(float(val)) != gs.f32(values[name]):
            bad.append((name, val, gs.f32_text(values[name])))
    return bad


def cases(thresholds):
    with open(thresholds) as f:
        th = json.load(f)
    return [(r, b, q) for r in th["rates_hz"]["value"] for b in th["block_sizes"]["value"] for q in ("live", "offline")]


def check(root, thresholds, selftest):
    gs = load_gsdf(root)
    sdk = os.path.join(root, "plugin-kit", "framework", "sdk")
    original = open(os.path.join(sdk, "tests", "plugins", "test", "plugin.cpp")).read()
    today = datetime.date.today().isoformat()
    fails, missed = [], []   # fails: what should hold and does not; missed: planted breaks nothing reported

    def expect(ok, what):
        print(f"  {'ok' if ok else 'FAIL'}  {what}")
        if not ok:
            fails.append(what)

    with tempfile.TemporaryDirectory() as t:
        values_file = os.path.join(t, "dev", "src", "tuning", "values.json")
        write(values_file, json.dumps(VALUES) + "\n")
        copies = {"dev": (os.path.join(t, "dev", "src", "plugin.cpp"), values_file)}
        write(copies["dev"][0], original)
        baked, moves = gs.tune_bake_text(original, VALUES, "03", today)
        expect(len(moves) == 2, f"bake moved both rows ({[m[0] for m in moves]})")
        write(os.path.join(t, "baked", "src", "plugin.cpp"), baked)
        copies["baked"] = (os.path.join(t, "baked", "src", "plugin.cpp"), None)
        bad = constants_differ(gs, baked, VALUES)
        expect(not bad, "every baked constant is the float32 the dev build played" + (f": {bad}" if bad else ""))
        if selftest:
            step = dict(VALUES, duck_release_ms=next_float32(gs.f32(VALUES["duck_release_ms"])))
            text, _ = gs.tune_bake_text(original, step, "03", today)
            found = constants_differ(gs, text, VALUES)
            if found:
                print(f"  ok  FAIL (planted one float32 step off) baked constant differs: {found}")
            else:
                print("  FAIL  one float32 step off was NOT caught by the constant comparison")
                missed.append("one float32 step off")
            far = dict(VALUES, duck_release_ms=VALUES["duck_release_ms"] * PLANT_FACTOR)
            text, _ = gs.tune_bake_text(original, far, "03", today)
            write(os.path.join(t, "offvisible", "src", "plugin.cpp"), text)
            copies["offvisible"] = (os.path.join(t, "offvisible", "src", "plugin.cpp"), None)
        else:
            write(os.path.join(t, "orig", "src", "plugin.cpp"), original)
            copies["orig"] = (os.path.join(t, "orig", "src", "plugin.cpp"), None)
        src, out, log = os.path.join(t, "project"), os.path.join(t, "out"), os.path.join(t, "build.log")
        write(os.path.join(src, "CMakeLists.txt"), project(sdk, copies))
        err = build(src, out, [f"render_{n}" for n in copies], log)
        expect(err is None, "the dev, baked and comparison renderers build" + (f": {err}" if err else ""))
        if err:
            return 1
        exe = {n: os.path.join(out, f"render_{n}") for n in copies}
        other = "offvisible" if selftest else "baked"
        for rate, block, quality in cases(thresholds):
            tag = f"{rate} Hz, block {block}, {quality}"
            files = {n: os.path.join(t, f"{n}_{rate}_{block}_{quality}.f32") for n in exe}
            lat, errs = {}, []
            for n in exe:
                lat[n], e = render(exe[n], thresholds, rate, block, quality, files[n])
                if e:
                    errs.append(e)
            if errs:
                expect(False, f"{tag}: {errs[0]}")
                continue
            diff = first_difference(files["dev"], files[other])
            if selftest:
                # The planted change must show: a comparison that stayed equal would trust a wrong baked value.
                if diff:
                    print(f"  ok  FAIL (planted +10 % release) {tag}: {diff}")
                else:
                    print(f"  FAIL  {tag}: the planted release was NOT caught")
                    missed.append(tag)
                continue
            expect(diff is None and lat["dev"] == lat["baked"],
                   f"{tag}: the baked release renders like the dev build"
                   + (f" -- FAIL {diff}" if diff else f" (latency {lat['dev']} vs {lat['baked']})" if lat["dev"] != lat["baked"] else ""))
            ref = first_difference(files["dev"], files["orig"])
            expect(ref is not None, f"{tag}: the dev build plays the file's values (differs from the untouched plugin)")
    if selftest:
        ok = not fails and not missed
        print("self-test " + ("passed" if ok else "FAILED") + f" (planted breaks not reported: {len(missed)}; setup failures: {len(fails)})")
        return 0 if ok else 1
    print("tuning bake check " + ("passed" if not fails else f"FAILED ({len(fails)})"))
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)))
    ap.add_argument("--thresholds")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    thr = a.thresholds or os.path.join(root, "plugin-kit", "framework", "sdk", "tests", "plugins", "tests", "thresholds.json")
    return check(root, os.path.abspath(thr), a.self_test)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
