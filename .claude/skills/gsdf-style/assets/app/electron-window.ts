/**
 * GSDF Style Guide by Daftsins — the Electron window for an app or tool.
 *
 * Opaque pure black, like every surface in the style: no vibrancy, no acrylic, no transparency.
 * macOS: hidden-inset title bar, the traffic lights centred in the 28px menu bar
 * (tokens.css --row-head). Windows: hidden title bar with a bone-on-black overlay.
 * Linux: the native frame. `backgroundColor` is black so nothing flashes before paint.
 */
import { BrowserWindow, type BrowserWindowConstructorOptions } from 'electron';

export const MENU_BAR_HEIGHT = 28;   // matches --row-head in tokens.css

/** Pure, so it can be unit-tested without opening a window. */
export function windowOptions(preload: string, opts: { width?: number; height?: number; minWidth?: number; minHeight?: number } = {}): BrowserWindowConstructorOptions {
  const base: BrowserWindowConstructorOptions = {
    show: false,                     // show on 'ready-to-show'
    width: opts.width ?? 1280,
    height: opts.height ?? 800,
    minWidth: opts.minWidth ?? 900,
    minHeight: opts.minHeight ?? 560,
    backgroundColor: '#000000',
    webPreferences: { contextIsolation: true, nodeIntegration: false, preload },
  };
  if (process.platform === 'darwin') {
    return { ...base, titleBarStyle: 'hiddenInset', trafficLightPosition: { x: 10, y: 8 } };
  }
  if (process.platform === 'win32') {
    return { ...base, titleBarStyle: 'hidden', titleBarOverlay: { color: '#000000', symbolColor: '#E8E4DA', height: MENU_BAR_HEIGHT } };
  }
  return { ...base, frame: true };
}

/** Small fixed utility window (launcher, about, picker): same black, not resizable. */
export function utilityOptions(preload: string, width = 520, height = 380): BrowserWindowConstructorOptions {
  return { ...windowOptions(preload, { width, height, minWidth: width, minHeight: height }), resizable: false, maximizable: false, fullscreenable: false, center: true };
}

export function createWindow(preload: string, url: string): BrowserWindow {
  const win = new BrowserWindow(windowOptions(preload));
  win.once('ready-to-show', () => win.show());
  void win.loadURL(url);
  return win;
}
