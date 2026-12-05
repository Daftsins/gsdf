#!/usr/bin/env python3
"""Bring the Sonore SDK's missing files over to the GSDF SDK, renamed, with one program.

GSDF's SDK was forked from Sonore's at the commit named in plugin-kit/framework/ORIGIN. Only
part of the fork's files came along at 2.0.0 (headers, examples, cmake, docs); the SDK's own
tests, scripts, package.json and CI did not. This script brings those over and renames them,
so the rename is reviewable (the diff it writes) and repeatable (re-run after a rule change).

    fork_sync.py fidelity   prove the rename rules reproduce the 2.0.0 rename on every shared file
    fork_sync.py compare    list Sonore's tree against GSDF's (renames mapped); exit 1 when any is missing
    fork_sync.py bring      copy the missing files over, renamed; write the rename diff
    fork_sync.py clean      delete what `bring` brought over (same list), to start from a clean slate
    fork_sync.py fixtures --prove   run Sonore's font/SVG generators with pinned tools; each must reproduce Sonore's bytes
    fork_sync.py fixtures   run the renamed generators; fonts differ from Sonore's only in names; copy them back
    fork_sync.py ci [WORKFLOW]   every command the CI workflow runs exists: each `npm run X` is a package.json
                            script, each `node`/`python` file and `cmake -S` folder is under plugin-kit/framework

Python 3 standard library only.
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FW = REPO / "plugin-kit" / "framework"
# The commit that holds the 2.0.0 rename of every file both trees share (GSDF repo history).
REFERENCE = "4cc31be"

# --- rename rules -------------------------------------------------------------------------------
def _rename_len(m):
    """wcsncmp(x, L"Literal", N) / strncmp: N is the literal's length, so it follows the literal."""
    literal, count = m.group(2), int(m.group(3))
    renamed = rename_text(literal)
    return "%s%s\", %d)" % (m.group(1), renamed, len(renamed) if count == len(literal) else count)


def _rename_endpoint(m):
    """endpointNameNotification("Name", N, out): N is the name's length (midi_osc_test.cpp)."""
    renamed = rename_text(m.group(1))
    return 'endpointNameNotification("%s", %d,' % (renamed, len(renamed))


def _endpoint_words(m):
    """The two packet words that test expects for a 6-byte endpoint name: UMP Endpoint Name
    Notification (status 0x003, form complete) carries the name's first 2 bytes in word 0 under
    0xF003, the next 4 bytes in word 1, zero padded. Recomputed from the renamed name."""
    name = rename_text(_ENDPOINT_OLD).encode()
    if len(name) > 6:
        raise ValueError("the renamed endpoint name no longer fits the two words the test checks")
    b = name.ljust(6, b"\0")
    return "0xF003%02X%02Xu, 0x%02X%02X%02X%02Xu" % tuple(b)


def _fnv1a_label(ident):
    """uiOriginLabel() of ui_assets.h: the id's letters and digits lowered, the rest hyphens
    (40 at most), then the FNV-1a hash of the whole id as eight hex digits."""
    label = ""
    for c in ident.encode():
        if len(label) >= 40:
            break
        ch = chr(c).lower() if 65 <= c <= 90 else chr(c)
        if ch.isascii() and (ch.isalpha() or ch.isdigit()):
            label += ch
        elif label and label[-1] != "-":
            label += "-"
    if not label:
        label = "plugin"
    if label[-1] != "-":
        label += "-"
    h = 2166136261
    for c in ident.encode():
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return label + "%08x" % h


_ENDPOINT_OLD = "Sonore"
_ORIGIN_ID = "com.sonorie.example.saturator"
_ORIGIN_OLD = _fnv1a_label(_ORIGIN_ID)


def _origin_label(m):
    """sdk_tests.cpp compares uiOriginLabel(<renamed id>) with a literal made from the OLD id's
    label; the hash part depends on the id, so the literal is recomputed from the renamed id."""
    return '"%s"' % _fnv1a_label(rename_text(_ORIGIN_ID))


