// GlassLens.tsx — GSDF Style Guide by Daftsins. FLEX: liquid glass.
// A draggable capsule lens over a picture inside a Window (a scope, a photo, a 3D view).
// The optics are in glass-core.ts. One flex per product; this is the only glossy,
// rounded thing allowed anywhere.
//
//   <Window title="scope" height={90}>
//     <LineScope … ref={scope} />
//     <GlassLens source={() => scope.current} />
//   </Window>
//
// `source` returns what is under the lens: a <canvas> (drawn at device pixels, same size
// as the window body) or an <img> (drawn object-fit: cover). The lens redraws at
// --meter-hz while the source moves, and on drag. It stops when the editor is hidden.
// Drag it anywhere inside the window; `onMove` reports the centre (0..1) if the product
// wants the lens to MEAN something (a band to solo, a time to zoom).
import { useEffect, useRef } from 'react';
import { renderGlass } from './glass-core';
import type { GlassOptions } from './glass-core';
import './GlassLens.css';

export default function GlassLens({ source, width = 132, height = 54, x = 0.5, y = 0.5, optics, onMove, live = true }: {
  source: () => HTMLCanvasElement | HTMLImageElement | null;
  width?: number;                   // CSS px; the capsule's radius is height / 2
  height?: number;
  x?: number;                       // initial centre, 0..1 of the window body
  y?: number;
  optics?: GlassOptions;
  onMove?: (cx: number, cy: number) => void;
  live?: boolean;                   // redraw continuously (moving source); false = only on drag
}) {
  const lens = useRef<HTMLCanvasElement>(null);
  const pos = useRef({ x, y });
  const work = useRef<HTMLCanvasElement | null>(null);
  const src = useRef(source);
  useEffect(() => { src.current = source; });

  useEffect(() => {
    const c = lens.current!, host = c.parentElement!;
    const dpr = Math.max(1, Math.round(window.devicePixelRatio || 1));
    const ctx = c.getContext('2d')!;
    work.current ??= document.createElement('canvas');
    const wctx = work.current.getContext('2d', { willReadFrequently: true })!;

    const draw = () => {
      if (document.hidden) return;
      const s = src.current();
      if (!s) return;
      // The source may not have drawn its first frame yet (size 0): skip, never throw —
      // an exception here would take the whole panel down.
      if (s instanceof HTMLCanvasElement && (!s.width || !s.height)) return;
      const HW = host.clientWidth, HH = host.clientHeight;
      const W = Math.round(HW * dpr), H = Math.round(HH * dpr);
      if (!W || !H) return;
      if (work.current!.width !== W || work.current!.height !== H) { work.current!.width = W; work.current!.height = H; }
      wctx.clearRect(0, 0, W, H);
      if (s instanceof HTMLImageElement) {
        if (!s.complete || !s.naturalWidth) return;
        const k = Math.max(W / s.naturalWidth, H / s.naturalHeight);   // object-fit: cover
        const dw = s.naturalWidth * k, dh = s.naturalHeight * k;
        wctx.drawImage(s, (W - dw) / 2, (H - dh) / 2, dw, dh);
      } else {
        wctx.drawImage(s, 0, 0, W, H);
      }
      const lw = Math.round(width * dpr), lh = Math.round(height * dpr);
      const lx = Math.round(pos.current.x * HW - width / 2), ly = Math.round(pos.current.y * HH - height / 2);
      c.style.left = `${lx}px`; c.style.top = `${ly}px`;
      if (c.width !== lw || c.height !== lh) { c.width = lw; c.height = lh; c.style.width = `${width}px`; c.style.height = `${height}px`; }
      const out = ctx.createImageData(lw, lh);
      renderGlass(wctx.getImageData(0, 0, W, H), out, lx * dpr, ly * dpr, dpr, optics);
      ctx.putImageData(out, 0, 0);
    };

    const hz = parseFloat(getComputedStyle(c).getPropertyValue('--meter-hz')) || 30;
    draw();
    const id = live ? window.setInterval(draw, 1000 / hz) : 0;

    let drag: { px: number; py: number; x: number; y: number } | null = null;
    const down = (e: PointerEvent) => { c.setPointerCapture(e.pointerId); drag = { px: e.clientX, py: e.clientY, x: pos.current.x, y: pos.current.y }; };
    const move = (e: PointerEvent) => {
      if (!drag) return;
      const r = host.getBoundingClientRect();   // includes the canvas scale
      const nx = Math.min(1, Math.max(0, drag.x + (e.clientX - drag.px) / r.width));
      const ny = Math.min(1, Math.max(0, drag.y + (e.clientY - drag.py) / r.height));
      pos.current = { x: nx, y: ny };
      onMove?.(nx, ny);
      if (!live) draw();
    };
    const up = () => { drag = null; };
    c.addEventListener('pointerdown', down); c.addEventListener('pointermove', move);
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
    return () => {
      window.clearInterval(id);
      c.removeEventListener('pointerdown', down); c.removeEventListener('pointermove', move);
      c.removeEventListener('pointerup', up); c.removeEventListener('pointercancel', up);
    };
  }, [width, height, optics, onMove, live]);

  return <canvas ref={lens} className="glass" aria-hidden="true" />;
}
