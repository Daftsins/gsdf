#!/usr/bin/env bash
# tests/test_sdk.sh — fast checks of the SDK's own code (seconds, no plugin build): each
# tests/sdk/*_test.cpp is compiled against plugin-kit/framework/sdk and must exit 0.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; SDK="$ROOT/plugin-kit/framework/sdk"
W="$(mktemp -d "${TMPDIR:-/tmp}/gsdf sdk XXXX")"; trap 'rm -rf "$W"' EXIT
PASS=0; FAIL=0
for t in "$ROOT"/tests/sdk/*_test.cpp; do
  n="$(basename "$t" .cpp)"
  if ! c++ -std=c++17 -O2 -I"$SDK/include" "$t" -o "$W/$n" 2>"$W/$n.log"; then
    FAIL=$((FAIL+1)); echo "  FAIL $n (compile)"; head -20 "$W/$n.log"; continue; fi
  if "$W/$n"; then PASS=$((PASS+1)); echo "  ok   $n"; else FAIL=$((FAIL+1)); echo "  FAIL $n"; fi
done
echo "sdk: $PASS passed, $FAIL failed"; [ "$FAIL" = 0 ] && [ "$PASS" -gt 0 ]