# Ordered, specific before general. Each is (pattern, replacement); sources: the 2.0.0 entry of
# sdk/CHANGELOG.md and what commit 4cc31be wrote for the same text. A replacement is a string or a
# function of the match, for a value that is derived from the renamed text (a length, a hash).
RULES = [
    # derived values: a number or hash computed from a name changes with the name
    (r'(wcsncmp\(\w+, L")(\w+)", (\d+)\)', _rename_len),
    (r'endpointNameNotification\("([^"]+)", \d+,', _rename_endpoint),
    (r"0xF003536Fu, 0x6E6F7265u", _endpoint_words),
    (r'"' + re.escape(_ORIGIN_OLD) + '"', _origin_label),
    # contact, policy and community text: Sonorie's people, address, chat and marketplace are not
    # GSDF's, so none of them becomes a GSDF one; where a sentence names one, it points at the
    # GSDF repository (4cc31be wrote no contact address either)
    (r"email \*\*support@sonorie\.com\*\* with\n`SECURITY` in the subject\.",
     "open an issue on the GSDF repository that says only that you have a\n`SECURITY` report, without details, and a private way to send it will be arranged there."),
    (r"Licensing or naming questions: \*\*legal@sonorie\.com\*\*\.",
     "Licensing or naming questions: open an issue on the [GSDF repository](https://github.com/Daftsins/gsdf/issues)."),
    (r"\*\*\[Discord\]\(https://discord\.gg/[A-Za-z0-9]+\)\*\*:",
     "**[The issue tracker](https://github.com/Daftsins/gsdf/issues)**:"),
    (r'"Sonore" and "Sonorie" are names, not part of', '"GSDF" is a name, not part of'),
    (r"The marketplace's Windows binaries are cross-built", "Windows plugin binaries are often cross-built"),
    (r"the compiler the Windows build farm uses", "the compiler a cross-built Windows plugin uses"),
    (r"the Sonorie studio's", "the studio's"),
    (r"Sonorie's entitlement is checked by the", "An entitlement is checked by the"),
    (r"author: Sonorie\b", "author: Daftsins"),
    # licensing was removed at 2.0.0 (sdk/CHANGELOG.md "Sonorie's marketplace licensing removed"),
    # so the security policy no longer lists it
    (r"transport, and the\n  licence activation path in `license_runtime\.h`\.", "transport."),
    (r"- \*\*Licence enforcement being defeatable on a machine its owner controls\.\*\*\n"
     r"  The offline activation model is documented as clock-rollback-defeatable in\n"
     r"  `license_runtime\.h`; that is an accepted trade, not a vulnerability\.\n", ""),
    (r"The SDK is header-only and has no tagged release yet \(`<sonore/version\.h>`\nsays 1\.0\.0, the version the first one will carry\): fixes land on `main`, and",
     "The SDK is header-only; `<gsdf/version.h>` says which version a build has and\n`sdk/CHANGELOG.md` what changed: fixes land on `main`, and"),
    # where the kit's checkout is: Sonore's repository root is plugin-kit/framework/ of a clone of this
    # repository, so the server a README tells people to register sits one path deeper. Only the README
    # forms: the "/path/to/gsdf-sdk/scripts/..." comments in shared files are 4cc31be's, kept as it wrote them
    (r'"\$HOME/sonore-sdk/scripts/mcp-server\.mjs"', '"$HOME/gsdf-sdk/plugin-kit/framework/scripts/mcp-server.mjs"'),
    (r'(?m)^(\s+"args": \[")/path/to/sonore-sdk/scripts/', r"\1/path/to/gsdf-sdk/plugin-kit/framework/scripts/"),
    # URLs, addresses and organisation names, as 4cc31be wrote them (repository: Daftsins/gsdf)
    (r"https://github\.com/SonorieAI/sonore-sdk(\.git)?", r"https://github.com/Daftsins/gsdf"),
    (r"SonorieAI/sonore-sdk", r"Daftsins/gsdf"),
    (r"https://sonorie\.com", r"https://github.com/Daftsins/gsdf"),
    (r"sonore\.dev", r"gsdf.dev"),
    (r"email \*\*[a-z]+@sonorie\.com\*\*", r"message **github.com/Daftsins**"),
    (r"[a-z]+@sonorie\.com", r"github.com/Daftsins"),
    # the Android bridge: Sonore's package com.sonorie.sonore, GSDF's dev.gsdf.sdk (as at 4cc31be)
    (r"com\.sonorie\.sonore", r"dev.gsdf.sdk"),
    (r"com_sonorie_sonore", r"dev_gsdf_sdk"),
    (r"com/sonorie/sonore", r"dev/gsdf/sdk"),
    (r"com\.sonorie\.", r"dev.gsdf."),
    (r"\bSonorie's\b", r"GSDF's"),
    (r"\bSonorie\b", r"GSDF"),
    (r"sonorie", r"gsdf"),
    # AU / AAX manufacturer code Sonr and subtype Snr<digit> (GSDF: Gsdf, Gsd<digit>)
    (r"\bSonr\b", r"Gsdf"),
    (r"\bSnr(?=\d)", r"Gsd"),
    # product names
    (r"\bSonore SDK\b", r"GSDF SDK"),
    (r"sonore-sdk", r"gsdf-sdk"),
    # identifiers: case-preserving
    (r"SONORE", r"GSDF"),
    (r"sonore", r"gsdf"),
    (r"Sonore(?=[A-Z0-9_])", r"Gsdf"),
    # bare prose
    (r"\bSonore\b", r"GSDF"),
]
COMPILED = [(re.compile(p), r) for p, r in RULES]


