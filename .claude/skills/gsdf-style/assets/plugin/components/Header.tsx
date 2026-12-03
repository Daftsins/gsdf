// Header.tsx — GSDF Style Guide by Daftsins. The QUIET frame's top row (32px):
//
//   [mark] tape demo ······················· [warm        ▾] [≡]
//
//   mark      the maker's mark, 15px, bone (Daftsins' mill, the Moss Lump —
//             pass the SVG with fill="currentColor"). Top-left, always.
//   name      the product name, lowercase Mluvka 700, 13px. Never the product colour.
//   preset    a 1px bone box: current preset name + ▾, opens PresetMenu.tsx. A small
//             product-colour square after the name when edited since load.
//   menu      ≡ opens a hairline list (`menuTop` = optional settings block above it).
//
// That is ALL. No product code, no version (it lives in the menu), no bypass, no
// mode buttons — surfaces and modes are TABS (TabBar.tsx) under the header.
// `right` exists for the rare global utility a product truly needs (undo/redo, A/B),
// as bare IconButtons; keep it empty when you can.
import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import Icon from '../icons/Icon';
import './Header.css';

export interface MenuItem { label: string; onClick: () => void; destructive?: boolean }

export default function Header({ name, mark, presetName, presetDirty, presetsOpen, onPresets, right, menu, menuTop, version }: {
  name: string;                    // "tape demo" — lowercase
  mark: ReactNode;                 // the maker's mark, an <svg> with fill="currentColor"
  presetName?: string;
  presetDirty?: boolean;           // edited since loaded
  presetsOpen?: boolean;
  onPresets?: () => void;
  right?: ReactNode;               // rare: bare IconButtons for a global utility
  menu?: MenuItem[];
  menuTop?: ReactNode;             // optional settings block above the menu items
  version?: string;                // shown dim at the bottom of the menu, e.g. "1.0.0"
}) {
  const [open, setOpen] = useState(false);
  const wrap = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent) => { if (!wrap.current?.contains(e.target as Node)) setOpen(false); };
    window.addEventListener('pointerdown', close);
    return () => window.removeEventListener('pointerdown', close);
  }, [open]);

  return (
    <header className="hd">
      <span className="hd-mark" aria-hidden>{mark}</span>
      <span className="hd-name">{name}</span>
      <span className="gap" />
      {right}
      {onPresets && (
        <button type="button" className="hd-preset" aria-expanded={presetsOpen} title={presetName || 'presets'} onClick={onPresets}>
          <span className="hd-preset-name">{presetName || 'presets'}</span>
          {presetDirty && presetName && <i className="hd-dirty" aria-label="edited" />}
          <Icon name="caretDown" />
        </button>
      )}
      {menu && (
        <div className="hd-menu-wrap" ref={wrap}>
          <button type="button" className="hd-menu" title="menu" aria-expanded={open} onClick={() => setOpen(!open)}>
            <Icon name="menu" />
          </button>
          {open && (
            <div className="hd-menu-list" role="menu">
              {menuTop && <div className="hd-menu-top">{menuTop}</div>}
              {menu.map((m) => (
                <button key={m.label} type="button" role="menuitem"
                  className={`hd-menu-item${m.destructive ? ' hd-menu-item--destructive' : ''}`}
                  onClick={() => { setOpen(false); m.onClick(); }}>
                  {m.label}
                </button>
              ))}
              {version && <span className="hd-version num">{version}</span>}
            </div>
          )}
        </div>
      )}
    </header>
  );
}
