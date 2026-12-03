// Window.tsx — GSDF Style Guide by Daftsins. The ImGui-style window: a 1px bone box
// with a bone title strip. It holds anything that is a PICTURE rather than a control:
// a scope, a spectrum, a photo, a 3D view, the flex piece.
//
//   ┌ scope ───────────────── 0.42 Hz ┐   strip: bone ground, black lowercase title (Mluvka),
//   │                                 │          optional status on the right (Azeret)
//   │        [ picture / canvas ]     │   body:  black, flush, no padding
//   └─────────────────────────────────┘
//
// A PHOTO WINDOW is just <Window title="hřebeny, 05:40"><img …/></Window>: the photo
// fills the body edge to edge (object-fit: cover), in its own colours.
// Windows sit inside a section, inset by the panel padding. Never nest windows.
import type { ReactNode } from 'react';
import './Window.css';

export default function Window({ title, status, children, height, className }: {
  title: ReactNode;          // lowercase word(s)
  status?: ReactNode;        // right side of the strip: a live number, a unit
  children?: ReactNode;      // the picture
  height?: number;           // body height in px; omit to flex
  className?: string;
}) {
  return (
    <div className={`win${className ? ' ' + className : ''}`}>
      <div className="win-strip">
        <span>{title}</span>
        {status != null && <span className="num">{status}</span>}
      </div>
      <div className="win-body" style={height ? { height } : undefined}>{children}</div>
    </div>
  );
}
