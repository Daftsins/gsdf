#!/usr/bin/env node
// check-colour.mjs — GSDF Style Guide by Daftsins. Is this hex a good PRODUCT COLOUR?
//
//   node check-colour.mjs '#E8892B' ['#another' …]
//
// A product colour is free to choose, but it must sit on pure black like the others:
//   FAIL  contrast on black below 4.5:1 (black text on it must read too — same number)
//   FAIL  a grey (too little colour) — it would read as a dimmed bone, not as "live"
//   FAIL  too close to bone (#E8E4DA) — hover and selection would not show
//   WARN  close to a reserved signal colour (record #FF453A, sync #5BD68C): fine for a
//         brand mark, but a UI that shows record / clip / sync needs another colour
// Exit code 1 when any colour FAILS.

const BONE = '#E8E4DA', RESERVED = { record: '#FF453A', sync: '#5BD68C' };

const rgb = (h) => { const m = /^#?([0-9a-f]{6})$/i.exec(h.trim()); if (!m) throw new Error(`not a #rrggbb hex: ${h}`); const n = parseInt(m[1], 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => v / 255); };
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const lum = (h) => { const [r, g, b] = rgb(h).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const oklab = (h) => {
  const [r, g, b] = rgb(h).map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
};
const dist = (a, b) => { const p = oklab(a), q = oklab(b); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };

let failed = false;
const args = process.argv.slice(2);
if (!args.length) { console.log("usage: node check-colour.mjs '#E8892B' ['#another' …]"); process.exit(2); }
for (const hex of args) {
  const out = [];
  const contrast = (lum(hex) + 0.05) / 0.05;
  const [, a, b] = oklab(hex), chroma = Math.hypot(a, b);
  if (contrast < 4.5) out.push(`FAIL contrast on black ${contrast.toFixed(1)}:1 (needs 4.5)`);
  if (chroma < 0.06) out.push(`FAIL too grey (chroma ${chroma.toFixed(3)}, needs 0.06)`);
  if (dist(hex, BONE) < 0.12) out.push(`FAIL too close to bone (${dist(hex, BONE).toFixed(3)}, needs 0.12)`);
  for (const [name, r] of Object.entries(RESERVED)) {
    const d = dist(hex, r);
    if (d < 0.1) out.push(`WARN close to the reserved ${name} colour ${r} (${d.toFixed(3)}): pick another if the UI shows ${name}`);
  }
  const bad = out.some((l) => l.startsWith('FAIL'));
  failed ||= bad;
  console.log(`${hex}  ${bad ? 'FAIL' : 'ok'}  contrast ${contrast.toFixed(1)}:1  chroma ${chroma.toFixed(3)}`);
  for (const l of out) console.log(`  ${l}`);
}
process.exit(failed ? 1 : 0);
