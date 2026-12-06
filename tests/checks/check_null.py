#!/usr/bin/env python3
"""A plugin renders exactly like GSDF Bench running its chain file: every sample and the latency, over the thresholds'
rates_hz x block_sizes x {live, offline}. Stdlib only.

  --name <plugin name>       what a failure is named by (the plugin's own name)
  --plugin-exe <exe>         the plugin's render driver (tests/render/render_plugin.cpp with its plugin.cpp)
  --bench-exe <exe>          the Bench's render driver (the same file built with GSDF_RENDER_BENCH)
  --chain <file.gsdf>        the chain the Bench opens before activate (the plugin's tuning/current.gsdf)
  --thresholds <json>        tests/thresholds.json: the grid, never retyped here
  --key burst                the same key on both sides (an effect with a keyed block)
  --midi <file.mid>          an instrument: it plays the file and writes its voices' sum, which the Bench is fed
  --seconds <s>              render length (default 1: the key's first two bursts, duck_burst.h)
  --self-test                fake drivers: a planted block type must fail naming plugin and block, one changed
                             sample and a changed latency must each fail naming the setting

The plugin renders first and writes what went into its chain (its stimulus, or for an instrument the sum of its
voices); the Bench renders exactly that with the chain, and the two outputs are compared byte for byte.

Fails as  FAIL <name>: <chain>: <refusal>                     (the Bench refused the chain; the block is named)
          FAIL <name> <rate> Hz block <n> <quality>: differs at sample <i> (<a> vs <b>)
          FAIL <name> <rate> Hz block <n> <quality>: latency <a> vs <b>
"""
import argparse
import concurrent.futures
import json
import os
import struct
import subprocess
import sys
import tempfile

QUALITIES = ["live", "offline"]
REFUSED = 3  # the Bench driver's exit code for a chain it refuses (render_plugin.cpp)


def grid(thresholds_path):
    with open(thresholds_path) as f:
        th = json.load(f)
    return [int(r) for r in th["rates_hz"]["value"]], [int(b) for b in th["block_sizes"]["value"]]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    latency = None
    for line in r.stdout.splitlines():
        if line.startswith("latency "):
            latency = int(line.split()[1])
    return r, latency


