/**
 * AppShell.tsx — GSDF Style Guide by Daftsins · app / tool half. The frame of a desktop tool
 * (the Moss editor is the model): an ImGui-style window of panes split by 1px bone lines.
 *
 *   ┌[mark] moss  file edit object view help ··········· underdwell › main [▶ play] ≡┐  menu bar (28px)
 *   ├ scene ──── 31 ┬──────────────── viewport ───────────────┬ wanderer ── creature ┤  pane strips (bone)
 *   │ list / tree   │  a Window body: the 3D view, a canvas…   │ inspector             │
 *   ├ cards ────────┴──────────────────────────────────────────┤                       │
 *   │ a Patch (cards, nodes)                                    │                       │
 *   ├───────────────────────────────────────────────────────────┴───────────────────────┤
 *   │ walk speed  how fast the wanderer moves (2 m/s ≈ a brisk walk)          moss 2.2  │  status bar = hint line
 *   └───────────────────────────────────────────────────────────────────────────────────┘
 *
 * Everything inside the panes is the PLUGIN component set (../../plugin/components): List,
 * BarSlider, NumberBox, Segment, TabBar, Patch, Window, GlassLens, Modal, the hint system.
 * App tokens make them denser; nothing is restyled per app.
 * The shell mounts the HintProvider; the status bar is the one hint line.
 */
import type { ReactNode } from 'react';
import { HintProvider, HintSlot } from '../../plugin/components/Hint';
import '../../plugin/components/Header.css';   // the menu bar reuses the header's mark and name
import './shell.css';

export function AppShell({ menubar, left, center, right, bottom, status, idle }: {
  menubar: ReactNode;
  left?: ReactNode;          // usually a <Pane>
  center: ReactNode;         // usually a <Pane> holding the main view
  right?: ReactNode;         // the inspector <Pane>
  bottom?: ReactNode;        // spans left + center: console, cards, timeline
  status?: ReactNode;        // right end of the status bar: fps, version, counts (Azeret)
  idle?: ReactNode;          // status-bar text when nothing is hovered
}) {
  const cols = [left && 'var(--pane-left)', 'minmax(0,1fr)', right && 'var(--pane-right)'].filter(Boolean).join(' ');
  const top = [left && 'left', 'center', right && 'right'].filter(Boolean).join(' ');
  const low = [left && 'bottom', 'bottom', right && 'right'].filter(Boolean).join(' ');
  return (
    <HintProvider>
      <div className="shell">
        {menubar}
        <div className="shell-grid" style={{
          gridTemplateColumns: cols,
          gridTemplateRows: bottom ? 'minmax(0,1fr) var(--pane-low)' : 'minmax(0,1fr)',
          gridTemplateAreas: bottom ? `"${top}" "${low}"` : `"${top}"`,
        }}>
          {left && <div className="shell-area" style={{ gridArea: 'left' }}>{left}</div>}
          <div className="shell-area" style={{ gridArea: 'center' }}>{center}</div>
          {right && <div className="shell-area" style={{ gridArea: 'right' }}>{right}</div>}
          {bottom && <div className="shell-area" style={{ gridArea: 'bottom' }}>{bottom}</div>}
        </div>
        <footer className="shell-status">
          <HintSlot idle={idle} />
          {status && <span className="shell-status-r num">{status}</span>}
        </footer>
      </div>
    </HintProvider>
  );
}

/** The 28px menu bar: mark · bold lowercase name · menu words ······ context · actions. */
export function MenuBar({ mark, name, menus, context, actions }: {
  mark: ReactNode; name: string; menus?: string[]; context?: ReactNode; actions?: ReactNode;
}) {
  return (
    <header className="hd shell-menubar">
      <span className="hd-mark" aria-hidden>{mark}</span>
      <span className="hd-name">{name}</span>
      {menus?.map((m) => <button key={m} type="button" className="shell-menu">{m}</button>)}
      <span className="gap" />
      {context && <span className="dim">{context}</span>}
      {actions}
    </header>
  );
}

/** A pane: bone title strip (title left, status right in Azeret), then its content. */
export function Pane({ title, status, children, tools }: { title: ReactNode; status?: ReactNode; tools?: ReactNode; children?: ReactNode }) {
  return (
    <section className="pane">
      <div className="pane-strip">
        <span>{title}</span>
        <span className="gap" />
        {tools}
        {status != null && <span className="num">{status}</span>}
      </div>
      <div className="pane-body">{children}</div>
    </section>
  );
}
