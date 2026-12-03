// reference-mockup.tsx — GSDF Style Guide by Daftsins · app / tool half. The readable source of
// reference-mockup.html: a slice of the Moss editor, composed ONLY from components/AppShell.tsx and
// the plugin component set, at tool density (app/tokens.css). Moss orange is the product colour.
// The PNG is rendered with a hint showing (?hint=walk).
import { useContext, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AppShell, MenuBar, Pane } from './components/AppShell';
import List from '../plugin/components/List';
import BarSlider from '../plugin/components/BarSlider';
import NumberBox from '../plugin/components/NumberBox';
import { Segment } from '../plugin/components/Segment';
import Patch from '../plugin/components/Patch';
import Window from '../plugin/components/Window';
import { HintApiContext } from '../plugin/components/hint-core';

// The Moss mark: the Lump (brand/final/moss), fill = currentColor.
const Lump = () => (
  <svg viewBox="20 32 200 176" fill="currentColor" aria-hidden="true">
    <path fillRule="evenodd" d="M28,200 V128 A88,88 0 0 1 116,40 H170 A42,42 0 0 1 212,82 V200 Z M140,90 H180 V130 H140 Z" />
  </svg>
);

// The viewport placeholder: in Moss this is the game's own render. Hairlines only here.
const Viewport = () => (
  <svg viewBox="0 0 600 320" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <g fill="none" stroke="var(--ink-line)">
      <path d="M0 220H600M-200 320L300 190L800 320M-60 320L300 190L660 320M80 320L300 190L520 320M220 320L300 190L380 320M0 250H600M0 285H600" />
    </g>
    <g fill="var(--color-bg)" stroke="var(--ink-text)">
      <path d="M120 222V160L180 140L240 160V222Z" /><path d="M120 160L180 180L240 160M180 180V234" fill="none" />
      <path d="M400 224C400 170 440 130 470 130C500 130 520 170 520 224Z" />
      <circle cx="345" cy="158" r="10" /><path d="M332 224L338 175H352L358 224Z" />
    </g>
    <g fill="none" stroke="var(--ink-live)"><rect x="310" y="118" width="70" height="106" /></g>
    <rect x="310" y="106" width="62" height="12" fill="var(--ink-live)" />
    <text x="314" y="115" fontFamily="Azeret Mono" fontSize="9" fill="var(--ink-on-live)">wanderer</text>
  </svg>
);

const f1 = (v: number, unit: string, span: number, off = 0) => `${(off + v * span).toFixed(1)} ${unit}`;

function ForcedHint() {
  const api = useContext(HintApiContext);
  useEffect(() => {
    if (api && new URLSearchParams(location.search).get('hint') === 'walk')
      api.show({ title: 'walk speed', value: '2.1 m/s', text: 'how fast the wanderer moves (2 m/s ≈ a brisk walk)' }, {});
  }, [api]);
  return null;
}

function App() {
  const [sel, setSel] = useState('wanderer');
  const [walk, setWalk] = useState(0.42);
  const [turn, setTurn] = useState(0.5);
  const [weight, setWeight] = useState(0.3);
  const [x, setX] = useState(0.62), [y, setY] = useState(0.5), [z, setZ] = useState(0.31);
  const [look, setLook] = useState(1);
  return (
    <AppShell
      menubar={<MenuBar mark={<Lump />} name="moss" menus={['file', 'edit', 'object', 'view', 'help']}
        context="underdwell › main" actions={<button type="button" className="btn on">play</button>} />}
      left={<Pane title="scene" status="31">
        <ForcedHint />
        <List ariaLabel="scene" selected={sel} onSelect={setSel} items={[
          { id: 'sun', name: 'sun', code: 'light', tag: 'text' },
          { id: 'ground', name: 'ground', code: 'terrain' },
          { id: 'trees', name: 'trees', code: '6' },
          { id: 'wanderer', name: 'wanderer', code: 'creature', hint: { title: 'wanderer', text: 'a creature that walks between random spots' } },
          { id: 'rock', name: 'rock' },
          { id: 'cam', name: 'main camera' },
          { id: 'director', name: 'director', code: 'script' },
        ]} />
      </Pane>}
      center={<Pane title="viewport" status="60 fps"><Window title="viewport"><Viewport /></Window></Pane>}
      right={<Pane title="wanderer" status="creature">
        <div className="sec">place</div>
        <div className="insp">
          <div className="insp-row"><span className="lbl">position</span>
            <NumberBox prefix="x" value={x} onChange={setX} format={(v) => f1(v, '', 40, -12).trim()} width={46} />
            <NumberBox prefix="y" value={y} onChange={setY} format={(v) => f1(v, '', 10, -5).trim()} width={46} />
            <NumberBox prefix="z" value={z} onChange={setZ} format={(v) => f1(v, '', 20, -10).trim()} width={46} />
          </div>
        </div>
        <div className="sec">creature</div>
        <div className="insp moss-bars">
          <BarSlider label="walk speed" value={walk} onChange={setWalk} format={(v) => f1(v, 'm/s', 5)} hero
            hint="how fast the wanderer moves (2 m/s ≈ a brisk walk)" />
          <BarSlider label="turn speed" value={turn} onChange={setTurn} format={(v) => `${Math.round(v * 360)} °/s`}
            hint="how fast it turns to face where it goes" />
          <BarSlider label="weight" value={weight} onChange={setWeight} format={(v) => `${Math.round(v * 260)} kg`}
            hint="how heavy it is (80 kg ≈ an adult)" />
          <div className="insp-row"><span className="lbl">look</span>
            <Segment ariaLabel="look" value={look} onChange={setLook} size="sm" options={[
              { value: 0, label: 'flat' }, { value: 1, label: 'smooth' }, { value: 2, label: 'balls' }]} />
          </div>
        </div>
      </Pane>}
      bottom={<Pane title="wander.tell · cards" status="4">
        <Patch height={110} nodes={[
          { id: 'a', label: 'when the scene starts', x: 16, y: 18, on: true },
          { id: 'b', label: 'walk to a random spot', x: 200, y: 44 },
          { id: 'c', label: 'wait 1.5 s', x: 390, y: 18 },
          { id: 'd', label: 'play step.wav', x: 520, y: 62 },
        ]} wires={[{ from: 'a', to: 'b' }, { from: 'b', to: 'c' }, { from: 'c', to: 'd' }]} />
      </Pane>}
      status="moss 2.2"
      idle="ready"
    />
  );
}

createRoot(document.getElementById('root')!).render(<App />);

/* App.css — layout for this app, tokens only:
.insp.moss-bars { --bar-lbl: 72px; --bar-val: 52px; padding: var(--space-1) var(--space-3); gap: 0; }
.insp.moss-bars .insp-row { padding: 0; }
*/