def one(opts, rate, block, quality, work):
    """None when the two renders are the same in every byte and latency; else the failure line."""
    tag = f"{opts.name} {rate} Hz block {block} {quality}"
    common = ["--thresholds", opts.thresholds, "--rate", str(rate), "--block", str(block), "--quality", quality,
              "--seconds", str(opts.seconds)]
    key = ["--key", opts.key] if opts.key else []
    fed, plug, bench = (os.path.join(work, f"{n}_{rate}_{block}_{quality}.f32") for n in ("fed", "plugin", "bench"))
    if opts.midi:
        pcmd = [opts.plugin_exe] + common + ["--out", plug, "--midi", opts.midi, "--voices-out", fed]
    else:
        pcmd = [opts.plugin_exe] + common + ["--out", plug, "--stimulus-out", fed] + key
    r, plat = run(pcmd)
    if r.returncode != 0 or plat is None:
        return f"FAIL {tag}: the plugin's driver failed ({r.returncode}): {(r.stderr or r.stdout).strip()}"
    r, blat = run([opts.bench_exe] + common + ["--out", bench, "--in", fed, "--chain", opts.chain] + key)
    if r.returncode == REFUSED:
        why = next((l[len("refused: "):] for l in r.stdout.splitlines() if l.startswith("refused: ")), r.stdout.strip())
        return f"FAIL {opts.name}: {opts.chain}: {why}"
    if r.returncode != 0 or blat is None:
        return f"FAIL {tag}: the Bench's driver failed ({r.returncode}): {(r.stderr or r.stdout).strip()}"
    if plat != blat:
        return f"FAIL {tag}: latency {plat} vs {blat}"
    with open(plug, "rb") as f:
        a = f.read()
    with open(bench, "rb") as f:
        b = f.read()
    if not a:
        return f"FAIL {tag}: the plugin rendered nothing"
    if a == b:
        return None
    if len(a) != len(b):
        return f"FAIL {tag}: {len(a)} bytes vs {len(b)}"
    i = next(k for k in range(0, len(a), 4) if a[k:k + 4] != b[k:k + 4])
    x, y = struct.unpack("<f", a[i:i + 4])[0], struct.unpack("<f", b[i:i + 4])[0]
    frame, ch = divmod(i // 4, 2)  # interleaved stereo float32 (golden_io.h's format)
    return f"FAIL {tag}: differs at sample {frame} ({x:.9g} vs {y:.9g}), channel {ch}"


def check(opts):
    rates, blocks = grid(opts.thresholds)
    jobs = [(r, b, q) for r in rates for b in blocks for q in QUALITIES]
    if not jobs:
        print("FAIL no settings: a check that renders nothing must not pass")
        return 1
    with tempfile.TemporaryDirectory() as work:
        with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
            results = list(pool.map(lambda j: one(opts, *j, work), jobs))
    bad = [r for r in results if r]
    for line in dict.fromkeys(bad):  # a refusal is the same line at every setting: said once
        print(line)
    if bad:
        return 1
    print(f"ok {opts.name}: {len(jobs)} settings, every sample and the latency the same as the Bench running "
          f"{os.path.basename(opts.chain)}")
    return 0


# A fake render driver for the self-test: it "renders" its input (the fed file, or a ramp it makes) scaled by the
# chain's gain, and refuses a chain naming a block outside a small list. FAKE_FLIP changes one sample of the
# plugin's render, FAKE_LATENCY the plugin's latency.
FAKE_DRIVER = r'''#!/usr/bin/env python3
import json, os, struct, sys
a = sys.argv[1:]
def arg(k):
    return a[a.index(k) + 1] if k in a else None
rate, block, seconds = int(arg("--rate")), int(arg("--block")), float(arg("--seconds"))
n = int(round(rate * seconds))
latency = 28
if arg("--chain"):
    text = open(arg("--chain")).read()
    for b in json.loads(text)["chain"]:
        for x in [b] + b.get("wet", []):
            if x["block"] not in ("gain", "parallel", "tanh_saturator", "ducker"):
                print('refused: %s, line 1: block "%s" is not in this Bench\'s block list'
                      % (os.path.basename(arg("--chain")), x["block"]))
                sys.exit(3)
    data = open(arg("--in"), "rb").read()
else:
    data = struct.pack("<%df" % (2 * n), *[((i * 7919) % 1000) / 1000.0 for i in range(2 * n)])
    open(arg("--stimulus-out") or arg("--voices-out"), "wb").write(data)
    if os.environ.get("FAKE_FLIP") == "%d/%d" % (rate, block):
        v = bytearray(data)
        v[8 * 100] ^= 0x01
        data = bytes(v)
    latency = int(os.environ.get("FAKE_LATENCY", "28"))
open(arg("--out"), "wb").write(data)
print("latency", latency)
'''


def self_test():
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "fake_driver")
        with open(exe, "w") as f:
            f.write(FAKE_DRIVER)
        os.chmod(exe, 0o755)
        th = os.path.join(d, "thresholds.json")
        with open(th, "w") as f:
            json.dump({"rates_hz": {"value": [44100, 48000]}, "block_sizes": {"value": [1, 37]}}, f)
        chain = os.path.join(d, "current.gsdf")
        with open(chain, "w") as f:
            json.dump({"format": 1, "chain": [{"id": "mix", "block": "parallel", "settings": {"mix": 0}, "wet": [
                {"id": "drive", "block": "tanh_saturator", "settings": {"drive": 2}}]}]}, f, indent=2)
        planted = os.path.join(d, "planted", "current.gsdf")
        os.makedirs(os.path.dirname(planted))
        with open(chain) as f:
            text = f.read()
        with open(planted, "w") as f:
            f.write(text.replace('"tanh_saturator"', '"planted_missing_block"'))

        def go(c, env=None):
            e = dict(os.environ)
            e.pop("FAKE_FLIP", None)
            e.pop("FAKE_LATENCY", None)
            e.update(env or {})
            return subprocess.run([sys.executable, os.path.abspath(__file__), "--name", "Fake Plugin", "--plugin-exe",
                                   exe, "--bench-exe", exe, "--chain", c, "--thresholds", th, "--seconds", "0.01"],
                                  capture_output=True, text=True, env=e)

        def expect(ok, what, r):
            nonlocal fails
            print(f"  {'ok' if ok else 'FAIL'}  {what}: {(r.stdout + r.stderr).strip()}")
            if not ok:
                fails += 1

        r = go(chain)
        expect(r.returncode == 0, "the same renders pass", r)
        r = go(planted)
        expect(r.returncode != 0 and "FAIL Fake Plugin: " in r.stdout and "planted_missing_block" in r.stdout,
               "a planted block type fails naming the plugin and the block", r)
        r = go(chain, {"FAKE_FLIP": "48000/37"})
        expect(r.returncode != 0 and "FAIL Fake Plugin 48000 Hz block 37 live: differs at sample 100" in r.stdout,
               "one changed sample fails naming the setting and the sample", r)
        r = go(chain, {"FAKE_LATENCY": "29"})
        expect(r.returncode != 0 and "latency 29 vs 28" in r.stdout, "a changed latency fails", r)
    print("self-test " + ("passed" if fails == 0 else f"FAILED ({fails})"))
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name")
    ap.add_argument("--plugin-exe")
    ap.add_argument("--bench-exe")
    ap.add_argument("--chain")
    ap.add_argument("--thresholds")
    ap.add_argument("--key", choices=["burst"])
    ap.add_argument("--midi")
    ap.add_argument("--seconds", type=float, default=1.0)
    ap.add_argument("--self-test", action="store_true")
    opts = ap.parse_args(argv)
    if opts.self_test:
        return self_test()
    missing = [k for k in ("name", "plugin_exe", "bench_exe", "chain", "thresholds") if not getattr(opts, k)]
    if missing:
        raise SystemExit("needs " + ", ".join("--" + k.replace("_", "-") for k in missing))
    return check(opts)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