def expand(m, rep):
    return rep(m) if callable(rep) else m.expand(rep)

# Path map, explicit (the one path that does not follow the identifier rules), as at 4cc31be.
PATH_MAP = {
    "sdk/android/java/com/sonorie/sonore/SonoreBridge.java": "sdk/android/java/dev/gsdf/sdk/GsdfBridge.java",
}

# Files removed on purpose, path -> reason (sdk/CHANGELOG.md must name each).
_LIC = "2.0.0 bullet \"Sonorie's marketplace licensing removed\" (license.h, license_runtime.h)"
REMOVED = {
    "sdk/include/sonore/license.h": _LIC,
    "sdk/include/sonore/license_runtime.h": _LIC,
    "sdk/tests/license_test.cpp": _LIC + "; its add_test was dropped from sdk/CMakeLists.txt at 2.0.0",
    "sdk/tests/licence_overlay_test.cpp": _LIC + "; its add_test was dropped from sdk/CMakeLists.txt at 2.0.0",
}

# Shared files GSDF changed by hand at 2.0.0 on purpose, path -> the CHANGELOG bullet it comes from.
_PROSE = ("prose about Sonorie's studio, clone steps or Discord, rewritten by hand in 4cc31be; no CHANGELOG "
          "bullet names it (the 2.0.0 entry says only \"Renamed, a clean break\")")
HAND_CHANGED = {
    # attribution files (Apache-2.0 s.4(d)): written by hand, not renamed
    "NOTICE": "attribution written by hand at 2.0.0 (the NOTICE file the 2.0.0 entry's ORIGIN/NOTICE credit comes from)",
    "THIRD_PARTY_NOTICES.md": "attribution file: keeps the Sonore name on purpose (test_core credit list)",
    # \"Sonorie's marketplace licensing removed\"
    "llms.txt": "generated index, hand-kept since the fork: relative links, and license.h dropped (2.0.0 bullet \"Sonorie's marketplace licensing removed\")",
    "llms-full.txt": "license.h section dropped (2.0.0 bullet \"Sonorie's marketplace licensing removed\")",
    "sdk/include/sonore/clap_wrapper.h": "licence gate removed (2.0.0 bullet \"Sonorie's marketplace licensing removed\", \"the CLAP wrapper's licence gate\")",
    # the version line
    "sdk/include/sonore/version.h": "version 1.0.0 -> 2.0.0 (2.0.0 entry: the first GSDF SDK)",
    "sdk/CMakeLists.txt": "project VERSION 2.0.0, licensing tests and the advapi32 licence comment dropped (2.0.0 bullets: the first GSDF SDK; licensing removed)",
    # \"The CLAP bundle is signed on macOS\"
    "sdk/cmake/SonoreSDKHelpers.cmake": "_gsdf_adhoc_sign for the CLAP bundle (2.0.0 bullet \"The CLAP bundle is signed on macOS\")",
    # \"GainT renders the same at every block size\"
    "sdk/include/sonore/shaping.h": "GainT ramp carried by += step_ (2.0.0 bullet \"GainT renders the same at every block size\")",
    # the history move
    "sdk/CHANGELOG.md": "Sonore's history moved to docs/sonore-history.md, a new GSDF changelog (2.0.0 entry header)",
    # hand-rewritten prose and credit, not named by a CHANGELOG bullet (see the SUMMARY's Deviations)
    "sdk/README.md": "README rewritten for GSDF with the Sonore credit (4cc31be; credit per NOTICE); " + _PROSE,
    "skills/sonore-sdk/SKILL.md": "author and install instructions for the kit (gsdf kit link); " + _PROSE,
    "sdk/docs/guides/getting-started.md": _PROSE,
    "sdk/docs/guides/platforms-and-formats.md": _PROSE,
    "sdk/docs/guides/web-editor.md": _PROSE,
    "sdk/include/sonore/plugin.h": "one comment, \"GSDF already freezes\" reworded; " + _PROSE,
    "sdk/include/sonore/spectrum_feed.h": "one comment about the studio's spectrum.ts reworded; " + _PROSE,
    # vendored code
    "sdk/third_party/minimp3.h": "left unrenamed at 4cc31be (vendored); only the SONORE_CODEC_CPP_LINKAGE macro was renamed, in 2.2.1 (sdk/CHANGELOG.md \"Fixed\" bullet), to agree with audiofile_codecs.h",
    "sdk/third_party/stb_vorbis.c": "left unrenamed at 4cc31be (vendored); only the SONORE_CODEC_CPP_LINKAGE macro was renamed, in 2.2.1 (sdk/CHANGELOG.md \"Fixed\" bullet), to agree with audiofile_codecs.h",
}

