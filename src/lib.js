export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t
export const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x) }, smoother = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10) }
export const ramp = (t, a, b) => clamp((t - a) / (b - a)), sr = (t, a, b) => smooth(ramp(t, a, b))
export const out = (x, p = 3) => 1 - (1 - clamp(x)) ** p, into = (x, p = 3) => clamp(x) ** p
export const back = (x, s = 1.9) => { x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1 }
export const spring = (x, f = 3, d = 5) => x <= 0 ? 0 : 1 - Math.exp(-d * x) * Math.cos(f * 2 * Math.PI * x)
export const hash = (a, b = 0) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296 }
export const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b) } return r }
// value of a list of [time, value...] keys with a smooth step between neighbours
export function track(keys, t, ease = smooth) { if (t <= keys[0][0]) return keys[0].slice(1); for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) { const a = keys[i - 1], b = keys[i], u = ease((t - a[0]) / (b[0] - a[0])); return a.slice(1).map((v, j) => lerp(v, b[j + 1], u)) } return keys.at(-1).slice(1) }
// smooth curve through keys without stops (monotone cubic)
export function curve(keys, t) {
  const n = keys.length; if (t <= keys[0][0]) return keys[0].slice(1); if (t >= keys[n - 1][0]) return keys[n - 1].slice(1)
  let i = 1; while (t >= keys[i][0]) i++; const a = keys[i - 1], b = keys[i], h = b[0] - a[0], u = (t - a[0]) / h
  return a.slice(1).map((_, j) => { const k = j + 1, s = (p, q) => (q[k] - p[k]) / (q[0] - p[0]), d = s(a, b), tan = (p, q, r) => { const x = s(p, q), y = s(q, r); return x * y <= 0 ? 0 : 2 * x * y / (x + y) }, m0 = i > 1 ? tan(keys[i - 2], a, b) : 0, m1 = i < n - 1 ? tan(a, b, keys[i + 1]) : 0, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * h * m0 + (3 * u2 - 2 * u3) * b[k] + (u3 - u2) * h * m1 })
}
