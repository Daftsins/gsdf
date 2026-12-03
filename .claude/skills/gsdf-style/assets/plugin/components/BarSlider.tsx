// BarSlider.tsx — GSDF Style Guide by Daftsins.
// THE continuous control (with NumberBox for exact values). One row:
//
//   wobble   [██████████░░░░░░░░░░░░]   52 %
//
//   label   lowercase Mluvka, bone, a fixed column so a stack lines up (--bar-lbl)
//   bar     an outlined 1px bone box, --bar-h tall, solid bone fill from the left —
//           bipolar: from a 1px centre line that pokes 3px out of the box
//   value   Azeret, right-aligned in a fixed column (--bar-val), unit after a space: 52 %, 90 Hz
//   hover   label, box, fill and value turn the product colour — instantly
//   drag    same; the footer hint shows "wobble · 52 %  what it does"
//   hero    the ONE parameter a product is about may rest with a product-colour fill
//
// Press jumps to the pointer; Shift-press drags relatively at x0.1; double-click resets;
// the wheel moves one step per notch (pass `steps` for a stepped parameter).
// Stack bars in a .stack. Set --bar-lbl / --bar-val on the stack to fit the longest
// label and value in that group.
import type { ReactNode } from 'react';
import { useParamDrag } from './useParamDrag';
import type { ParamDragOptions } from './useParamDrag';
import { useHint } from './hint-core';
import './BarSlider.css';

export interface BarSliderProps extends Omit<ParamDragOptions, 'axis' | 'value' | 'jumpToPointer' | 'travel'> {
  value: number;                    // normalised 0..1
  label: string;
  format: (v: number) => string;    // normalised -> display text with unit, e.g. "+3.0 dB"
  bipolar?: boolean;
  hero?: boolean;                   // the product's one main parameter: rests in the product colour
  hint?: string;                    // one plain sentence: what it does to the sound
  icon?: ReactNode;                 // rare: a pixel icon before the label
}

export default function BarSlider({ value, label, format, bipolar, hero, hint, icon, ...drag }: BarSliderProps) {
  const { value: v, dragging, handlers } = useParamDrag({ ...drag, value, axis: 'x', jumpToPointer: true });
  const shown = format(v);
  const hintProps = useHint({ title: label, value: shown, text: hint });
  const z = bipolar ? 0.5 : 0;
  return (
    <div className={`bar-row${hero ? ' is-hero' : ''}${dragging ? ' is-dragging' : ''}${drag.disabled ? ' is-disabled' : ''}`} {...hintProps}>
      <span className="bar-lbl">{icon}{label}</span>
      <div
        className="bar"
        role="slider"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(v * 100)}
        aria-valuetext={shown}
        aria-disabled={drag.disabled || undefined}
        {...handlers}
      >
        <i className="bar-fill" style={{ left: `${Math.min(v, z) * 100}%`, width: `${Math.abs(v - z) * 100}%` }} />
        {bipolar && <i className="bar-zero" style={{ left: `${z * 100}%` }} />}
      </div>
      <span className="bar-val">{shown}</span>
    </div>
  );
}
