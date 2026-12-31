// Shared by the three concept previews. Copy = docs/COPY.md (her words).
export const LINES = [
  "I got my Mac through you, and I've been able to build these things without anxiety.",
  "My mindset has shifted drastically, and dreaming bigger has become my MO.",
  "You made this year one of my favourite years.",
  "You make the world a better place to be in.",
  "Words fail me when it comes to telling you the excitement, joy and amazement I feel inside.",
  "You built a solid foundation for me to build upon, and I don't take it lightly.",
  "I truly appreciate everything you have done this year, and I'll forever cherish the fact that I met you.",
  "Happy New Year!",
  "I pray that everything you behold will be a 1000x better, because you are in it.",
  "I wish you long life and a lot of prosperity, and may your heart's desires be fulfilled.",
  "I pray for ease in your life and lesser burdens.",
  "And when the storms of life come towards you, may you have the strength to face them.",
  "(We pray for less storms.)",
];
export const POSTERS = ['botome-wide-poster','weshop-wide-poster','skillclub-wide-poster','afimpp-wide-poster','cnc-wide-poster','fundvestor-tall-poster'];
export const POSTER_NAMES = ['Botome','WeShopAfrica','Skill Club','AfIMPP','Code & Cocktails','FundVestor'];

export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;

// cubic-bezier(x1,y1,x2,y2) → easing fn (same numbers as the Remotion skills)
export function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const sx = t => ((ax * t + bx) * t + cx) * t, sy = t => ((ay * t + by) * t + cy) * t;
  const dx = t => (3 * ax * t + 2 * bx) * t + cx;
  return x => {
    if (x <= 0) return 0; if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) { const e = sx(t) - x; if (Math.abs(e) < 1e-5) break; const d = dx(t); if (Math.abs(d) < 1e-6) break; t -= e / d; }
    return sy(clamp(t));
  };
}
export const EASE = {
  hero: bezier(0.1, 0.1, 0.15, 0.9),      // apple HeroMove (MacBook lid, 3.17 s)
  appleInOut: bezier(0.4, 0, 0.6, 1),      // apple.com dominant in-out
  settle: bezier(0.25, 1, 0.5, 1),         // raylight rl.settle (UI arriving)
  inOut: bezier(0.42, 0, 0.58, 1),         // raylight rl.inOut
  natural: bezier(0.65, 0, 0.35, 1),       // jitter Natural
  slowDown: bezier(0.22, 1, 0.36, 1),      // jitter Slow down (entrances)
  accelerate: bezier(0.64, 0, 0.78, 0),    // jitter Accelerate (exits)
  out: bezier(0.16, 1, 0.3, 1),            // scene-craft OUT (count-ups)
  m3: bezier(0.2, 0, 0, 1),                // M3 emphasized
  line: bezier(0.4, 0.05, 0.25, 0.9),      // motionvid line draw
};
// keyframes: kf(t, [[t0,v0],[t1,v1],...], ease) — clamped, eased per segment
export function kf(t, keys, ease = EASE.inOut) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
    if (t <= t1) { const e = ease((t - t0) / (t1 - t0)); return Array.isArray(v0) ? v0.map((v, j) => lerp(v, v1[j], e)) : lerp(v0, v1, e); }
  }
  return keys[keys.length - 1][1];
}
// progress of a tall sticky section: 0 when its top hits the viewport top, 1 when its bottom hits the viewport bottom
export function stickyP(el) { const r = el.getBoundingClientRect(); return clamp(-r.top / Math.max(1, r.height - innerHeight)); }
export function onScroll(fn) {
  let q = false; const run = () => { q = false; fn(); };
  const req = () => { if (!q) { q = true; requestAnimationFrame(run); } };
  addEventListener('scroll', req, { passive: true }); addEventListener('resize', req); req(); return req;
}
export const hexLerp = (a, b, t) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); const A = p(a), B = p(b); return '#' + A.map((v, i) => Math.round(lerp(v, B[i], t)).toString(16).padStart(2, '0')).join(''); };
