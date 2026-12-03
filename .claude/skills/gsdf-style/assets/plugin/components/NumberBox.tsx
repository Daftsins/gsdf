// NumberBox.tsx — GSDF Style Guide by Daftsins. The Max number box.
//
//   delay [ 120 ms ]
//
//   label   optional, lowercase Mluvka, bone, to the left
//   box     a 1px bone box, the value in Azeret, right-aligned, unit after a space
//   drag    up/down changes it (Shift = fine); the wheel steps; double-click resets
//   hover / drag   box, value and label turn the product colour — instantly
//
// Use it for exact values that have no natural "amount" to fill: times, counts, ratios,
// coordinates, a BPM. Use a BarSlider for amounts (mix, drive, gain).
// Several boxes can share a row (x / y / z): pass `prefix` to put a dim letter inside.
import { useParamDrag } from './useParamDrag';
import type { ParamDragOptions } from './useParamDrag';
import { useHint } from './hint-core';
import './NumberBox.css';

export interface NumberBoxProps extends Omit<ParamDragOptions, 'axis' | 'value' | 'jumpToPointer'> {
  value: number;                    // normalised 0..1
  format: (v: number) => string;    // normalised -> "120 ms"
  label?: string;
  prefix?: string;                  // a dim letter inside the box: "x", "y", "z"
  width?: number;                   // box width in px (default 64)
  hint?: string;
}

export default function NumberBox({ value, format, label, prefix, width = 64, hint, ...drag }: NumberBoxProps) {
  const { value: v, dragging, handlers } = useParamDrag({ travel: 200, ...drag, value, axis: 'y' });
  const shown = format(v);
  const hintProps = useHint(label || hint ? { title: label ?? prefix ?? '', value: shown, text: hint } : undefined);
  return (
    <span className={`nbx${dragging ? ' is-dragging' : ''}${drag.disabled ? ' is-disabled' : ''}`} {...hintProps}>
      {label && <span className="nbx-lbl">{label}</span>}
      <span
        className="nb"
        style={{ width }}
        role="spinbutton"
        aria-label={label ?? prefix}
        aria-valuetext={shown}
        aria-disabled={drag.disabled || undefined}
        {...handlers}
      >
        {prefix && <span className="nb-pre">{prefix}</span>}
        <span className="nb-val">{shown}</span>
      </span>
    </span>
  );
}