# Copied byte for byte: Microsoft's texts (third-party, not ours to rename), and any file with a NUL
# byte (binary). Text fixtures under sdk/tests/data/ (generators, SVGs, ui_folder/index.html) are
# renamed like any text: a renamed fixture changes what a test measures only where it carries a name,
# and the renamed tests now call the family "GSDF Text" (images_test.cpp:699-700, fuzz_images.cpp:295)
# and the page bridge window.gsdf (clap_wrapper.h), so the fixtures must say the same. Fonts are
# regenerated under the new name by `fixtures`, not renamed in place.
DATA_PREFIXES = ("scripts/unicode/ms-use/",)


def rename_text(s):
    for rx, rep in COMPILED:
        s = rx.sub(rep, s)
    return s


def rename_path(p):
    if p in PATH_MAP:
        return PATH_MAP[p]
    return rename_text(p)


def is_data(path, raw):
    return path.startswith(DATA_PREFIXES) or b"\0" in raw


# --- the source checkout -------------------------------------------------------------------------
def origin():
    d = {}
    for line in (FW / "ORIGIN").read_text().splitlines():
        for key in ("upstream", "commit"):
            if line.startswith(key + ":"):
                d[key] = line.split(":", 1)[1].strip()
    return d["upstream"], d["commit"]


def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True).stdout


def checkout():
    url, commit = origin()
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "gsdf"
    d = cache / ("upstream-" + commit[:12])
    d.mkdir(parents=True, exist_ok=True)
    try:
        head = git("rev-parse", "HEAD", cwd=d).decode().strip()
    except subprocess.CalledProcessError:
        head = ""
    if head != commit:
        git("init", "-q", ".", cwd=d)
        git("fetch", "-q", "--depth", "1", url, commit, cwd=d)
        git("checkout", "-q", "FETCH_HEAD", cwd=d)
    return d


def upstream_files(d):
    return [p for p in git("ls-files", "-z", cwd=d).decode().split("\0") if p]


def mode_of(d, p):
    return (d / p).stat().st_mode & 0o777


def gsdf_files():
    return {str(p.relative_to(FW)) for p in FW.rglob("*") if p.is_file()}


# --- fidelity ------------------------------------------------------------------------------------
def cmd_fidelity():
    d = checkout()
    ref = set(git("ls-tree", "-r", "--name-only", REFERENCE, "--", "plugin-kit/framework", cwd=REPO).decode().split("\n"))
    prefix = "plugin-kit/framework/"
    compared = identical = hand = bad = 0
    for p in upstream_files(d):
        mapped = rename_path(p)
        if prefix + mapped not in ref:
            continue
        raw = (d / p).read_bytes()
        want = git("show", "%s:%s%s" % (REFERENCE, prefix, mapped), cwd=REPO)
        compared += 1
        if is_data(p, raw):
            got = raw
        else:
            got = rename_text(raw.decode("utf-8")).encode("utf-8")
        if got == want:
            identical += 1
            if p in HAND_CHANGED:
                print("NOTE  %s is listed hand-changed but is identical" % p)
            continue
        if p in HAND_CHANGED:
            hand += 1
            print("HAND  %s: %s" % (p, HAND_CHANGED[p]))
            continue
        bad += 1
        print("DIFFERS %s" % p)
        a = got.decode("utf-8", "replace").splitlines()
        b = want.decode("utf-8", "replace").splitlines()
        shown = 0
        for line in difflib.unified_diff(a, b, "renamed-sonore", "gsdf-%s" % REFERENCE, lineterm="", n=0):
            if line.startswith(("---", "+++", "@@")):
                continue
            print("    " + line[:200])
            shown += 1
            if shown >= 6:
                break
    print("files compared %d, identical %d, hand-changed %d, differing %d" % (compared, identical, hand, bad))
    return 1 if bad else 0


