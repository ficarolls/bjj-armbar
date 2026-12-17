// The page that draws film frames: window.film.frame(f, samples) draws, window.film.send posts the pixels
import * as THREE from 'three'
import { makeFilm } from '../src/film.js'
import { drawUI } from '../src/hud.js'
import { W, H, FPS, UI, CUTS } from '../src/plan.js'
const k = +(new URLSearchParams(location.search).get('k') || 1), w = Math.round(W * k / 2) * 2, h = Math.round(H * k / 2) * 2, canvas = document.getElementById('gl')
await Promise.all([document.fonts.load('900 60px Anybody'), document.fonts.load('700 60px Instrument'), document.fonts.load('600 60px Instrument')])
const M = await makeFilm(canvas), gl = M.S.r.getContext(); M.S.size(w, h)
const ui = document.createElement('canvas'); ui.width = W; ui.height = H; const cx = ui.getContext('2d'), tex = new THREE.CanvasTexture(ui); tex.premultiplyAlpha = true; tex.generateMipmaps = false; tex.minFilter = THREE.LinearFilter
const shots = new Map(), jobs = [], buf = new Uint8Array(w * h * 4), p = new THREE.Vector3(); let track = null
const at = v => { v.project(M.S.cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H] }
window.film = {
  w, h, M,
  frame(f, n, hud = true) {
    const t = f / FPS; if (hud) { M.world(t); M.S.cam.updateProjectionMatrix(); M.S.cam.updateMatrixWorld(); const D = M.F.D, i = D.ix.lowerarm_r, e = D.joint('lowerarm_r', p.clone()); let n = 0; const s = D.sk, g = D.bones.geometry.attributes.aG.array, l = new THREE.Vector3(); if (D.bones.visible) for (let v = 0; v < g.length; v++) if (g[v] === 4) { l.x += s.p.array[v * 3]; l.y += s.p.array[v * 3 + 1]; l.z += s.p.array[v * 3 + 2]; n++ } drawUI(cx, t, { elbow: at(e), angle: M.F.angle(), ligament: n ? at(l.divideScalar(n)) : null, i }, shots.get(f)); tex.needsUpdate = true }
    M.S.shoot(M.world, t, FPS, n, hud ? tex : null, CUTS); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf)
  },
  async load(f) { if (f < UI[0] * FPS || f >= UI[1] * FPS) return; track ||= await (await fetch('/ui/track.json')).json().catch(() => ({})); const r = await fetch(`/ui/${f}.jpg`); if (!r.ok) return; for (const [k, v] of shots) if (k < f - 2) { v.img.close(); shots.delete(k) } shots.set(f, { img: await createImageBitmap(await r.blob()), finger: track[f] }) },
  async send(i) { if (jobs.length > 2) await jobs.shift(); jobs.push(fetch('/' + i, { method: 'POST', body: buf.slice() })) },
  async flush() { await Promise.all(jobs.splice(0)) },
  ready: true,
}
