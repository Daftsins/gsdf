// reference-mockup.tsx — GSDF Style Guide by Daftsins. The readable source of reference-mockup.html:
// a tape demo (a tape wow-and-flutter effect), composed ONLY from components/ + icons/ +
// tokens, in the quiet frame: header · tabs · sections · footer hint line.
// The flex piece is liquid glass over a line scope. Signal is faked so the wires, the scope and
// the meter move; nothing else does. The PNG is rendered with a hint showing (?hint=wobble).
// Its plugin-specific layout CSS (this plugin's App.css) is the comment at the bottom.
import { useContext, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import PluginCanvas from './components/PluginCanvas';
import Header from './components/Header';
import TabBar from './components/TabBar';
import Footer from './components/Footer';
import Window from './components/Window';
import Patch from './components/Patch';
import LineScope from './components/LineScope';
import GlassLens from './components/GlassLens';
import BarSlider from './components/BarSlider';
import NumberBox from './components/NumberBox';
import { Segment } from './components/Segment';
import { Meter, BigReadout } from './components/Meter';
import { HintApiContext } from './components/hint-core';

// acme's mark: the mill with four windows (brand/final/acme), fill = currentColor.
const Mill = () => (
  <svg viewBox="40 30 160 180" fill="currentColor" aria-hidden="true">
    <path fillRule="evenodd" d="M50.45 200V89.18C50.45 79.53 56.85 71.09 66.03 68.41C75.3 65.72 85.22 69.52 90.32 77.68C92.92 81.3 97.56 82.87 101.82 81.48C106.18 80.18 109.06 76.2 109.06 71.65V55.24C109.06 48.93 112.95 43.18 118.89 40.96C124.82 38.73 131.59 40.49 135.77 45.22L184.92 101.88C187.88 105.41 189.55 109.77 189.55 114.31V176.82L143.18 200H50.45ZM125.75 118.85H102.57V130.45H125.75V118.85ZM90.97 142.04H67.79V153.63H90.97V142.04ZM90.97 118.85H67.79V130.45H90.97V118.85ZM125.75 142.04H102.57V153.63H125.75V142.04Z" />
  </svg>
);

// A fake signal: a slow swell with a little flutter. Real plugins read the bridge.
const t0 = performance.now();
const now = () => (performance.now() - t0) / 1000;
const level = () => { const t = now(); return Math.max(0, Math.min(1, 0.55 + 0.35 * Math.sin(t * 1.7) * Math.sin(t * 0.43) + 0.12 * Math.sin(t * 9.1))); };
const wave = () => {
  const t = now(), lv = level(), out = new Float32Array(180);
  for (let i = 0; i < out.length; i++) { const x = i * 2; out[i] = (Math.sin(x / 18 + t * 2) * 0.42 * Math.sin(x / 90 + t * 0.6) + Math.sin(x / 5.3 + t * 7) * 0.08) * lv; }
  return out;
};

const pct = (v: number) => `${Math.round(v * 100)} %`;
const hz = (v: number) => `${Math.round(20 * Math.pow(25, v))} Hz`;
const db = (v: number) => `${v >= 0.5 ? '+' : ''}${((v - 0.5) * 24).toFixed(1)} dB`;
const ms = (v: number) => `${Math.round(v * 500)} ms`;

function ForcedHint() {   // ?hint=wobble shows the footer hint for the reference screenshot
  const api = useContext(HintApiContext);
  useEffect(() => {
    if (api && new URLSearchParams(location.search).get('hint') === 'wobble')
      api.show({ title: 'wobble', value: '52 %', text: 'how far the pitch drifts as the tape speeds up and slows down' }, {});
  }, [api]);
  return null;
}

function App() {
  const [tab, setTab] = useState('tape');
  const [wob, setWob] = useState(0.52);
  const [hpf, setHpf] = useState(0.24);
  const [cmp, setCmp] = useState(0.68);
  const [tape, setTape] = useState(1);
  const [dly, setDly] = useState(0.24);
  const scope = useRef<HTMLCanvasElement | null>(null);

  return (
    <PluginCanvas>
      <ForcedHint />
      <Header name="tape demo" mark={<Mill />} presetName="warm" onPresets={() => {}} version="1.0.0"
        menu={[{ label: 'manual', onClick: () => {} }, { label: 'licence', onClick: () => {} }]} />
      <TabBar current={tab} onSelect={setTab} tabs={[{ id: 'tape', label: 'tape' }, { id: 'age', label: 'age' }, { id: 'output', label: 'output' }]} />
      <div className="body">
        <div className="sec">signal path</div>
        <Patch height={84} getLevel={level}
          nodes={[
            { id: 'in', label: 'input', x: 0, y: 6, hint: { title: 'input', text: 'the signal coming in from the track' } },
            { id: 'tape', label: 'tape', x: 150, y: 40, on: true, hint: { title: 'tape', text: 'the tape machine; click to open its settings' }, onClick: () => setTab('tape') },
            { id: 'wet', label: 'wet', x: 326, y: 6, hint: { title: 'wet', text: 'the copy that went through the tape' } },
            { id: 'dry', label: 'dry', x: 326, y: 62, hint: { title: 'dry', text: 'the untouched copy' } },
          ]}
          wires={[{ from: 'in', to: 'tape' }, { from: 'tape', to: 'wet', label: '62%' }, { from: 'tape', to: 'dry', label: '38%', gain: 0.6 }]} />

        <div className="sec">wow &amp; flutter</div>
        <Window title="scope" status="0.42 Hz" height={84}>
          <LineScope ref={scope} getPoints={wave} />
          <GlassLens source={() => scope.current} x={0.46} y={0.5} />
        </Window>

        <div className="sec">drive</div>
        <div className="stack pad sabi-bars">
          <BarSlider label="wobble" value={wob} onChange={setWob} format={pct} hero defaultValue={0.5}
            hint="how far the pitch drifts as the tape speeds up and slows down" />
          <BarSlider label="hpf" value={hpf} onChange={setHpf} format={hz} defaultValue={0}
            hint="cuts the lows below this before they hit the tape" />
          <BarSlider label="compress" value={cmp} onChange={setCmp} format={db} defaultValue={0.5}
            hint="squashes the peaks on the way onto the tape" />
        </div>
        <div className="row pad sabi-row">
          <Segment ariaLabel="tape" value={tape} onChange={setTape} options={[
            { value: 0, label: 'ferric', hint: { title: 'ferric', text: 'type i: soft top, the most hiss' } },
            { value: 1, label: 'chrome', hint: { title: 'chrome', text: 'type ii: clean, bright, steady' } },
            { value: 2, label: 'metal', hint: { title: 'metal', text: 'type iv: the most headroom, hard top' } },
          ]} />
          <span className="gap" />
          <NumberBox label="delay" value={dly} onChange={setDly} format={ms} hint="time between the dry and the tape copy" />
        </div>

        <div className="sec">output</div>
        <div className="row pad sabi-out">
          <BigReadout value="-4.8" unit="dB gain reduction" />
          <span className="gap" />
          <Meter getLevel={() => -30 + level() * 30} length={120} />
        </div>
      </div>
      <Footer idle="point at anything to see what it does" />
    </PluginCanvas>
  );
}

createRoot(document.getElementById('root')!).render(<App />);

/* App.css — layout for this plugin, tokens only:
.sabi-bars { --bar-lbl: 64px; --bar-val: 58px; }
.sabi-row { margin-top: var(--space-3); }
.sabi-out .ro-big { padding: 0; }
*/
