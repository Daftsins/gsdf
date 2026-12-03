// Knob.tsx — GSDF Style Guide by Daftsins.
// ── OPT-IN ONLY. Not part of the default vocabulary. ──
// The default continuous control is BarSlider (or NumberBox). Use this
// knob ONLY when the user asks for knobs by name, or a project's own style guide names
// one. Never because a control "feels like a knob", never to fill space, never for a
// stepped parameter (that is Pips or a Segment). checklist-plugin.md fails a panel
// with knobs nobody asked for.
//
// The hairline dial: a 1px --ink-line circle, a 1px bone arc over the value range and a
// tick from the centre to the value. No fill, no 3D, no pointer cap. The value sits
// UNDER the dial in Azeret, the label under that.
//
//   hover / dragging   arc, tick, value and label turn the product colour
//   bipolar            the arc grows from the top centre outwards
//
// Sizes: 26 (dense rows), 34 (default), 44 (the one hero knob). Nothing else.
import { useMemo, type ReactNode } from 'react';
import { useParamDrag, type ParamDragOptions } from './useParamDrag';
import './Knob.css';

export interface KnobProps extends Omit<ParamDragOptions, 'axis' | 'value'> {
  value: number;                    // normalised 0..1
  label: string;
  format: (v: number) => string;    // normalised -> display text, e.g. v => `${Math.round(v*100)}`
  size?: 26 | 34 | 44;
  bipolar?: boolean;
  icon?: ReactNode;                 // optional pixel icon before the label
}

const START = 135;   // degrees, screen space (0 = right, y down): bottom-left
const SWEEP = 270;

export default function Knob({ value, label, format, size = 34, bipolar, icon, ...drag }: KnobProps) {
  const { value: v, dragging, handlers } = useParamDrag({ ...drag, value, axis: 'y', travel: 160 });

  const geo = useMemo(() => {
    const c = size / 2, r = size / 2 - 1.5;
    const pt = (t: number) => {
      const a = ((START + t * SWEEP) * Math.PI) / 180;
      return [c + r * Math.cos(a), c + r * Math.sin(a)] as const;
    };
    const arc = (t0: number, t1: number) => {
      if (t1 - t0 < 0.002) return '';
      const [x0, y0] = pt(t0), [x1, y1] = pt(t1);
      const large = (t1 - t0) * SWEEP > 180 ? 1 : 0;
      return `M${x0} ${y0}A${r} ${r} 0 ${large} 1 ${x1} ${y1}`;
    };
    return { c, r, pt, arc };
  }, [size]);

  const lo = bipolar ? Math.min(v, 0.5) : 0;
  const hi = bipolar ? Math.max(v, 0.5) : v;
  const [tx, ty] = geo.pt(v);

  return (
    <div className={`knob knob--${size}${dragging ? ' is-dragging' : ''}`}>
      <div className="knob-dial" style={{ width: size, height: size }} {...handlers}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
          <path className="ring" d={geo.arc(0, 1)} />
          <path className="arc" d={geo.arc(lo, hi)} />
          <line className="tick" x1={geo.c} y1={geo.c} x2={tx} y2={ty} />
        </svg>
      </div>
      <span className="knob-val">{format(v)}</span>
      <span className="knob-lbl">{icon}{label}</span>
    </div>
  );
}
