#!/usr/bin/env bash
# install.sh [target-dir]   — install GSDF into one project
# install.sh --global       — install into ~/.claude so /gsdf:* works in every project
# One command, no clone needed:
#   curl -fsSL https://raw.githubusercontent.com/Daftsins/gsdf/main/install.sh | bash
set -euo pipefail
# Piped (curl | bash) there is no script file, so there is no checkout to install from — even if
# the current folder happens to be one. Only a real file beside bin/ and .claude/ counts.
SELF="${BASH_SOURCE[0]:-}"
if [ -n "$SELF" ] && [ -f "$SELF" ]; then SRC="$(cd "$(dirname "$SELF")" && pwd)"; else SRC=""; fi

# From a download: fetch a checkout into ~/.gsdf and install from it globally. Re-running updates it.
if [ -z "$SRC" ] || [ ! -f "$SRC/bin/gsdf" ] || [ ! -d "$SRC/.claude/commands/gsdf" ]; then
  command -v git >/dev/null || { echo "GSDF needs git (macOS: xcode-select --install)"; exit 1; }
  command -v python3 >/dev/null || { echo "GSDF needs python3 (macOS: xcode-select --install)"; exit 1; }
  HOME_SRC="${GSDF_HOME:-$HOME/.gsdf}"
  if [ -d "$HOME_SRC/.git" ]; then git -C "$HOME_SRC" pull --quiet --ff-only
  else git clone --quiet --depth 1 "${GSDF_REPO:-https://github.com/Daftsins/gsdf.git}" "$HOME_SRC"; fi
  exec bash "$HOME_SRC/install.sh" --global
fi

GLOBAL=0
[ "${1:-}" = "--global" ] && { GLOBAL=1; shift; }
# A project install names its folder. Run bare from inside another project (an agent "refreshing
# the kit" with `bash ../GSDF/install.sh`), it used to install GSDF into that project.
if [ "$GLOBAL" = 0 ] && [ -z "${1:-}" ]; then
  echo "usage: ./install.sh --global          install or refresh GSDF for every project (the kit too)"
  echo "       ./install.sh <project folder>  install GSDF into that one project"
  echo "Already installed? 'gsdf update' refreshes it. Nothing was changed."
  exit 2
fi
TARGET="$(cd "${1:-.}" && pwd)"
if [ "$GLOBAL" = 1 ]; then DEST="$HOME/.claude"; else DEST="$TARGET/.claude"; fi

# A user-level command shadows a project-level one of the same name, so a stale global
# install would silently win over this one.
if [ "$GLOBAL" = 0 ] && [ -d "$HOME/.claude/commands/gsdf" ]; then
  echo "WARNING: GSDF is already installed globally in ~/.claude/."
  echo "         User-level commands shadow project-level ones, so /gsdf:* will run the"
  echo "         GLOBAL copy, not this one. Re-run './install.sh --global' to update that"
  echo "         instead, or remove ~/.claude/commands/gsdf to use per-project installs."
  echo "         Those commands call 'gsdf' on PATH, so the global CLI is what actually runs."
  echo
fi

# Refresh a project-local CLI so it can never be older than the global one.
if [ "$GLOBAL" = 1 ] && [ -x "$TARGET/.claude/bin/gsdf" ] \
   && ! cmp -s "$SRC/bin/gsdf" "$TARGET/.claude/bin/gsdf"; then
  cp "$SRC/bin/gsdf" "$TARGET/.claude/bin/gsdf"; chmod +x "$TARGET/.claude/bin/gsdf"
  echo "  refreshed a stale project-local CLI at $TARGET/.claude/bin/gsdf"
fi

