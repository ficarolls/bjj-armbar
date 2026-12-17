// A page for looking at single moments while working: window.look({...})
import * as THREE from 'three'
import { loadFight } from '../src/data.js'
import { loadTex } from '../src/tex.js'
import { Fighter } from '../src/fighter.js'
import { makeWorld } from '../src/world.js'
import { Stage } from '../src/stage.js'
import { setBelt, U, BELTS } from '../src/look.js'
import { Word } from '../src/type3d.js'
const c = document.getElementById('gl'), film = !location.search.includes('live'), S = new Stage(c, { film }), [fight, tex] = await Promise.all([loadFight(), loadTex()])
const A = new Fighter('A', fight, tex), D = new Fighter('D', fight, tex), W = makeWorld(); S.scene.add(A.group, D.group, W.group)
const V = a => new THREE.Vector3(...a)
window.T = { A, D, S, U, THREE }
let word = null
window.look = ({ w = 720, h = 1280, t = 0, clip = 'main', belt = 0, az = 35, el = 12, dist = 4, fov = 24, at = [0.1, 0.45, 0.1], n = 8, lens, ex, stress = 0, aperture = 0.012, text, wy = 0.6, wd = 1.1, fit = 0.8, shift = 0 }) => {
  if (word) S.scene.remove(word.group); word = text ? new Word(text, { cut: 'tall', gap: 0.03 }) : null; if (word) S.scene.add(word.group)
  S.size(w, h); setBelt(belt, belt, 99); const B = BELTS[belt]; S.lights.keyCol.set(B.key); S.lights.rimCol.set(B.rim)
  const pose = () => {
    for (const f of [A, D]) { f.bones.visible = f.glass.visible = !!lens; f.pose(clip, t); if (ex) f.ex = ex[f.id] || f.ex; f.u.uStress.value = stress } A.gaze.copy(D.joint('head')); D.gaze.copy(A.joint('head')); A.skin(); D.skin()
    const p = typeof at === 'string' ? (at.includes(':') ? T[at[0]].joint(at.slice(2)) : D.joint('lowerarm_r')) : V(at), a = az * Math.PI / 180, e = el * Math.PI / 180; S.cam.fov = fov; S.cam.position.copy(p).add(V([Math.cos(a) * Math.cos(e), Math.sin(e), -Math.sin(a) * Math.cos(e)]).multiplyScalar(dist)); S.cam.lookAt(p); if (word) { const g = word.group, c = Math.cos(a), s = -Math.sin(a); g.position.set(p.x - c * wd - s * shift, wy, p.z - s * wd + c * shift); g.rotation.set(0, Math.atan2(c, s), 0); g.scale.setScalar(fit * 2 * Math.tan(fov * Math.PI / 360) * (dist + wd) * w / h / word.w) }
    D.u.uMark.value.set(...D.joint('lowerarm_r').toArray(), 0.1); U.uLens.value.set(w / 2, h / 2, lens ? lens * h : 0); return { center: p, shadow: 1.6, focus: dist, aperture }
  }
  if (film) S.shoot(pose, 1, 60, n, null); else { const p = pose(); S.live(p.center, p.shadow) }
}
window.ready = true