# --- compare -------------------------------------------------------------------------------------
def cmd_compare():
    d = checkout()
    have = gsdf_files()
    present = removed = 0
    missing = []
    for p in upstream_files(d):
        if p in REMOVED:
            removed += 1
            continue
        if rename_path(p) in have:
            present += 1
        else:
            missing.append(p)
    print("present %d, removed on purpose %d, missing %d" % (present, removed, len(missing)))
    for p in missing:
        print("  missing %s -> %s" % (p, rename_path(p)))
    unnamed = []
    cl = (FW / "sdk" / "CHANGELOG.md").read_text()
    for p in REMOVED:
        print("  removed %s: %s" % (p, REMOVED[p]))
        if Path(p).name not in cl:
            unnamed.append(p)
    for p in unnamed:
        print("  NOT NAMED in sdk/CHANGELOG.md: %s" % p)
    return 1 if (missing or unnamed) else 0


# --- bring ---------------------------------------------------------------------------------------
def to_bring(d):
    have = gsdf_files()
    return [p for p in upstream_files(d) if p not in REMOVED and rename_path(p) not in have]


def cmd_bring():
    d = checkout()
    todo = to_bring(d)
    subs = Counter()
    diff = []
    datasonor = []
    for p in todo:
        raw = (d / p).read_bytes()
        dest = FW / rename_path(p)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if is_data(p, raw):
            dest.write_bytes(raw)
            if re.search(rb"(?i)sonor", raw):
                datasonor.append(p)
        else:
            text = raw.decode("utf-8")
            new = rename_text(text)
            dest.write_bytes(new.encode("utf-8"))
            # count each rule's matches as it applies, on the text the earlier rules left
            cur = text
            for rx, rep in COMPILED:
                for m in rx.finditer(cur):
                    subs[(m.group(0), expand(m, rep))] += 1
                cur = rx.sub(rep, cur)
            diff.extend(difflib.unified_diff(text.splitlines(), new.splitlines(), "sonore/" + p,
                                             "gsdf/" + rename_path(p), lineterm="", n=0))
        os.chmod(dest, mode_of(d, p))
    out = d / "rename.diff"
    out.write_text("\n".join(diff) + "\n")
    print("brought %d files; rename diff: %s (%d lines)" % (len(todo), out, len(diff)))
    print("substitutions (before -> after, count):")
    for (a, b), n in sorted(subs.items(), key=lambda kv: -kv[1]):
        print("  %7d  %s -> %s" % (n, a, b))
    print("data files containing 'sonor' (copied unchanged): %s" % (datasonor or "none"))
    (d / "brought.list").write_text("\n".join(rename_path(p) for p in todo) + "\n")
    print("list of paths brought: %s" % (d / "brought.list"))
    return 0


def cmd_clean():
    d = checkout()
    lst = d / "brought.list"
    for rel in lst.read_text().split():
        f = FW / rel
        if f.is_file():
            f.unlink()
    for rel in sorted({str(Path(r).parent) for r in lst.read_text().split()}, key=len, reverse=True):
        try:
            (FW / rel).rmdir()
        except OSError:
            pass
    print("removed what bring brought")
    return 0


# --- fixtures --prove ----------------------------------------------------------------------------
# Tools the fixture generators run under. Each version is the newest release on PyPI uploaded on or
# before the fork commit's date (git log -1 --format=%cI in the upstream checkout: 2026-10-30), read
# from the upload times at https://pypi.org/pypi/<package>/json on 2026-12-05. resvg-py 0.5.0 is the
# newest by that rule and bundles resvg 0.48.1, the version svgtext/svgtext_expected.txt names.
# import name -> pinned package. Only what a directory's generators import is installed for them:
# fontTools' table compiler (ttLib/tables/otBase.py) packs GPOS/GSUB with uharfbuzz's repacker when
# uharfbuzz is importable, so installing it for the cff generator changes its GPOS bytes (seen: cff's
# three CFF fonts differ at the GPOS table when uharfbuzz is present; they match when it is not).
FIXTURE_TOOLS = {
    "fontTools": "fonttools==4.68.0",
    "uharfbuzz": "uharfbuzz==0.57.0",
    "resvg_py": "resvg-py==0.5.0",
    "PIL": "Pillow==13.0.0",
    "numpy": "numpy==2.5.4",
}
FIXTURE_PYTHON = "3.12"


def _mentions_name(raw):
    # ASCII (text files, name-table Mac records) or UTF-16BE (name-table Windows records)
    low = raw.lower()
    return b"sonor" in low or b"\0s\0o\0n\0o\0r" in low


