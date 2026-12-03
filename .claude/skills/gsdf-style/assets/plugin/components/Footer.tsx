// Footer.tsx — GSDF Style Guide by Daftsins. The QUIET frame's bottom row (22px):
// the hint line. Every product has it, always at the bottom, always this:
//
//   wobble  how much the pitch drifts                              [optional right]
//
// The hovered control's name in bone 500, then one plain sentence in dim about what it
// does to the sound. Nothing hovered → the `idle` line (dim) or nothing.
// `right` is for the rare global readout (an output meter, CPU); keep it empty when you can.
import type { ReactNode } from 'react';
import { HintSlot } from './Hint';
import './Footer.css';

export default function Footer({ idle, right }: { idle?: ReactNode; right?: ReactNode }) {
  return (
    <footer className="ft">
      <HintSlot idle={idle} />
      {right && <span className="ft-right">{right}</span>}
    </footer>
  );
}
