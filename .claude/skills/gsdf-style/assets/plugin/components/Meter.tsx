// Meter.tsx — GSDF Style Guide by Daftsins.
//
// Meter: a segmented level meter on a Canvas2D. 3px cells, 1px gaps, 10px thick
// (a bar's height, so a meter and a bar line up in one column).
//   unlit      --ink-line
//   lit        --ink-text; the top 20 % of cells in the product colour (--ink-live)
//   peak hold  one --ink-live cell, holds 1s, then falls
//   over 0 dB  the last cell latches --color-rec until clicked (a reserved colour)
// It polls getLevel() at --meter-hz (30) — never faster — and stops when hidden.
// Canvases carry no text: the dB read-out is an HTML .val beside it.
//
// Readout: LABEL ········ VALUE — the label/value row of a details column.
// BigReadout: one Azeret 300 number per screen (text-xl) in the product colour, dim unit after it.
import { useEffect, useRef, type ReactNode } from 'react';
import './Meter.css';

const dbToNorm = (db: number, floor = -60) => (db <= floor ? 0 : db >= 0 ? 1 : 1 - db / floor);

export function Meter({ getLevel, orientation = 'h', length = 120 }: {
  getLevel: () => number;           // current peak in dBFS
  orientation?: 'h' | 'v';
  length?: number;                  // px along the meter
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const over = useRef(false);
  const level = useRef(getLevel);
  // Keep the ref current after each render (not during it — react-hooks/refs).
  useEffect(() => { level.current = getLevel; });

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const cs = getComputedStyle(c);
    const ink = (n: string) => cs.getPropertyValue(n).trim();
    const hz = parseFloat(cs.getPropertyValue('--meter-hz')) || 30;
    const dpr = Math.max(1, Math.round(window.devicePixelRatio || 1));
    const along = length, across = 10;
    const W = orientation === 'h' ? along : across;
    const H = orientation === 'h' ? across : along;
    c.width = W * dpr; c.height = H * dpr;
    c.style.width = `${W}px`; c.style.height = `${H}px`;
    const ctx = c.getContext('2d')!;
    ctx.scale(dpr, dpr);
    const segs = Math.floor((along + 1) / 4);
    let peak = 0, peakAt = 0;

    const draw = () => {
      if (document.hidden) return;
      const db = level.current();
      const n = dbToNorm(db);
      const lit = Math.round(n * segs);
      const now = performance.now();
      if (lit >= peak || now - peakAt > 1000) { peak = lit; peakAt = now; }
      if (db > 0) over.current = true;
      ctx.clearRect(0, 0, W, H);
      for (let i = 0; i < segs; i++) {
        const hot = i >= Math.floor(segs * 0.8);
        let col = i < lit ? ink(hot ? '--ink-live' : '--ink-text') : ink('--ink-line');
        if (i === peak - 1 && peak > 0) col = ink('--ink-live');
        if (i === segs - 1 && over.current) col = ink('--color-rec');
        ctx.fillStyle = col;
        if (orientation === 'h') ctx.fillRect(i * 4, 0, 3, across);
        else ctx.fillRect(0, along - (i + 1) * 4 + 1, across, 3);
      }
    };
    const id = window.setInterval(draw, 1000 / hz);
    return () => window.clearInterval(id);
  }, [orientation, length]);

  return <canvas ref={ref} className="meter" title="click to clear the over" onClick={() => (over.current = false)} />;
}

export function Readout({ label, value, icon }: { label: string; value: string; icon?: ReactNode }) {
  return (
    <div className="ro">
      <span className="lbl ro-lbl">{icon}{label}</span>
      <span className="val">{value}</span>
    </div>
  );
}

export function BigReadout({ value, unit }: { value: string; unit?: string }) {
  return (
    <div className="ro-big">
      <span className="ro-big-num">{value}</span>
      {unit && <span className="ro-big-unit">{unit}</span>}
    </div>
  );
}