def fixture_dirs(d):
    """{directory: [generator names]} for each make_*.py directory that holds a file naming Sonore."""
    data = d / "sdk" / "tests" / "data"
    out = {}
    for gen in sorted(data.glob("**/make_*.py")):
        folder = gen.parent
        if any(f.is_file() and _mentions_name(f.read_bytes()) for f in folder.iterdir()):
            out.setdefault(folder, []).append(gen.name)
    return out


def tools_for(folder, gens):
    """The pinned packages the generators import (found in their source, not listed by hand)."""
    names = set()
    for g in gens:
        names |= set(re.findall(r"^\s*(?:from|import)\s+(\w+)", (folder / g).read_text(), re.M))
    return [FIXTURE_TOOLS[n] for n in FIXTURE_TOOLS if n in names]


def uv_run(args, tools, env=None, cwd=None):
    cmd = ["uv", "run", "--quiet", "--python", FIXTURE_PYTHON]
    for t in tools:
        cmd += ["--with", t]
    return subprocess.run(cmd + args, cwd=cwd, env=env, capture_output=True, text=True)


def head_epochs(folder, tools):
    """{font: unix seconds of its head.modified}, read from the shipped fonts.

    fontTools' timestampNow() honours SOURCE_DATE_EPOCH, and stamps head.created and head.modified
    with it; so the value to pin is the one the shipped font carries (epoch_diff is fontTools' own
    offset from the 1904 epoch to the Unix one)."""
    code = ("import sys\n"
            "from fontTools.ttLib import TTFont\n"
            "from fontTools.misc.timeTools import epoch_diff\n"
            "for f in sys.argv[1:]:\n"
            "    h = TTFont(f)['head']\n"
            "    print(f, h.created + epoch_diff, h.modified + epoch_diff)\n")
    fonts = sorted(p.name for p in folder.iterdir() if p.suffix in (".ttf", ".otf"))
    if not fonts:
        return {}
    r = uv_run(["python", "-c", code] + fonts, tools, cwd=folder)
    if r.returncode:
        raise SystemExit("cannot read head tables in %s: %s" % (folder, r.stderr))
    out = {}
    for line in r.stdout.splitlines():
        name, created, modified = line.split()
        out[name] = (int(created), int(modified))
    return out


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


# The one place fixture generators run. fontTools' timestampNow() honours SOURCE_DATE_EPOCH and
# writes it into head.created and head.modified (so checkSumAdjustment too) of every font saved in
# that run. Fonts in one directory, even from one generator, were stamped at different times (15-08
# measured shaping: make_features.py wrote 1791904073, 1791905314, 1791906679; make_indic.py wrote
# 1791901057 and 1791900240), so no single epoch reproduces them. DECISION 2026-12-05: one run per
# distinct shipped head.modified, keeping from each run only the fonts carrying that stamp; no byte is
# patched. stamps is {font name: (created, modified)} from head_epochs.
def run_generators(src, gens, tools, stamps):
    """Run gens in copies of src, one per shipped stamp; return ({name: bytes}, problems)."""
    problems = []
    for name, (created, modified) in sorted(stamps.items()):
        if created != modified:
            problems.append("%s: head.created %d != head.modified %d: one SOURCE_DATE_EPOCH cannot give both"
                            % (name, created, modified))
    epochs = sorted({m for _, m in stamps.values()}) or [None]
    kept, first_run = {}, {}
    for epoch in epochs:
        env = dict(os.environ)
        if epoch is None:
            env.pop("SOURCE_DATE_EPOCH", None)
        else:
            env["SOURCE_DATE_EPOCH"] = str(epoch)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / src.name
            shutil.copytree(src, work)
            for f in work.iterdir():
                os.utime(f, ns=(0, 0))      # anything the generators write gets a newer mtime
            for g in gens:
                r = uv_run(["python", g], tools, env=env, cwd=work)
                if r.returncode:
                    problems.append("%s failed: %s" % (g, r.stderr.strip()[-400:]))
            for f in sorted(work.iterdir()):
                if not f.is_file() or f.stat().st_mtime_ns == 0:
                    continue
                data = f.read_bytes()
                if f.suffix in (".ttf", ".otf"):
                    if f.name not in stamps:
                        if f.name not in first_run:
                            problems.append("%s has no shipped font to take its timestamp from" % f.name)
                            first_run[f.name] = data
                    elif stamps[f.name][1] == epoch:
                        kept[f.name] = data
                elif f.name not in first_run:
                    first_run[f.name] = kept[f.name] = data
                elif first_run[f.name] != data:
                    problems.append("%s differs between runs at offset %d: it depends on the time"
                                    % (f.name, first_diff(first_run[f.name], data)))
    return kept, problems


