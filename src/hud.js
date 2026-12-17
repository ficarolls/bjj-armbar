// Flat things over the picture: captions, the belt that shows the step, small labels, and the real interface in the last part.
import { W, H, CAPS, CUT, UI, VOICE } from './plan.js'
import { clamp, out, back, sr, smooth, into, lerp } from './lib.js'
const INK = '#15120e', CREAM = '#f7f3ea', BELT = ['#f4efe4', '#1d4df0', '#7a2fe8', '#8f4a1a', '#151518'], STEP = [CUT.white, CUT.blue, CUT.purple, CUT.brown, CUT.black]
const font = (w, s, f = 'Instrument') => `${w} ${s}px ${f}`
const light = t => t >= CUT.white - 0.1 && t < CUT.blue || t >= CUT.miss1 && t < CUT.safe // a light world needs dark letters
function caption(c, t) { // a patch sewn on, words come in as they are said
  const k = CAPS.find(k => t >= k.a && t < k.b); if (!k || t >= UI[0] && t < UI[1] - 0.2) return; c.save(); c.font = font(700, 62); c.textBaseline = 'middle'; const sp = c.measureText(' ').width, ws = k.w.map(w => c.measureText(w[0]).width), tot = ws.reduce((a, b) => a + b, 0) + sp * (ws.length - 1), o = sr(t, k.a, k.a + 0.1) * (1 - sr(t, k.b - 0.08, k.b)), y = 1620, w = tot + 92, h = 112, s = lerp(0.94, 1, out((t - k.a) / 0.22))
  c.globalAlpha = o; c.translate(W / 2, y); c.scale(s, s); c.fillStyle = '#101013'; c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 14); c.fill(); c.strokeStyle = 'rgba(247,243,234,.34)'; c.lineWidth = 2.5; c.setLineDash([11, 7]); c.beginPath(); c.roundRect(-w / 2 + 9, -h / 2 + 9, w - 18, h - 18, 8); c.stroke(); let x = -tot / 2; c.fillStyle = CREAM
  k.w.forEach(([q, at], i) => { const u = clamp((t - at + 0.05) / 0.14); c.globalAlpha = o * (0.28 + 0.72 * u); c.fillText(q, x, 3); x += ws[i] + sp }); c.restore()
}
// the belt at the top: five parts, the current one is dyed
export function belt(c, x, y, w, h, done, o = 1) {
  c.save(); c.globalAlpha = o; const g = 8, s = (w - g * 4) / 5
  for (let i = 0; i < 5; i++) { const X = x + i * (s + g), u = clamp(done - i); c.fillStyle = 'rgba(128,124,132,.38)'; c.beginPath(); c.roundRect(X, y, s, h, 5); c.fill(); if (u <= 0) continue; c.save(); c.beginPath(); c.roundRect(X, y, s * u, h, 5); c.clip(); c.fillStyle = BELT[i]; c.fillRect(X, y, s, h); c.fillStyle = i === 0 ? 'rgba(0,0,0,.10)' : 'rgba(255,255,255,.14)'; for (let r = 1; r < 5; r++) for (let d = 0; d < s; d += 12) c.fillRect(X + d, y + h * r / 5 - 1, 7, 2); c.fillStyle = i === 4 ? '#e01d12' : '#101013'; c.fillRect(X + s * 0.72, y, s * 0.2, h); c.restore(); c.strokeStyle = i === 0 ? 'rgba(0,0,0,.18)' : 'rgba(255,255,255,.22)'; c.lineWidth = 2; c.beginPath(); c.roundRect(X, y, s, h, 5); c.stroke() } c.restore()
}
const NAMES = ['1  Pull him down', '2  Trap the arm', '3  Turn sideways', '4  Leg over', '5  Lift']
export function drawUI(c, t, info, shot) {
  c.clearRect(0, 0, W, H)
  if (shot && t >= UI[0] && t < UI[1]) { // the page opens from the middle of the film and closes again
    const a = out((t - UI[0]) / 0.55, 4), z = into((t - UI[1] + 0.4) / 0.4, 3), s = lerp(0.72, 1, a) * lerp(1, 1.25, z), r = lerp(90, 0, a); c.save(); c.globalAlpha = clamp(a * 2) * (1 - z); c.translate(W / 2, H / 2); c.scale(s, s); c.beginPath(); c.roundRect(-W / 2, -H / 2, W, H, r); c.clip(); c.drawImage(shot.img, -W / 2, -H / 2, W, H)
    if (shot.finger) { const [x, y, d] = shot.finger; c.translate(-W / 2, -H / 2); c.fillStyle = `rgba(255,255,255,${0.35 + 0.35 * d})`; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = 3; c.beginPath(); c.arc(x, y, 44 - 8 * d, 0, 7); c.fill(); c.stroke() } c.restore()
  }
  const o = sr(t, CUT.white, CUT.white + 0.3) * (1 - sr(t, CUT.xray - 0.1, CUT.xray + 0.2)); if (o > 0) {
    let i = 4; while (i > 0 && t < STEP[i]) i--; const next = STEP[i + 1] ?? CUT.xray, done = i + clamp((t - STEP[i]) / (next - STEP[i]) * 1.02); belt(c, 90, 150, W - 180, 34, done, o)
    c.save(); c.globalAlpha = o * sr(t, STEP[i] + 0.05, STEP[i] + 0.3); c.font = font(650, 40); c.fillStyle = light(t) ? INK : CREAM; c.textBaseline = 'top'; c.fillText(NAMES[i], 90, 206 + (1 - out((t - STEP[i]) / 0.35)) * 14); c.restore()
  }
  // the angle of his elbow while the hips go up
  const g = sr(t, CUT.lift + 0.15, CUT.lift + 0.4) * (1 - sr(t, CUT.xray - 0.1, CUT.xray + 0.15)); if (g > 0 && info.elbow) { const [x, y] = info.elbow, ex = x + 190, ey = y - 120; c.save(); c.globalAlpha = g; c.strokeStyle = CREAM; c.lineWidth = 4; c.beginPath(); c.arc(x, y, 22, 0, 7); c.moveTo(x + 18, y - 13); c.lineTo(ex - 10, ey + 8); c.stroke(); c.font = font(900, 92, 'Anybody'); c.fillStyle = info.angle > 174 ? '#ff5236' : CREAM; c.shadowColor = 'rgba(0,0,0,.5)'; c.shadowBlur = 20; c.textBaseline = 'middle'; c.fillText(Math.round(info.angle) + '°', ex, ey); c.restore() }
  const l = sr(t, VOICE.xray2 + 0.8, VOICE.xray2 + 1.1) * (1 - sr(t, VOICE.xray2 + 1.95, VOICE.xray2 + 2.15)); if (l > 0 && info.ligament) { const [x, y] = info.ligament; c.save(); c.globalAlpha = l; c.strokeStyle = '#ff5236'; c.lineWidth = 5; c.beginPath(); c.moveTo(x, y - 14); c.lineTo(x, 640); c.stroke(); c.font = font(700, 54); const w = c.measureText('Ulnar collateral ligament').width + 76, X = clamp(x, w / 2 + 40, W - w / 2 - 40); c.fillStyle = '#e01d12'; c.beginPath(); c.roundRect(X - w / 2, 540, w, 100, 14); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('Ulnar collateral ligament', X, 592); c.restore() }
  if (t > CUT.end) { const u = out((t - CUT.end - 2.8) / 0.5); if (u > 0) { c.save(); c.globalAlpha = u; c.textAlign = 'center'; c.fillStyle = CREAM; c.font = font(700, 58); c.fillText('Try it in your browser', W / 2, 1640 + (1 - u) * 20); c.font = font(600, 40); c.globalAlpha = u * 0.8; c.fillText('ficarolls.github.io/bjj-armbar', W / 2, 1712 + (1 - u) * 20); c.restore() } belt(c, 90, 150, W - 180, 34, 5 * smooth((t - CUT.end - 0.3) / 1.6), sr(t, CUT.end + 0.2, CUT.end + 0.4)) }
  caption(c, t)
}
