// The clock of the film. The voice, the sound and the picture all read these numbers. 128 beats a minute: a beat is 0.46875 s.
import LINES from './lines.json'
export const FPS = 60, W = 1080, H = 1920, B = 60 / 128, DUR = 155 * B, q = n => n * B
// when each line is said
export const VOICE = { hook1: 1.5, hook2: 4.62, white: 7.9, blue: 13.95, purple: 20.1, brown: 26.15, black1: 31.75, black2: 36.42, xray1: 38.45, xray2: 43.85, miss1: 47.75, miss2: 50.1, miss3: 52.42, safe: 55.3, demo: 58.5, end: 67.0 }
// cuts between shots, in beats; the open shutter never reaches over one
export const CUT = { title: q(10), white: q(17), ankles: q(23), pull: q(26), blue: q(30), wrist: q(35), elbow: q(38), chest: q(40), purple: q(43), hip: q(45), turn: q(47), back: q(52), brown: q(56), squeeze: q(62), black: q(68), thumb: q(70), seat: q(73.5), lift: q(77), xray: q(82), lig: q(94), miss1: q(102), miss2: q(107), miss3: q(112), safe: q(118), demo: q(125), end: q(142) }
export const CUTS = Object.values(CUT)
export const TAPS = [q(1), q(2), q(3)], TAPS2 = [q(99), q(99.9), q(100.8)], TAP3 = q(121.5)
// when the real interface is on the screen
export const UI = [CUT.demo, CUT.end]
// captions: short groups of words, each shown from its first word to the next group
export const CAPS = []
for (const l of LINES) {
  const t0 = VOICE[l.id], tokens = l.text.split(' '); let g = [], k = 0
  const flush = () => { if (g.length) CAPS.push({ a: t0 + g[0][1] - 0.04, b: t0 + g.at(-1)[2] + 0.3, w: g.map(x => [x[0], t0 + x[1]]) }); g = [] }
  for (const w of tokens) { const m = l.words[k++]; g.push([w, m[1], m[2]]); const n = g.reduce((s, x) => s + x[0].length + 1, 0); if (/[.!?,]$/.test(w) && n > 9 || n > 19) flush() } flush()
}
CAPS.forEach((c, i) => { const n = CAPS[i + 1]; if (n) c.b = n.a - c.b < 0.5 ? n.a : c.b })
