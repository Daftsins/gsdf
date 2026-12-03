// Patch.tsx — GSDF Style Guide by Daftsins. The Max-style patch: nodes joined by wires.
// The backbone picture of the whole style: use it to SHOW the signal path (what feeds
// what, how much), and let nodes be clickable to open their settings.
//
//   ┌──────────┐         62%   ┌───────┐
//   │○ input   ├─╮      ╭──────┤○ wet  │
//   └▀─────────┘ ╰──┤● tape├──╮└▀──────┘
//                             ╰──┤○ dry│   38%
//
//   node    a 1px bone box, lowercase word, a 8px circle (outline; filled product colour
//           when `on`), an outlet tab (6x4 bone block) under its bottom-left corner
//   wire    a 1px curve from the right edge of one node to the left edge of the next.
//           Wires are SIGNAL: when `getLevel` is given they brighten from dim to the
//           product colour with the level (the one thing in the frame that moves)
//   label   an optional Azeret percentage riding the wire, dim, on a black chip
//   hover   a node's box, word and circle turn the product colour; its hint shows
//
// Positions are in px inside the patch box (design-size coordinates: the canvas scales).
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useHint } from './hint-core';
import type { Hint } from './hint-core';
import './Patch.css';

export interface PatchNode { id: string; label: string; x: number; y: number; on?: boolean; hint?: Hint; onClick?: () => void }
export interface PatchWire { from: string; to: string; label?: string; gain?: number /* 0..1: how much of the level this wire carries */ }

function Node({ n, setRef }: { n: PatchNode; setRef: (el: HTMLElement | null) => void }) {
  const hintProps = useHint(n.hint);
  const Tag = n.onClick ? 'button' : 'span';
  return (
    <Tag ref={setRef as never} type={n.onClick ? 'button' : undefined} className={`pn${n.on ? ' is-on' : ''}`}
      style={{ left: n.x, top: n.y }} onClick={n.onClick} {...hintProps}>
      <i />{n.label}
    </Tag>
  );
}

export default function Patch({ nodes, wires, height, getLevel }: {
  nodes: PatchNode[];
  wires: PatchWire[];
  height: number;
  getLevel?: () => number;          // 0..1, polled at --meter-hz; omit for still wires
}) {
  const box = useRef<HTMLDivElement>(null);
  const els = useRef(new Map<string, HTMLElement>());
  const paths = useRef<(SVGPathElement | null)[]>([]);
  const [geo, setGeo] = useState<{ d: string; lx: number; ly: number }[]>([]);

  useLayoutEffect(() => {
    const b = box.current;
    if (!b) return;
    const at = (id: string) => {
      const el = els.current.get(id);
      return el ? { x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight } : null;
    };
    setGeo(wires.map((w) => {
      const a = at(w.from), c = at(w.to);
      if (!a || !c) return { d: '', lx: 0, ly: 0 };
      const x0 = a.x + a.w, y0 = a.y + a.h / 2, x1 = c.x, y1 = c.y + c.h / 2, k = Math.max(24, (x1 - x0) * 0.5);
      return { d: `M${x0} ${y0}C${x0 + k} ${y0} ${x1 - k} ${y1} ${x1} ${y1}`, lx: x0 + (x1 - x0) * 0.62, ly: y0 + (y1 - y0) * 0.62 };
    }));
  }, [nodes, wires]);

  // Signal-only motion: wire colour follows the level. No other animation in the frame.
  const level = useRef(getLevel);
  useEffect(() => { level.current = getLevel; });
  useEffect(() => {
    if (!getLevel) return;
    const hz = parseFloat(getComputedStyle(box.current!).getPropertyValue('--meter-hz')) || 30;
    const id = window.setInterval(() => {
      if (document.hidden || !level.current) return;
      const lv = Math.max(0, Math.min(1, level.current()));
      paths.current.forEach((p, i) => {
        if (!p) return;
        const l = lv * (wires[i]?.gain ?? 1);
        p.style.stroke = `color-mix(in srgb, var(--ink-live) ${Math.round(l * 100)}%, var(--ink-dim))`;
        p.style.strokeWidth = String(1 + l * 0.8);
      });
    }, 1000 / hz);
    return () => window.clearInterval(id);
  }, [getLevel, wires]);

  return (
    <div className="patch" ref={box} style={{ height }}>
      <svg aria-hidden="true">
        {geo.map((g, i) => <path key={i} ref={(el) => { paths.current[i] = el; }} className="pw" d={g.d} />)}
      </svg>
      {nodes.map((n) => (
        <Node key={n.id} n={n} setRef={(el) => { if (el) els.current.set(n.id, el); else els.current.delete(n.id); }} />
      ))}
      {wires.map((w, i) => w.label && geo[i]?.d
        ? <span key={i} className="pw-lbl" style={{ left: geo[i].lx, top: geo[i].ly }}>{w.label}</span>
        : null)}
    </div>
  );
}