echo "Installing GSDF → $DEST"
mkdir -p "$DEST/commands/gsdf" "$DEST/agents" "$DEST/skills" "$DEST/bin"
# Replace what GSDF owns, so a file GSDF stopped shipping never lingers after an update.
rm -f "$DEST"/commands/gsdf/*.md "$DEST"/agents/gsdf-*.md
cp "$SRC"/.claude/commands/gsdf/*.md "$DEST/commands/gsdf/"
cp "$SRC"/.claude/agents/gsdf-*.md   "$DEST/agents/"
for sk in gsdf-templates gsdf-style; do  # templates carry RULES.md and presets/
  rm -rf "$DEST/skills/$sk"
  cp -R "$SRC/.claude/skills/$sk" "$DEST/skills/"
done
cp "$SRC/bin/gsdf" "$DEST/bin/gsdf"
chmod +x "$DEST/bin/gsdf"

# --- the GSDF SDK: its own repo (gsdf-sdk) since GSDF 3.0, cloned at the version this GSDF pins (SDK_REF).
# Dormant until `gsdf kit link` in a plugin project. GSDF_SDK_REPO points at another clone source (a local
# checkout while developing). The validators it downloads live in its tools/ folder and survive an update.
SDK_REF="$(tr -d ' \n' < "$SRC/SDK_REF")"
SDK_REPO="${GSDF_SDK_REPO:-https://github.com/Daftsins/gsdf-sdk.git}"
SDK="$DEST/gsdf/sdk"
mkdir -p "$DEST/gsdf"
if [ -d "$SDK/.git" ]; then
  git -C "$SDK" fetch --quiet --tags --force "$SDK_REPO" "refs/tags/$SDK_REF:refs/tags/$SDK_REF" 2>/dev/null || git -C "$SDK" fetch --quiet --tags "$SDK_REPO"
  git -C "$SDK" -c advice.detachedHead=false checkout --quiet --force "$SDK_REF"
else
  rm -rf "$SDK"
  git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$SDK_REF" "$SDK_REPO" "$SDK"
fi
OLD_KIT="$DEST/gsdf/plugin-kit"                 # a 2.x install's copy: keep its downloaded validators, drop the rest
if [ -d "$OLD_KIT" ]; then
  [ -d "$OLD_KIT/tools" ] && [ ! -d "$SDK/tools" ] && mv "$OLD_KIT/tools" "$SDK/tools"
  rm -rf "$OLD_KIT"
fi
# Plugin projects linked under 2.x point at plugin-kit/framework/… (.mcp.json, the gsdf-sdk skill link).
# The SDK checkout has the same layout, so a link keeps every one of them working with nothing to re-run.
[ -e "$OLD_KIT" ] || ln -s sdk "$OLD_KIT"
echo "  GSDF SDK $(sed -n 's/^#define GSDF_SDK_VERSION_STRING "\(.*\)"/\1/p' "$SDK/framework/sdk/include/gsdf/version.h") from $SDK_REPO ($SDK_REF)"
if [ "${GSDF_SKIP_TOOLS:-0}" != 1 ]; then
  "$DEST/bin/gsdf" kit tools >/dev/null 2>&1 && echo "  plugin validators: pluginval, clap-validator" \
    || echo "  plugin validators: download failed — run 'gsdf kit tools' later"
fi

# Receipt: which commit this install came from, so `gsdf update` can tell "same version,
# main has moved" from "genuinely up to date". A repo that ships from main without tagging
# moves far more often than it bumps VERSION, and the version string alone would miss it.
SHA="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
VER="$(sed -n 's/^VERSION *= *"\(.*\)"/\1/p' "$SRC/bin/gsdf" | head -1)"
printf '{\n  "version": "%s",\n  "commit": "%s",\n  "source": "%s",\n  "installed": "%s"\n}\n' \
  "$VER" "$SHA" "$SRC" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$DEST/bin/gsdf-install.json"

# A global install has no project-relative .claude/bin/gsdf, so rewrite the CLI path in the
# installed copies rather than relying on every agent noticing a fallback sentence.
if [ "$GLOBAL" = 1 ]; then
  for f in "$DEST/commands/gsdf"/*.md "$DEST/agents"/gsdf-*.md; do
    perl -pi -e 's{`\.claude/bin/gsdf` \(or `gsdf` on PATH if that file is absent\)}{`gsdf` (on PATH)}g;
                 s{`\.claude/bin/gsdf` \(or `gsdf` on PATH\)}{`gsdf` (on PATH)}g;
                 s{\.claude/bin/gsdf}{gsdf}g' "$f"
  done
  echo "  commands rewritten to call gsdf on PATH"
fi

# --- CLI on PATH (global install only) ---
ONPATH=""
if [ "$GLOBAL" = 1 ]; then
  for d in "$HOME/.local/bin" /usr/local/bin "$HOME/bin"; do
    case ":$PATH:" in *":$d:"*)
      mkdir -p "$d" 2>/dev/null || continue
      ln -sf "$DEST/bin/gsdf" "$d/gsdf" 2>/dev/null && { ONPATH="$d/gsdf"; break; } ;;
    esac
  done
fi

# --- CLAUDE.md block, between markers, replaced if already present ---
CM="$([ "$GLOBAL" = 1 ] && echo "$HOME/CLAUDE.md.unused" || echo "$TARGET/CLAUDE.md")"
[ "$GLOBAL" = 1 ] && CM="$HOME/.claude/CLAUDE.md"
BLOCK="$SRC/.claude/CLAUDE.gsdf.md"
python3 - "$CM" "$BLOCK" "$GLOBAL" <<'PY'
import sys, pathlib
cm, block, glob = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).read_text(), sys.argv[3] == "1"
if glob:
    block = block.replace("`.claude/bin/gsdf` (or `gsdf` on PATH)", "`gsdf` on PATH (or `.claude/bin/gsdf` in a project that has one)")
new = "<!-- gsdf:start -->\n" + block.strip() + "\n<!-- gsdf:end -->\n"
t = cm.read_text() if cm.exists() else ""
if "<!-- gsdf:start -->" in t and "<!-- gsdf:end -->" in t:
    a, b = t.index("<!-- gsdf:start -->"), t.index("<!-- gsdf:end -->") + len("<!-- gsdf:end -->\n")
    t = t[:a] + new + t[b:]
else:
    t = (t.rstrip("\n") + "\n\n" if t.strip() else "") + new
cm.parent.mkdir(parents=True, exist_ok=True)
cm.write_text(t)
print("  CLAUDE.md block written to " + str(cm))
PY

# --- merge the permissions allow-list, never clobbering existing entries ---
python3 - "$DEST/settings.json" "$SRC/.claude/settings.json" <<'PY'
import sys, json, pathlib
dst, src = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
try: cur = json.loads(dst.read_text())
except Exception: cur = {}
add = json.loads(src.read_text())["permissions"]["allow"]
allow = cur.setdefault("permissions", {}).setdefault("allow", [])
new = [a for a in add if a not in allow]
allow.extend(new)
dst.write_text(json.dumps(cur, indent=2) + "\n")
print("  settings.json: %d permission(s) added, %d already present" % (len(new), len(add) - len(new)))
PY

# --- status line + update check (global install only) ---
# The status line is one setting shared by every tool, so it is only taken over when it is
# unset, already GSDF's, or GSD's (which GSDF replaces); anything else is left alone and the
# one-line way to switch is printed. The previous value is kept so it can be put back.
if [ "$GLOBAL" = 1 ]; then
python3 - "$DEST/settings.json" "$DEST/bin/gsdf" <<'PY'
import sys, json, pathlib
dst, cli = pathlib.Path(sys.argv[1]), sys.argv[2]
try: cur = json.loads(dst.read_text())
except Exception: cur = {}
sl = {"type": "command", "command": '"%s" statusline' % cli}
old = cur.get("statusLine") or {}
oc = old.get("command", "") if isinstance(old, dict) else ""
if not oc or "gsd-statusline" in oc or "gsdf" in oc:
    if oc and "gsdf" not in oc:
        (dst.parent / "gsdf-statusline.previous.json").write_text(json.dumps(old, indent=2) + "\n")
    cur["statusLine"] = sl
    print("  status line: GSDF's" + (" (replaced GSD's; previous kept in gsdf-statusline.previous.json)" if oc and "gsdf" not in oc else ""))
else:
    print("  status line: left as is (yours). To use GSDF's, set statusLine.command to:\n      %s" % sl["command"])
# GSDF's hooks: secret guard on file reads and writes, commit rules, the lines a person tuned (`gsdf cfg tune`),
# session start + update check.
# 2.x also had a context warning after every tool call; it is removed here like any other GSDF hook.
# Re-installing replaces GSDF's own entries and never touches anyone else's.
H = cur.setdefault("hooks", {})
def mine(h): return isinstance(h, dict) and "gsdf" in h.get("command", "") and (" hook " in h.get("command", "") or "update --bg" in h.get("command", ""))
for ev in list(H):
    groups = []
    for g in H[ev]:
        if not isinstance(g, dict): groups.append(g); continue
        hs = [h for h in g.get("hooks", []) if not mine(h)]
        if hs: groups.append({**g, "hooks": hs})
    H[ev] = groups
    if not H[ev]: H.pop(ev)
want = [("SessionStart", None, "session"), ("PreToolUse", "Read|Grep|Edit|Write|Bash", "secret"),
        ("PreToolUse", "Bash", "commit"),
        ("PreToolUse", "Edit|Write|Bash", "tune"), ("PostToolUse", "Edit|Write|Bash", "tuned"),
        ("PostToolUseFailure", "Bash", "tuned")]          # a command that ends with an error may have changed the file too
for ev, matcher, name in want:
    g = {"hooks": [{"type": "command", "command": '"%s" hook %s' % (cli, name), "timeout": 10}]}
    if matcher: g["matcher"] = matcher
    H.setdefault(ev, []).append(g)
print("  hooks: secret guard, commit rules, the lines a person tuned, session start")
dst.write_text(json.dumps(cur, indent=2) + "\n")
PY
fi

# --- an existing .planning/ from GSDF 1.x or GSD ---
if [ "$GLOBAL" = 0 ] && [ -d "$TARGET/.planning" ]; then
  echo; echo "Existing .planning/ found. Dry run of the migration (nothing is changed):"
  (cd "$TARGET" && "$DEST/bin/gsdf" migrate) || true
  echo "Apply it with: gsdf migrate --apply"
fi

echo
if [ "$GLOBAL" = 1 ]; then
  if [ -n "$ONPATH" ]; then echo "CLI on PATH: $ONPATH"
  else echo "NOTE: could not put gsdf on your PATH. Add this to your shell profile:"
       echo "      export PATH=\"\$HOME/.claude/bin:\$PATH\""; fi
  echo "Installed globally — /gsdf:* is available in every project."
else
  echo "Installed into $TARGET."
fi
echo "Restart Claude Code, then run /gsdf:help."
echo
echo "NOTE: Claude Code ignores permissions.allow in an untrusted workspace. The first time"
echo "      you open this project interactively, accept the trust dialog — otherwise every"
echo "      gsdf call prompts. Or run: claude --dangerously-skip-permissions"