def prove_dir(folder, gens):
    """Run the generators on a copy of folder; return (reproduced, expected, problems)."""
    written, problems = run_generators(folder, gens, tools_for(folder, gens),
                                       head_epochs(folder, [FIXTURE_TOOLS["fontTools"]]))
    ok = 0
    for name in sorted(written):
        a, b = written[name], (folder / name).read_bytes()
        if a == b:
            ok += 1
        else:
            problems.append("%s differs from Sonore's file at offset %d" % (name, first_diff(a, b)))
    want = [f.name for f in sorted(folder.iterdir())
            if f.is_file() and f.name not in gens and _mentions_name(f.read_bytes())]
    for name in want:
        if name not in written:
            problems.append("%s names Sonore but no generator writes it" % name)
    total = len(set(written) | set(want))
    return ok, total, problems


# --- fixtures (regenerate under the GSDF name) ----------------------------------------------------
def dump_fonts(pairs, tools):
    """ttx-style XML dumps: pairs is [(font path, xml path)]. One uv run for all of them."""
    code = ("import sys\n"
            "from fontTools.ttLib import TTFont\n"
            "a = sys.argv[1:]\n"
            "for i in range(0, len(a), 2):\n"
            "    TTFont(a[i]).saveXML(a[i + 1])\n")
    args = [str(x) for pair in pairs for x in pair]
    r = uv_run(["python", "-c", code] + args, tools)
    if r.returncode:
        raise SystemExit("cannot dump fonts: %s" % r.stderr.strip()[-400:])


def normalise_dump(text):
    """Drop what a rename may legitimately change: the checksum line and the fontTools version."""
    text = re.sub(r"^.*<checkSumAdjustment .*\n", "", text, flags=re.M)
    return re.sub(r' ttLibVersion="[^"]*"', "", text)


def same_name_case(text):
    """Write every spelling of the new name the same way (GSDF, Gsdf, gsdf -> GSDF).

    make_svgtext.py builds each font's PostScript name from its family at run time
    ((family + '-' + style).replace(' ', '')), so the renamed generator writes "GSDFText-Bold" where
    the rename rules turn the identifier "SonoreText-Bold" into "GsdfText-Bold". Both rules are right
    for their own kind of text and no rule can make a generator's computation follow the other, so the
    name-only comparison ignores which case of the new name a record uses; everything else must match."""
    return re.sub(r"(?i)gsdf", "GSDF", text)


def regenerate_dir(old_folder, fw_folder, gens):
    """Run the renamed generators in fw_folder; check against Sonore's originals in old_folder.

    Return (fonts {name: bytes} to copy back, problems)."""
    new_gens = [rename_path(g) for g in gens]
    stamps = {rename_path(n): v for n, v in head_epochs(old_folder, [FIXTURE_TOOLS["fontTools"]]).items()}
    written, problems = run_generators(fw_folder, new_gens, tools_for(fw_folder, new_gens), stamps)
    old_of = {rename_path(f.name): f for f in old_folder.iterdir() if f.is_file()}
    fonts = {}
    for name in sorted(written):
        data, old = written[name], old_of.get(name)
        if old is None:
            problems.append("%s: generator wrote a file Sonore's directory has no counterpart for" % name)
        elif name.endswith((".ttf", ".otf")):
            fonts[name] = data
        elif _mentions_name(old.read_bytes()):
            # SVGs: the generator and the rename rules must agree
            if data != (fw_folder / name).read_bytes():
                problems.append("%s differs from what bring wrote (offset %d)"
                                % (name, first_diff(data, (fw_folder / name).read_bytes())))
        elif data != (fw_folder / name).read_bytes():
            problems.append("%s carries no name but its bytes moved (offset %d)"
                            % (name, first_diff(data, (fw_folder / name).read_bytes())))
    for name, old in sorted(old_of.items()):
        if old.name not in gens and old.is_file() and _mentions_name(old.read_bytes()) \
                and name not in written:
            problems.append("%s names Sonore but no generator writes it" % name)
    if fonts:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pairs_new, pairs_old = [], []
            for name, data in fonts.items():
                if name not in old_of:
                    continue
                (tmp / "new").mkdir(exist_ok=True)
                (tmp / "old").mkdir(exist_ok=True)
                (tmp / "new" / name).write_bytes(data)
                pairs_new.append((tmp / "new" / name, tmp / "new" / (name + ".ttx")))
                pairs_old.append((old_of[name], tmp / "old" / (name + ".ttx")))
            tools = [FIXTURE_TOOLS["fontTools"]]
            dump_fonts(pairs_new + pairs_old, tools)
            for (_, nx), (_, ox) in zip(pairs_new, pairs_old):
                got = same_name_case(normalise_dump(nx.read_text(encoding="utf-8")))
                want = same_name_case(rename_text(normalise_dump(ox.read_text(encoding="utf-8"))))
                if got != want:
                    gl, wl = got.splitlines(), want.splitlines()
                    line = next((i for i, (a, b) in enumerate(zip(gl, wl)) if a != b), min(len(gl), len(wl)))
                    problems.append("%s: more than names changed (dump line %d: %r vs %r)" % (
                        nx.name[:-4], line + 1, gl[line][:100] if line < len(gl) else "",
                        wl[line][:100] if line < len(wl) else ""))
    return fonts, problems


