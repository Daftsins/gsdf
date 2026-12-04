#!/usr/bin/env bash
# tests/test_kit.sh — the plugin kit builds a real plugin on this machine: every format, the
# self-checks, an offline render, and the licensing guard. Slow (a full C++ build); run after
# every sync-sonore.sh and before a release. Validators run when they are installed.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; SDK="$ROOT/plugin-kit/framework/sdk"
W="$(mktemp -d "${TMPDIR:-/tmp}/gsdf kit XXXX")"; trap 'rm -rf "$W"' EXIT     # a space in the path, on purpose
PASS=0; FAIL=0; ok(){ PASS=$((PASS+1)); echo "  ok   $1"; }; bad(){ FAIL=$((FAIL+1)); echo "  FAIL $1"; }
cmake -DNAME="Kit Check" -DVENDOR="GSDF" -DID=dev.gsdf.kitcheck -DAU_SUBTYPE=Kchk -DAU_MANUFACTURER=Gsdf \
      -DDIR="$W/KitCheck" -DSDK="$SDK" -P "$SDK/cmake/sonore_new_plugin.cmake" >"$W/gen.log" 2>&1 && ok "generate a project" || { bad "generate"; tail -20 "$W/gen.log"; exit 1; }
cd "$W/KitCheck"
cmake -B build -DCMAKE_BUILD_TYPE=Release >"$W/cfg.log" 2>&1 && ok "configure" || { bad "configure"; tail -30 "$W/cfg.log"; exit 1; }
cmake --build build --config Release -j 8 >"$W/build.log" 2>&1 && ok "build every format" || { bad "build"; grep -m 20 -i "error" "$W/build.log"; exit 1; }
for ext in clap vst3 component; do
  [ -n "$(find build -maxdepth 3 -name "*.$ext" -print -quit)" ] && ok "bundle .$ext" || { [ "$ext" = component ] && [ "$(uname)" != Darwin ] || bad "bundle .$ext"; }
done
ctest --test-dir build -C Release --output-on-failure >"$W/ctest.log" 2>&1 && ok "ctest (verify + realtime allocation audit)" || { bad "ctest"; tail -30 "$W/ctest.log"; }
APP="$(find build -maxdepth 4 -type f -perm -u+x -name 'KitCheckApp*' | head -1)"; [ -z "$APP" ] && APP="$(find build -path '*KitCheckApp.app/Contents/MacOS/*' -type f | head -1)"
if [ -n "$APP" ]; then "$APP" --render "$W/out.wav" 2 >/dev/null 2>&1 && [ -s "$W/out.wav" ] && ok "offline render" || bad "offline render"; else bad "standalone app not found"; fi
command -v clap-validator >/dev/null && { clap-validator validate "$(find build -name '*.clap' | head -1)" >"$W/cv.log" 2>&1 && ok "clap-validator" || bad "clap-validator"; }
command -v pluginval >/dev/null && { pluginval --strictness-level 10 --validate "$(find build -name '*.vst3' | head -1)" >"$W/pv.log" 2>&1 && ok "pluginval 10" || bad "pluginval"; }
if [ "$(uname)" = Darwin ]; then
  C="$(find build -name '*.component' | head -1)"; mkdir -p ~/Library/Audio/Plug-Ins/Components; cp -R "$C" ~/Library/Audio/Plug-Ins/Components/
  killall -9 AudioComponentRegistrar >/dev/null 2>&1; auval -v aufx Kchk Gsdf >"$W/auval.log" 2>&1 && ok "auval" || { bad "auval"; tail -15 "$W/auval.log"; }
  rm -rf ~/Library/Audio/Plug-Ins/Components/"$(basename "$C")"
fi
printf '#include <sonore/clap_wrapper.h>\n' > "$W/lic.cpp"
LIC="$(c++ -std=c++17 -fsyntax-only -DSONORE_LICENSE_PRODUCT=x -I"$SDK/include" -I"$SDK/third_party/clap/include" "$W/lic.cpp" 2>&1 || true)"
case "$LIC" in *"marketplace licensing is disabled"*) ok "Sonorie licensing cannot be switched on";; *) bad "licensing guard";; esac
echo "kit: $PASS passed, $FAIL failed"; [ "$FAIL" = 0 ]
