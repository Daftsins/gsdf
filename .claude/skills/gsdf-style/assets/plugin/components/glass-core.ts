// glass-core.ts — GSDF Style Guide by Daftsins. The liquid-glass optics, as one pure function.
//
// A capsule lens that REFRACTS the picture under it, the way Apple's liquid glass does:
//   rim      the picture bends strongly inward near the edge (a circular bevel: steep at the
//            rim, flat inside), so lines curve as they cross into the glass
//   middle   stays clear, with a gentle magnification (ZOOM)
//   colour   red and blue split ONLY where the glass bends (never in the clear middle)
//   light    a specular rim where the curved edge faces the light (top-left), a weaker
//            bounce on the opposite edge, and a 1px bright edge
//   body     a faint lift so the glass reads on pure black
// It is the ONLY rounded, glossy thing in the whole style. Never use CSS blur/sheen for it.
//
// Everything is in DEVICE pixels. `src` is the picture under the lens (an ImageData of the
// whole host surface); `out` is written for the lens rectangle only.

export interface GlassOptions {
  band?: number;      // bevel width in CSS px (default 16)
  push?: number;      // how far the rim bends the picture, CSS px (default 14)
  zoom?: number;      // magnification in the middle (default 1.18)
  split?: number;     // colour split at the rim, CSS px (default 3.2)
  lightX?: number;    // light direction (default from the top-left)
  lightY?: number;
}

export function renderGlass(src: ImageData, out: ImageData, lensX: number, lensY: number, dpr: number, o: GlassOptions = {}) {
  const band = (o.band ?? 16) * dpr, push = (o.push ?? 14) * dpr, zoom = o.zoom ?? 1.18, split = (o.split ?? 3.2) * dpr;
  const Lx = o.lightX ?? -0.55, Ly = o.lightY ?? -0.83;
  const W = out.width, H = out.height, SW = src.width, SH = src.height, s = src.data, d = out.data;
  const R = H / 2, hx = W / 2, hy = H / 2;

  const sdf = (x: number, y: number) => {
    const qx = Math.abs(x - hx) - (hx - R), qy = Math.abs(y - hy) - (hy - R);
    return Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - R;
  };
  const at = (x: number, y: number, c: number) => {
    const X = Math.round(x), Y = Math.round(y);
    return X < 0 || Y < 0 || X >= SW || Y >= SH ? 0 : s[(Y * SW + X) * 4 + c];
  };

  for (let j = 0; j < H; j++) {
    for (let i = 0; i < W; i++) {
      const k = (j * W + i) * 4, dist = sdf(i, j);
      if (dist > 0) { d[k + 3] = 0; continue; }
      const gx = sdf(i + 0.5, j) - sdf(i - 0.5, j), gy = sdf(i, j + 0.5) - sdf(i, j - 0.5);
      const gl = Math.hypot(gx, gy) || 1, nx = gx / gl, ny = gy / gl;
      const t = Math.min(1, -dist / band);                 // 0 at the rim, 1 in the flat middle
      const slope = 1 - Math.sqrt(1 - (1 - t) * (1 - t));  // circular bevel
      const bx = lensX + hx + (i - hx) / zoom - nx * slope * push;
      const by = lensY + hy + (j - hy) / zoom - ny * slope * push;
      const ca = slope * split;
      let r = at(bx - nx * ca, by - ny * ca, 0), g = at(bx, by, 1), b = at(bx + nx * ca, by + ny * ca, 2);
      r += 7; g += 7; b += 8;                               // faint body
      const facing = -(nx * Lx + ny * Ly), rim = Math.pow(1 - t, 5);
      const spec = rim * (Math.pow(Math.max(0, facing), 2.2) * 210 + Math.pow(Math.max(0, -facing), 3) * 70) + (dist > -1.1 * dpr ? 40 : 0);
      d[k] = Math.min(255, r + spec); d[k + 1] = Math.min(255, g + spec); d[k + 2] = Math.min(255, b + spec);
      d[k + 3] = Math.min(255, 255 * Math.min(1, -dist * 2 / dpr));   // anti-aliased edge
    }
  }
}
