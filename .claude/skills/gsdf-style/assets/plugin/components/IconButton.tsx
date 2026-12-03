// IconButton.tsx — GSDF Style Guide by Daftsins.
// A filled square button holding one pixel icon, optionally followed by a label
//   one size: --ctl-h (20px), a 1px bone box
//   rest     bone outline, bone icon; hover = product colour
//   pressed  -> bone fill, black icon (a toggle: lock, link, A/B)
//   bare     -> no box; the icon alone, product colour on hover (header utilities)
// Every icon-only button carries `title` — its label and its tooltip. Pass `hint` to
// say more in the hint slot (the title stays the accessible name).
import type { ReactNode } from 'react';
import Icon from '../icons/Icon';
import type { PixelIconName } from '../icons/pixel-icons';
import { useHint } from './hint-core';
import type { Hint } from './hint-core';
import './IconButton.css';

export interface IconButtonProps {
  icon: PixelIconName;
  title: string;
  onClick?: () => void;
  pressed?: boolean;          // omit for a plain action button
  size?: 'sm' | 'md';
  bare?: boolean;
  disabled?: boolean;
  hint?: Hint;
  children?: ReactNode;       // optional visible label after the icon
}

export default function IconButton({ icon, title, onClick, pressed, size = 'md', bare, disabled, hint, children }: IconButtonProps) {
  const hintProps = useHint(hint);
  const cls = ['ib', `ib--${size}`, bare ? 'ib--bare' : '', children ? 'ib--label' : ''].filter(Boolean).join(' ');
  return (
    <button
      type="button"
      className={cls}
      title={title}
      aria-label={children ? undefined : title}
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onClick}
      {...hintProps}
    >
      <Icon name={icon} />
      {children && <span className="ib-text">{children}</span>}
    </button>
  );
}