def cmd_fixtures(argv):
    if argv == []:
        return cmd_regenerate()
    if argv != ["--prove"]:
        print(__doc__)
        return 2
    d = checkout()
    bad = 0
    for folder, gens in sorted(fixture_dirs(d).items()):
        ok, total, problems = prove_dir(folder, gens)
        print("%s: reproduced %d of %d (%s; %s)" % (folder.name, ok, total, ", ".join(gens), " ".join(tools_for(folder, gens))))
        for p in problems:
            print("    " + p)
        if problems or ok != total:
            bad += 1
    return 1 if bad else 0


def cmd_regenerate():
    d = checkout()
    bad = 0
    staged = {}
    for old_folder, gens in sorted(fixture_dirs(d).items()):
        rel = old_folder.relative_to(d)
        fw_folder = FW / rename_path(str(rel))
        fonts, problems = regenerate_dir(old_folder, fw_folder, gens)
        for p in problems:
            print("    %s: %s" % (rel.name, p))
        if problems:
            bad += 1
        staged[fw_folder] = fonts
    if bad:
        print("checks failed in %d directories; nothing copied back" % bad)
        return 1
    listed = (d / "brought.list").read_text().split()
    new = []
    for fw_folder, fonts in staged.items():
        for name, data in fonts.items():
            (fw_folder / name).write_bytes(data)
            rel = str((fw_folder / name).relative_to(FW))
            if rel not in listed:
                new.append(rel)
        print("regenerated %d fonts in %s" % (len(fonts), fw_folder.name))
    if new:
        (d / "brought.list").write_text("\n".join(listed + new) + "\n")
    return 0


def workflow_commands(text):
    """The shell text of every `run:` in a GitHub workflow: an inline value, or the indented block after `|`.
    A line-based reader, because the standard library has no YAML parser and a workflow's `run:` is regular."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", lines[i])
        i += 1
        if not m:
            continue
        indent, value = len(m.group(1)), m.group(2).strip()
        if value[:1] in ("|", ">"):
            block = []
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
                block.append(lines[i].strip())
                i += 1
            out.append("\n".join(block))
        else:
            out.append(value)
    return out


def cmd_ci(argv):
    """Fail naming each CI command that does not exist under plugin-kit/framework."""
    import json
    wf = Path(argv[0]) if argv else FW / ".github" / "workflows" / "sdk.yml"
    scripts = json.loads((FW / "package.json").read_text())["scripts"]
    missing, seen = [], 0
    for cmd in workflow_commands(wf.read_text()):
        for line in cmd.splitlines():
            for name in re.findall(r"\bnpm run (?:-s )?([\w:.-]+)", line):
                seen += 1
                if name not in scripts:
                    missing.append("npm run %s: not a script in package.json" % name)
            for path in re.findall(r"\b(?:node|python3?) ([\w./][\w./-]*)", line):
                seen += 1
                if not (FW / path).exists():
                    missing.append("%s: %s does not exist" % (line.strip(), path))
            for path in re.findall(r"\bcmake (?:-G \w+ )?-S ([\w./-]+)", line):
                seen += 1
                if not (FW / path / "CMakeLists.txt").exists():
                    missing.append("%s: %s/CMakeLists.txt does not exist" % (line.strip(), path))
    for m in missing:
        print("  FAIL ci: " + m)
    print("ci: %d command references in %s, %d missing" % (seen, wf.name, len(missing)))
    return 1 if missing or seen == 0 else 0


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "ci":
        return cmd_ci(sys.argv[2:])
    cmds = {"fidelity": cmd_fidelity, "compare": cmd_compare, "bring": cmd_bring, "clean": cmd_clean}
    if len(sys.argv) >= 2 and sys.argv[1] == "fixtures":
        return cmd_fixtures(sys.argv[2:])
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        return 2
    return cmds[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
