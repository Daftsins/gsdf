// TabBar.tsx — GSDF Style Guide by Daftsins.
// Pages instead of a bigger window, and the home for surfaces and modes (never the header).
// A row of separate 1px boxes under the header: optional pixel icon + a lowercase word.
//   selected  bone fill, black word, slanted bottom-right corner
//   hover     box and word turn the product colour (instantly)
// Number keys 1..9 switch tabs when the panel has focus (wire in App, optional).
// The selected tab is UI state (persist it in plugin state if users expect it back).
import type { ReactNode } from 'react';
import Icon from '../icons/Icon';
import type { PixelIconName } from '../icons/pixel-icons';
import './TabBar.css';

export interface Tab { id: string; label: string; icon?: PixelIconName }

export default function TabBar({ tabs, current, onSelect, right }: {
  tabs: Tab[];
  current: string;
  onSelect: (id: string) => void;
  right?: ReactNode;           // a status/readout at the far end
}) {
  return (
    <nav className="tabs" role="tablist">
      {tabs.map((t, i) => (
        <button
          key={t.id}
          type="button"
          role="tab"
          aria-selected={current === t.id}
          title={`${t.label} (${i + 1})`}
          onClick={() => onSelect(t.id)}
        >
          {t.icon && <Icon name={t.icon} />}
          <span>{t.label}</span>
        </button>
      ))}
      {right && <span className="tabs-gap" />}
      {right}
    </nav>
  );
}
