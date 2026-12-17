// Two fighters in one room. Both the film and the interactive page use this.
import * as THREE from 'three'
import { loadFight } from './data.js'
import { loadTex } from './tex.js'
import { Fighter } from './fighter.js'
import { makeWorld } from './world.js'
import { BELTS, setBelt } from './look.js'
import { sr, hash, smooth } from './lib.js'
// the moments of the main clip, in seconds
export const KEY = { start: 0, pull: 2, foot: 3.4, turn: 5, over: 6.2, lock: 7.4, lift: 9.8, end: 11.6, base: 139 / 15 }
export const TAP = [9.85, 10.25, 10.65]
export async function makeFight(stage) {
  const [data, tex] = await Promise.all([loadFight(), loadTex()]), A = new Fighter('A', data, tex), D = new Fighter('D', data, tex), world = makeWorld(); stage.scene.add(A.group, D.group, world.group)
  const a = new THREE.Vector3(), b = new THREE.Vector3(), up = new THREE.Vector3()
  const F = {
    A, D, world, stage,
    // how straight the attacked arm is, 0 to 1, and how hard the elbow is pressed
    angle() { D.joint('upperarm_r', a); D.joint('lowerarm_r', b); D.joint('hand_r', up); return a.clone().sub(b).angleTo(up.clone().sub(b)) * 180 / Math.PI },
    gap() { return D.joint('lowerarm_r', a).distanceTo(A.lm('pubis', b)) },
    knees() { return A.lm('kneein_l', a).distanceTo(A.lm('kneein_r', b)) },
    stress: 0,
    pose(clip, t, { look = 1, time = t, strain } = {}) {
      A.pose(clip, t); D.pose(clip, t); const main = clip === 'main', lift = main ? sr(t, 8.3, 9.7) : 1 - sr(t, 0.2, 0.9), work = main ? Math.max(sr(t, 0.7, 1.3) * (1 - sr(t, 2, 2.6)), sr(t, 3.7, 4.3) * (1 - sr(t, 5, 5.5)), lift) : 0.4
      const blink = (s, v) => { const k = Math.floor(time / 2.7 + s), p = (time / 2.7 + s - k) * 2.7 - hash(k, v) * 1.6; return p > 0 && p < 0.22 ? Math.sin(p / 0.22 * Math.PI) : 0 }, e = strain ?? lift
      A.ex[0] = blink(0.1, 1); A.ex[1] = 0.25 + 0.75 * work; A.ex[2] = 0.15 * work; D.ex[0] = Math.max(blink(0.6, 2), e * 0.35); D.ex[1] = 0.15 + e; D.ex[2] = 0.12 + e * 0.55
      D.joint('head', A.gaze); A.gaze.y += 0.05; A.joint('head', D.gaze); if (main && t > 7) D.gaze.lerp(D.joint('hand_r', a), smooth((t - 7) / 1)); F.stress = lift; A.u.uSweat.value = D.u.uSweat.value = main ? 0.25 + 0.6 * sr(t, 1, 8) : 0.85
    },
    skin() { A.skin(); D.skin(); const p = D.joint('lowerarm_r', a); D.u.uMark.value.set(p.x, p.y, p.z, 0.11) },
    lens(on) { for (const f of [A, D]) f.bones.visible = f.glass.visible = on },
    belt(from, to, k, r, o) { // k mixes the light, r is the front of the dye
      setBelt(from, to, r, o); const L = stage.lights, x = BELTS[from], y = BELTS[to]; L.keyCol.set(x.key).lerp(up1.set(y.key), k); L.rimCol.set(x.rim).lerp(up1.set(y.rim), k); const l = LIGHT.map((v, i) => i), n = j => LIGHT[from][j] + (LIGHT[to][j] - LIGHT[from][j]) * k; L.key = n(0); L.fill = n(1); L.rim = n(2); L.env = n(3); return l
    },
  }
  return F
}
const up1 = new THREE.Color()
// key, fill, rim, environment for each belt
const LIGHT = [[2.6, 0.8, 1.2, 0.55], [3.0, 0.9, 2.4, 0.62], [3.0, 0.9, 2.4, 0.62], [3.0, 0.9, 2.2, 0.62], [3.0, 0.45, 5.0, 0.5]]
