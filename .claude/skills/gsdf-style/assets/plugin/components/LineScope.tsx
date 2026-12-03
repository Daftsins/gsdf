// LineScope.tsx — GSDF Style Guide by Daftsins. FLEX: line visualizer.
// A scope, spectrum or any curve, drawn ONLY in hairlines, like a vector monitor:
//   grid    --ink-line: a centre line and quarter divisions
//   line    the product colour, 1.2px, no fill, no glow, no gradient
// Put it inside a Window (the window strip names it and carries a live number).
// Polls `getPoints` at --meter-hz, stops when the editor is hidden.
//
//   mode 'wave'      points are samples -1..1, drawn left to right
//   mode 'spectrum'  points are magnitudes 0..1, drawn bottom-up, log-spaced if you pass them so
//
// Forward a ref to reach the canvas (e.g. as the GlassLens source).
import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react';

const LineScope = forwardRef<HTMLCanvasElement | null, {
  getPoints: () => ArrayLike<number>;
  mode?: 'wave' | 'spectrum';
  grid?: number;                    // vertical divisions (default 4)
}>(function LineScope({ getPoints, mode = 'wave', grid = 4 }, ref) {
  const c = useRef<HTMLCanvasElement>(null);
  useImperativeHandle(ref, () => c.current as HTMLCanvasElement);
  const pts = useRef(getPoints);
  useEffect(() => { pts.current = getPoints; });

  useEffect(() => {
    const cv = c.current!, host = cv.parentElement!;
    const cs = getComputedStyle(cv);
    const ink = (n: string) => cs.getPropertyValue(n).trim();
    const dpr = Math.max(1, Math.round(window.devicePixelRatio || 1));
    const ctx = cv.getContext('2d', { willReadFrequently: true })!;
    const hz = parseFloat(cs.getPropertyValue('--meter-hz')) || 30;

    const draw = () => {
      if (document.hidden) return;
      const W = host.clientWidth, H = host.clientHeight;
      if (cv.width !== W * dpr || cv.height !== H * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      ctx.strokeStyle = ink('--ink-line'); ctx.lineWidth = 1; ctx.beginPath();
      for (let i = 1; i < grid; i++) { const x = Math.round((W * i) / grid) + 0.5; ctx.moveTo(x, 0); ctx.lineTo(x, H); }
      const mid = mode === 'wave' ? Math.round(H / 2) + 0.5 : H - 0.5;
      ctx.moveTo(0, mid); ctx.lineTo(W, mid); ctx.stroke();

      const p = pts.current(), n = p.length;
      if (n < 2) return;
      ctx.strokeStyle = ink('--ink-live'); ctx.lineWidth = 1.2; ctx.lineJoin = 'round'; ctx.beginPath();
      for (let i = 0; i < n; i++) {
        const x = (i / (n - 1)) * W;
        const y = mode === 'wave' ? H / 2 - p[i] * (H / 2 - 2) : H - 1 - p[i] * (H - 2);
        if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y);
      }
      ctx.stroke();
    };
    draw();
    const id = window.setInterval(draw, 1000 / hz);
    return () => window.clearInterval(id);
  }, [mode, grid]);

  return <canvas ref={c} aria-hidden="true" />;
});

export default LineScope;
