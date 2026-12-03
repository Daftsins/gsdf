// Hint.tsx — GSDF Style Guide by Daftsins.
// HintProvider holds the one current hint; HintSlot draws it as ONE line in the footer
// (Footer.tsx). See hint-core.ts for the rule and the useHint() hook every control uses.
//
//   wobble · 52 %   how much the pitch drifts
//   └ bone 500 ┘└ Azeret ┘ └ dim sentence ┘
//
// Nothing hovered → `idle` (dim) or an empty line. The hint never covers the panel.
import { useMemo, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { HintApiContext, HintValueContext, useCurrentHint } from './hint-core';
import type { Hint, HintApi } from './hint-core';
import './Hint.css';

export function HintProvider({ children }: { children: ReactNode }) {
  const [hint, setHint] = useState<Hint | null>(null);
  const owner = useRef<object | null>(null);
  const api = useMemo<HintApi>(() => ({
    show: (h, o) => { owner.current = o; setHint(h); },
    clear: (o) => { if (owner.current === o) { owner.current = null; setHint(null); } },
    owns: (o) => owner.current === o,
  }), []);
  return (
    <HintApiContext.Provider value={api}>
      <HintValueContext.Provider value={hint}>{children}</HintValueContext.Provider>
    </HintApiContext.Provider>
  );
}

export function HintSlot({ idle }: { idle?: ReactNode }) {
  const h = useCurrentHint();
  if (!h) return <span className="hint-line hint-line--idle">{idle}</span>;
  return (
    <span className="hint-line" aria-live="polite">
      <span className="hint-title">{h.title}</span>
      {h.value && <span className="hint-value num"> · {h.value}</span>}
      {h.text && <span className="hint-text"> {h.text}</span>}
    </span>
  );
}
