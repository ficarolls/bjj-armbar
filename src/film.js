// The film: what happens at every moment. world(t) puts everything in place and returns where the light looks.
import * as THREE from 'three'
import { Stage } from './stage.js'
import { makeFight, KEY } from './fight.js'
import { Word } from './type3d.js'
import { U, weave } from './look.js'
import { clamp, lerp, smooth, smoother, sr, ramp, out, back, into, curve, track, spring, hash } from './lib.js'
import { B, q, CUT, TAPS, TAPS2, TAP3, VOICE } from './plan.js'
const V = (x, y, z) => new THREE.Vector3(x, y, z), D2R = Math.PI / 180
const say = (id, s) => VOICE[id] + s

// film time -> time inside a clip of motion: [film, clip]
const MOVE = [
  [0, 9.62], [TAPS[0], 9.85], [TAPS[1], 10.25], [TAPS[2], 10.65], [2.2, 10.95], [CUT.title, 11.35], [6.0, 11.2], [CUT.white - 0.12, 0.02],
]
const keys = (t, k) => { const c = [...k]; return curve(c, t)[0] }
function motion(t) {
  if (t < CUT.title) return ['main', keys(t, MOVE.slice(0, 6))]
  if (t < CUT.white) return ['main', lerp(11.2, 0, smoother((t - 5.6) / (CUT.white - 5.75)))] // everything runs back to the start
  if (t < CUT.blue) return ['main', track([[CUT.white, 0], [say('white', 4.15), 0.5], [say('white', 4.95), 1.75], [CUT.blue, 2.05]], t)[0]]
  if (t < CUT.purple) return ['main', track([[CUT.blue, 1.95], [CUT.wrist - 0.3, 2.1], [CUT.elbow - 0.35, 2.45], [CUT.elbow + 0.45, 2.95], [CUT.chest + 0.2, 3.05], [CUT.purple, 3.3]], t)[0]]
  if (t < CUT.brown) return ['main', track([[CUT.purple, 3.05], [CUT.hip + 0.5, 3.42], [CUT.turn, 3.5], [CUT.turn + 1.35, 4.8], [CUT.back, 4.85], [CUT.brown, 5.05]], t)[0]]
  if (t < CUT.black) return ['main', track([[CUT.brown, 4.95], [say('brown', 1.05), 5.2], [say('brown', 2.0), 6.2], [say('brown', 2.6), 6.75], [CUT.squeeze, 7.2], [CUT.squeeze + 0.7, 7.9], [CUT.black, 8.1]], t)[0]]
  if (t < CUT.xray) return ['main', track([[CUT.black, 8.0], [CUT.lift + 0.35, 8.25], [CUT.lift + 1.15, 9.75], [CUT.xray, 9.8]], t, x => smooth(x))[0]]
  if (t < CUT.lig) { const p = t - CUT.xray; return ['main', track([[0, 9.7], [0.8, 8.35], [1.25, 8.45], [1.95, 9.75], [2.5, 9.0], [2.95, 9.05], [3.6, 9.8], [5.65, 9.82]], p)[0]] }
  if (t < CUT.miss1) return ['main', track([[CUT.lig, 9.72], [TAPS2[0] - 0.35, 9.66], [TAPS2[0], 9.85], [TAPS2[1], 10.25], [TAPS2[2], 10.65], [CUT.miss1, 11]], t, x => x)[0]]
  const miss = (c, n, e) => [n, 1.8 * smooth((t - c - 0.28) / 0.85) * (1 - smoother((t - e + 0.36) / 0.34))]
  if (t < CUT.miss2) return miss(CUT.miss1, 'knees', CUT.miss2); if (t < CUT.miss3) return miss(CUT.miss2, 'hips', CUT.miss3); if (t < CUT.safe) return miss(CUT.miss3, 'thumb', CUT.safe)
  if (t < CUT.demo) return ['main', track([[CUT.safe, 8.1], [TAP3 - 0.15, 9.68], [TAP3, 9.85], [TAP3 + 0.4, 10.25], [TAP3 + 0.62, 10.4], [TAP3 + 1.3, 8.2], [CUT.demo, 7.9]], t)[0]]
  return ['main', track([[CUT.demo, 9.6], [CUT.end, 9.6], [CUT.end + 1.2, 9.72], [q(155), 9.8]], t)[0]]
}

// the colour of the world: [time, belt, speed of the dye], every change starts at a point
const DYE = [[-9, 4], [q(12), 0, 5], [q(12.75), 1, 5], [q(13.5), 2, 5], [q(14.25), 3, 5], [q(15), 4, 5], [CUT.white - 0.35, 0, 1.7], [CUT.blue - 0.12, 1, 1.15], [CUT.purple - 0.12, 2, 1.15], [CUT.brown - 0.12, 3, 1.15], [CUT.black - 0.12, 4, 1.15], [CUT.miss1 - 0.05, 0, 2.2], [CUT.safe - 0.05, 4, 2.2], [CUT.demo, 2, 9], [CUT.end + 0.3, 4, 1.3]]

// shots: rows of [seconds after the start of the shot, azimuth, elevation, distance, target x, y, z, lens]
const SHOTS = [
  [0, [[0, 47, 8, 1.2, 'tap', 0.12, 0, 30], [1.45, 41, 8, 1.28, 'tap', 0.12, 0, 30], [2.4, 34, 13, 2.8, 0.14, 0.50, 0.02, 29], [4.7, 24, 14, 3.7, 0.14, 0.64, 0.04, 29]]],
  [CUT.title, [[0, 40, 8, 4.1, 0.12, 0.78, 0.05, 31], [1.3, 24, 9, 4.0, 0.12, 0.80, 0.05, 31], [2.4, -60, 13, 4.1, 0.15, 0.74, 0.05, 31], [3.28, -318, 11, 4.0, 0.15, 0.72, 0.05, 31]]],
  [CUT.white, [[0, 42, 9, 3.7, 0.14, 0.66, 0.06, 31], [2.8, 26, 8, 3.35, 0.14, 0.68, 0.06, 31]]],
  [CUT.ankles, [[0, 212, 16, 1.5, 'ankles', 0, 0, 28], [1.45, 230, 20, 1.25, 'ankles', 0, 0, 28]]],
  [CUT.pull, [[0, 10, 6, 3.35, 0.16, 0.66, 0.05, 30], [0.7, 14, 6, 3.3, 0.16, 0.64, 0.05, 30], [1.9, 26, 9, 2.9, 0.2, 0.52, 0.05, 30]]],
  [CUT.blue, [[0, -48, 12, 3.5, 0.18, 0.62, 0.04, 30], [2.4, -38, 14, 3.1, 0.2, 0.60, 0.04, 30]]],
  [CUT.wrist, [[0, -72, 36, 0.92, 'hold', -0.02, 0, 26], [1.5, -58, 30, 0.80, 'hold', -0.02, 0, 26]]],
  [CUT.elbow, [[0, -104, 20, 1.10, 'cup', 0, 0, 26], [1.0, -92, 22, 0.90, 'cup', 0, 0, 26]]],
  [CUT.chest, [[0, -30, 22, 2.5, 0.26, 0.42, 0.04, 30], [1.5, -18, 24, 2.15, 0.28, 0.40, 0.04, 30]]],
  [CUT.purple, [[0, -96, 11, 3.3, 0.14, 0.66, 0.1, 30], [1.0, -88, 11, 3.05, 0.14, 0.64, 0.1, 30]]],
  [CUT.hip, [[0, -112, 12, 1.35, 'sole', 0.04, 0, 27], [1.0, -100, 12, 1.12, 'sole', 0.04, 0, 27]]],
  [CUT.turn, [[0, 62, 62, 4.1, 0.2, 0.2, 0.22, 30], [0.4, 60, 74, 4.3, 0.24, 0.2, 0.26, 30], [1.6, 24, 80, 4.35, 0.56, 0.2, 0.22, 30], [2.35, 20, 78, 4.2, 0.56, 0.2, 0.20, 30]]],
  [CUT.back, [[0, 228, 26, 2.7, 0.02, 0.5, 0.02, 29], [1.9, 252, 30, 2.1, 0.02, 0.5, 0.02, 29]]],
  [CUT.brown, [[0, 54, 8, 3.6, 0.14, 0.72, 0.06, 31], [1.1, 46, 7, 3.4, 0.14, 0.78, 0.06, 31], [2.8, 12, 10, 3.2, 0.14, 0.70, 0.06, 31]]],
  [CUT.squeeze, [[0, 8, 14, 2.1, 0.12, 0.50, 0.05, 29], [2.85, -14, 17, 1.75, 0.12, 0.48, 0.05, 29]]],
  [CUT.black, [[0, -40, 20, 3.5, 0.14, 0.56, 0.05, 30], [1, -44, 21, 3.1, 0.14, 0.54, 0.05, 30]]],
  [CUT.thumb, [[0, 0, 0, 0, 'pov', 0, 0, 66], [1.7, 0, 0, 0, 'pov', 0, 0, 56]]],
  [CUT.seat, [[0, -14, 52, 1.4, 'elbow', 0, 0, 27], [1.7, -24, 56, 1.2, 'elbow', 0, 0, 27]]],
  [CUT.lift, [[0, -30, 4, 3.5, 0.16, 0.62, 0.04, 30], [0.45, -29, 4, 3.45, 0.16, 0.62, 0.04, 30], [1.2, -24, 7, 3.0, 0.16, 0.62, 0.04, 30], [2.4, -20, 8, 2.85, 0.16, 0.62, 0.04, 30]]],
  [CUT.xray, [[0, -24, 8, 2.9, 0.18, 0.50, 0.04, 30], [1.6, -44, 10, 2.55, 0.2, 0.42, 0.06, 30], [5.63, -80, 13, 2.25, 0.2, 0.40, 0.1, 30]]],
  [CUT.lig, [[0, -82, 14, 1.8, 0.2, 0.40, 0.06, 28], [1.2, -98, 20, 0.66, 'elbow', 0, 0, 26], [2.0, -104, 22, 0.60, 'elbow', 0, 0, 26], [2.75, -66, 18, 2.5, 0.16, 0.46, 0.04, 29], [3.75, -56, 16, 2.6, 0.16, 0.48, 0.04, 29]]],
  [CUT.miss1, [[0, -20, 12, 3.0, 0.14, 0.60, 0.05, 30], [2.4, -6, 14, 2.8, 0.14, 0.60, 0.05, 30]]],
  [CUT.miss2, [[0, -74, 8, 2.7, 0.14, 0.52, 0.05, 30], [2.4, -60, 10, 2.5, 0.14, 0.50, 0.05, 30]]],
  [CUT.miss3, [[0, -50, 18, 2.75, 0.20, 0.58, 0.05, 29], [2.8, -36, 22, 2.45, 0.20, 0.54, 0.05, 29]]],
  [CUT.safe, [[0, 30, 12, 3.5, 0.14, 0.60, 0.05, 30], [3.3, 6, 14, 2.9, 0.14, 0.56, 0.05, 30]]],
  [CUT.demo, [[0, 10, 12, 3.6, 0.14, 0.6, 0.05, 30], [8, 10, 12, 3.6, 0.14, 0.6, 0.05, 30]]],
  [CUT.end, [[0, 60, 14, 4.8, 0.14, 0.72, 0.05, 31], [1.5, 30, 9, 4.1, 0.14, 0.74, 0.05, 31], [6.2, 12, 8, 3.9, 0.14, 0.74, 0.05, 31]]],
]

export async function makeFilm(canvas) {
  const S = new Stage(canvas, { film: true, shadow: 2048 }), F = await makeFight(S), { A, D } = F, root = S.scene
  // ---- words: each one does what it says
  const add = (t, o) => { const w = new Word(t, o); root.add(w.group); return w }
  const W = { tap: add('TAP', { cut: 'tall', color: '#e01d12', thread: '#ffd9c8' }), armbar: add('ARMBAR', { cut: 'tall', gap: 0.03 }), armbar2: add('ARMBAR', { cut: 'tall', gap: 0.03 }), pull: add('PULL', { cut: 'tall', gap: 0.03,  color: '#16130f', thread: '#8f8878' }), trap: add('TRAP', { cut: 'tall', gap: 0.03 }), turn: add('TURN', { cut: 'tall', gap: 0.03 }), over: add('OVER', { cut: 'tall', gap: 0.03 }), lift: add('LIFT', { cut: 'tall', gap: 0.03,  color: '#e01d12', thread: '#ffd9c8' }), no1: add('OPEN', { cut: 'tall', gap: 0.03,  color: '#e01d12', thread: '#ffd9c8' }), no2: add('LOW', { cut: 'tall', gap: 0.03,  color: '#e01d12', thread: '#ffd9c8' }), no3: add('BENT', { cut: 'tall', gap: 0.03,  color: '#e01d12', thread: '#ffd9c8' }), slow: add('SLOW', { cut: 'tall', gap: 0.03 }) }
  // stands a word behind the fighters, facing the camera
  // fit: share of the frame width, or h: the height in meters
  const stand = (w, { az, y = 0, dist = 1.1, fit = 0.8, h }) => {
    const a = az * D2R, c = Math.cos(a), s = -Math.sin(a), g = w.group; g.position.set(0.14 - c * dist, y, 0.05 - s * dist); g.rotation.set(0, Math.atan2(c, s), 0)
    g.scale.setScalar(h || fit * 2 * Math.tan(S.cam.fov * D2R / 2) * (cam0.dist + dist) * S.cam.aspect / w.w)
  }
  // ---- arrows of force for the X-ray, the arc of the turn, the cross of a mistake
  const glow = (c, k = 'arrow') => weave(new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(2.4), transparent: true }), { key: k })
  const shape = new THREE.Shape([[-0.05, 0], [0.05, 0], [0.05, 0.55], [0.13, 0.55], [0, 0.8], [-0.13, 0.55], [-0.05, 0.55]].map(p => new THREE.Vector2(...p))), ag = new THREE.ExtrudeGeometry(shape, { depth: 0.03, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3 }); ag.translate(0, 0, -0.015)
  const up = new THREE.Mesh(ag, glow('#ff3a1c')), down = new THREE.Mesh(ag, glow('#37c8ff')), down2 = new THREE.Mesh(ag, glow('#37c8ff')); root.add(up, down, down2)
  const arcG = new THREE.BufferGeometry(), arcN = 64, arcP = new Float32Array((arcN + 1) * 2 * 3), arcI = []; for (let i = 0; i < arcN; i++) arcI.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); arcG.setAttribute('position', new THREE.BufferAttribute(arcP, 3)); arcG.setIndex(arcI); const arc = new THREE.Mesh(arcG, new THREE.MeshBasicMaterial({ color: new THREE.Color('#f4f0e6').multiplyScalar(1.1), side: THREE.DoubleSide, depthWrite: false, transparent: true })); arc.frustumCulled = false; root.add(arc)
  const setArc = (cx, cz, r, a0, a1, w) => { for (let i = 0; i <= arcN; i++) { const a = lerp(a0, a1, i / arcN); for (let k = 0; k < 2; k++) { const R = r + (k - 0.5) * w; arcP.set([cx + Math.cos(a) * R, 0.004, cz + Math.sin(a) * R], (i * 2 + k) * 3) } } arcG.attributes.position.needsUpdate = true }
  for (const m of [up, down, down2, arc]) m.renderOrder = 8
  const cam0 = { dist: 3.5 }, el = V(), p1 = V(), p2 = V(), pos = V(), look = V(), center = V(), dyeO = V(0.2, 0.3, 0.05)
  let turn0 = null; const headAngle = c => { A.pose('main', c); A.joint('pelvis', p1); A.joint('head', p2); const a = Math.atan2(p2.z - p1.z, p2.x - p1.x); A.pose('main', motionNow); A.joint('pelvis', p1); return a }; let motionNow = 0
  const bump = (t, t0, d = 0.5, f = 9) => t < t0 ? 0 : Math.exp(-(t - t0) / d * 5) * Math.sin((t - t0) * f * Math.PI * 2)

  const spot = (k, o) => k === 'pov' ? o.set(0, 0, 0) : k === 'elbow' ? o.copy(el) : k === 'grip' ? D.joint('hand_r', o).lerp(p1.copy(el), 0.25) : k === 'hold' ? A.lm('palm_r', o) : k === 'cup' ? A.lm('palm_l', o).lerp(p1.copy(el), 0.5) : k === 'sole' ? A.lm('sole_l', o) : k === 'tap' ? D.lm('palm_l', o) : k === 'ankles' ? A.joint('foot_l', o).lerp(A.joint('foot_r', p1), 0.5) : k === 'seat' ? A.lm('pubis', o).lerp(el, 0.5) : o.set(0, 0, 0)
  function camera(t) {
    let i = SHOTS.length - 1; while (i > 0 && t < SHOTS[i][0] - 1e-6) i--; const [t0, k] = SHOTS[i], rows = k.map(r => { const a = r.slice(); if (typeof a[4] === 'string') { spot(a[4], p2); a[4] = p2.x + a[5] * 0; a[5] = p2.y + a[5]; a[6] = p2.z } return a }), [az, ele, dist, x, y, z, fov] = curve(rows, t - t0), a = az * D2R, e = ele * D2R, c = S.cam
    if (k[0][4] === 'pov') { const u = t - t0; A.at('head', [0, A.J[A.ix.head * 3 + 1] + 0.13, A.J[A.ix.head * 3 + 2] + 0.16], pos); D.joint('hand_r', look).lerp(el, 0.4); pos.lerp(look, -0.16 + 0.12 * smooth(u / 1.7)); pos.y += 0.07; A.hair.visible = false; S.cam.fov = fov; S.cam.position.copy(pos); S.cam.up.set(0, 1, 0); S.cam.lookAt(look); cam0.dist = 0.5; S.lights.dir.set(0.3, 1.15, 0.6); return { az: -90, dist: 0.5 } }
    A.hair.visible = true; look.set(x, y, z); pos.set(Math.cos(a) * Math.cos(e), Math.sin(e), -Math.sin(a) * Math.cos(e)).multiplyScalar(dist).add(look); const n = (s, f) => Math.sin(t * f + s) * 0.6 + Math.sin(t * f * 1.7 + s * 2.3) * 0.4, sh = dist * 0.0035; pos.x += n(1, 1.1) * sh; pos.y += n(2, 0.9) * sh; pos.z += n(3, 1.3) * sh
    // a hit shakes the camera
    let k2 = 0; for (const h of [...TAPS, CUT.title, CUT.lift + 0.95, ...TAPS2, CUT.miss1 + 0.02, CUT.miss2 + 0.02, CUT.miss3 + 0.02, TAP3, CUT.end + 0.1]) k2 += bump(t, h, 0.28, 13); pos.y += k2 * 0.012 * dist / 3; look.y += k2 * 0.006 * dist / 3
    c.fov = fov; c.position.copy(pos); c.up.set(0, 1, 0); c.lookAt(look); c.rotateZ(k2 * 0.006); cam0.dist = dist; const ka = (az + 52) * D2R; S.lights.dir.set(Math.cos(ka), 1.15, -Math.sin(ka)); return { az, dist }
  }
  function words(t, az) {
    for (const w of Object.values(W)) w.show(false)
    // T, A, P: one letter for each slap
    if (t < CUT.title - 0.02) { // close to the lens at first, then it takes its place behind the fighters
      W.tap.show(true); stand(W.tap, { az, y: 0.64, dist: 0.8, fit: 0.74 }); const g = W.tap.group, k = 1 - smoother((t - 1.5) / 0.75); if (k > 0) { const c = S.cam; c.updateMatrixWorld(); p1.set(0, 0.052, -0.72).applyMatrix4(c.matrixWorld); g.position.lerp(p1, k); g.quaternion.slerp(c.quaternion, k); g.scale.setScalar(lerp(g.scale.x, 0.86 * 2 * Math.tan(c.fov * D2R / 2) * 0.72 * c.aspect / W.tap.w, k)) }
      W.tap.each((l, i) => { const u = (t - TAPS[i] + 0.16) / 0.16; l.o.visible = u > 0; l.o.position.z = (1 - clamp(u)) ** 2 * 1.6; l.o.position.y = bump(t, TAPS[i], 0.5, 5) * 0.06; l.o.rotation.x = (1 - clamp(u)) * -0.8; l.u.uHot.value = 0.9 * Math.exp(-Math.max(0, t - TAPS[i]) * 7) }) }
    else if (t < CUT.white) { const u = t - CUT.title; W.armbar.show(true); const a = az; stand(W.armbar, { az: a, y: 0.98, dist: 1.0, fit: 0.88 }); W.armbar.each((l, i, n) => { const s = back(clamp((u - i * 0.045) / 0.34), 2.2); l.o.scale.set(1, Math.max(0.001, s), 1); l.o.position.y = Math.max(0, bump(t, CUT.title + i * 0.045 + 0.3, 0.6, 4)) * 0.05; const c = q(12) + i * 0 - t; l.box.rotation.x = 0; l.u.uBend.value = 0.25 * bump(t, q(12 + Math.floor(clamp((t - q(12)) / q(0.75), 0, 4)) * 0.75), 0.5, 3); if (c > 99) l.o.visible = false; const e = into((t - CUT.white + 0.42 + i * 0.02) / 0.34, 2); l.o.position.y += e * 3.2 }) }
    else if (t < CUT.blue) { // PULL: dragged down with his head
      W.pull.show(t < CUT.ankles || t >= CUT.pull); const a = t < CUT.ankles ? 34 : 18; stand(W.pull, { az, y: 0.94, dist: 0.9 }); const d = say('white', 4.3)
      W.pull.each((l, i) => { const u = t - say('white', 0.95) - i * 0.06, s = back(u / 0.36); l.o.visible = u > 0; l.o.scale.setScalar(Math.max(0.001, s)); const g = smoother((t - d - i * 0.035) / 0.5), r = bump(t, d + 0.45 + i * 0.035, 0.6, 4); l.o.scale.y *= 1 + 0.55 * Math.sin(clamp((t - d - i * 0.035) / 0.5) * Math.PI); l.o.position.y -= g * 0.56 + r * 0.04; l.u.uBend.value = 0.7 * Math.sin(clamp((t - d) / 0.6) * Math.PI) })
    } else if (t < CUT.purple) { // TRAP: two jaws close
      W.trap.show(t < CUT.wrist || t >= CUT.chest); stand(W.trap, { az, y: t < CUT.wrist ? 0.86 : 0.30, dist: t < CUT.wrist ? 0.9 : 1.3 }); const c = say('blue', 1.1)
      W.trap.each((l, i) => { const side = i < 2 ? -1 : 1, u = clamp((t - c) / 0.34), o = 1 - into(u, 3); l.o.position.x = side * o * 2.4; const hit = bump(t, c + 0.34, 0.6, 4); l.o.position.x += side * hit * 0.05; l.o.scale.x = 1 - 0.12 * Math.max(0, -hit); l.o.rotation.z = -side * o * 0.5; if (t >= CUT.chest) { const k = smooth((t - say('blue', 4.65)) / 0.3); l.o.position.x -= side * k * 0.07 * (i === 0 || i === 3 ? 1.6 : 0.6) } })
    } else if (t < CUT.brown) { // TURN: lies on the mat and turns with him
      if (t < CUT.hip) { W.turn.show(true); stand(W.turn, { az, y: 0.84, dist: 0.9 }); W.turn.each((l, i) => { const u = (t - say('purple', 0.15) - i * 0.07) / 0.4; l.o.visible = u > 0; l.o.rotation.y = (1 - back(u, 1.4)) * -2.2 }) }
      else if (t >= CUT.turn && t < CUT.back) { W.turn.show(true); const u = smoother((t - CUT.turn - 0.12) / 1.25), a = lerp(-95, -5, u) * D2R, g = W.turn.group; g.scale.setScalar(0.40); g.rotation.set(-Math.PI / 2, 0, -a - Math.PI / 2 + Math.PI); g.position.set(0.12 + Math.cos(a) * 1.0, 0.05, 0.1 + Math.sin(a) * 1.0); W.turn.each(l => { l.o.visible = true }) }
    } else if (t < CUT.black) { // OVER: every letter takes the same road as the leg
      W.over.show(t < CUT.squeeze); stand(W.over, { az, y: 1.02, dist: 0.95 }); const c = say('brown', 1.55)
      W.over.each((l, i) => { const u = smoother((t - c - i * 0.09) / 0.75), a = (1 - u) * Math.PI; l.o.visible = u > 0.001; l.o.position.x = (Math.cos(Math.PI - a) - 1) * 0 + (1 - u) * 2.1; l.o.position.y = Math.sin(u * Math.PI) * 0.62; l.o.rotation.z = -(1 - u) * 3.6; l.o.position.y -= bump(t, c + 0.75 + i * 0.09, 0.5, 4) * 0.04 })
    } else if (t < CUT.xray) { // LIFT: lies flat, stands up with the hips
      W.lift.show(t >= CUT.lift || t < CUT.thumb); stand(W.lift, { az, y: 0.70, dist: 1.0, fit: 0.74 }); const c = CUT.lift + 0.42
      W.lift.each((l, i) => { if (t < CUT.thumb) { l.o.visible = false; return } const u = clamp((t - c - i * 0.05) / 0.55), s = u < 1 ? smoother(u) : 1; l.o.visible = t > CUT.lift + 0.1; l.o.rotation.x = (1 - s) * -1.5; l.o.position.y = (1 - s) * -1.05 + bump(t, c + 0.5 + i * 0.05, 0.6, 3.5) * 0.05; l.u.uBend.value = Math.sin(u * Math.PI) * -0.9; l.u.uHot.value = 0.5 * sr(t, c + 0.3, c + 0.6) * (1 - sr(t, c + 0.6, c + 1.5)) })
    } else if (t >= CUT.miss1 && t < CUT.safe) {
      const [w, c, a, e, y] = t < CUT.miss2 ? [W.no1, CUT.miss1, -12, CUT.miss2, 1.0] : t < CUT.miss3 ? [W.no2, CUT.miss2, -66, CUT.miss3, 0.86] : [W.no3, CUT.miss3, -44, CUT.safe, 0.70]; w.show(true); stand(w, { az, y, dist: 0.85, fit: w === W.no1 ? 0.64 : 0.78 })
      w.each((l, i, n) => { const u = (t - c - 0.12 - i * 0.04) / 0.3, s = back(u); l.o.visible = u > 0; l.o.scale.setScalar(Math.max(0.001, s)); const k = smooth((t - c - 0.45) / 0.7) * (1 - smooth((t - e + 0.36) / 0.3)); if (w === W.no1) { l.o.position.x = (i - (n - 1) / 2) * 0.16 * k; l.o.rotation.z = (i - (n - 1) / 2) * -0.13 * k } else if (w === W.no2) { l.o.position.y = -0.42 * k; l.o.scale.y *= 1 - 0.25 * k } else { l.u.uBend.value = 1.15 * k; l.o.rotation.y = (i - (n - 1) / 2) * 0.12 * k } })
    } else if (t >= CUT.safe && t < CUT.demo) { W.slow.show(t < TAP3 + 0.35); stand(W.slow, { az, y: 0.92, dist: 0.9 }); W.slow.each((l, i) => { const u = smooth((t - CUT.safe - 0.1 - i * 0.16) / 1.1), x = into((t - TAP3 - 0.05) / 0.3, 2); l.o.visible = u > 0; l.o.position.y = (1 - u) * -0.9 + x * 2.4; l.o.scale.y = 0.4 + 0.6 * u }) }
    else if (t >= CUT.end) { W.armbar2.show(true); stand(W.armbar2, { az, y: 1.02, dist: 1.0, fit: 0.84 }); W.armbar2.each((l, i) => { const u = (t - CUT.end - 0.12 - i * 0.07) / 0.5; l.o.visible = u > 0; l.o.position.y = (1 - clamp(u)) ** 2 * 2.6 + Math.abs(bump(t, CUT.end + 0.55 + i * 0.07, 0.6, 2.6)) * 0.12; l.o.rotation.z = (1 - clamp(u)) * (i % 2 ? 0.7 : -0.7); l.u.uBend.value = 0.5 * bump(t, CUT.end + 0.6 + i * 0.07, 0.8, 2.4) + 0.03 * Math.sin(t * 1.7 + i * 0.7) }) }
  }
  function world(t) {
    U.uT.value = t; const [clip, c] = motion(t), peek = t >= CUT.seat && t < CUT.lift, x = t >= CUT.xray - 0.05 && t < CUT.miss1; motionNow = c; F.lens(x || peek); F.pose(clip, c, { time: t, strain: t >= CUT.miss1 && t < CUT.safe ? 0.25 : undefined }); F.skin(); D.joint('lowerarm_r', el)
    const { az, dist } = camera(t); words(t, az)
    // colour
    let i = DYE.length - 1; while (i > 0 && t < DYE[i][0]) i--; const d = DYE[i], prev = DYE[Math.max(0, i - 1)][1], u = i ? (t - d[0]) * d[2] : 9; F.belt(prev, d[1], smooth(u), i ? 0.05 + 16 * into(clamp(u), 1.7) * (u < 1 ? 1 : 1) + (u >= 1 ? 60 : 0) : 99, i >= 7 && i <= 10 ? dyeO.copy(el) : dyeO.set(0.2, 0.3, 0.05))
    // the X-ray lens opens from the elbow
    const cam = S.cam; cam.updateMatrixWorld(); cam.updateProjectionMatrix(); p1.copy(el).project(cam); const k = t < CUT.lig ? out((t - CUT.xray) / 1.1, 3) : 1, shut = into((t - CUT.miss1 + 0.4) / 0.4, 2); U.uLens.value.set(lerp((p1.x + 1) / 2, 0.5, k * 0.6) * S.w, lerp((p1.y + 1) / 2, 0.5, k * 0.6) * S.h, x ? S.h * lerp(0.02, 0.72, k) * (1 - shut) : 0); if (peek) { const o = back((t - CUT.seat - 0.12) / 0.45, 1.4) * (1 - into((t - CUT.lift + 0.25) / 0.25, 2)); U.uLens.value.set((p1.x + 1) / 2 * S.w, (p1.y + 1) / 2 * S.h, Math.max(0, S.h * 0.185 * o)) }
    // stress of the elbow
    const st = t >= CUT.xray && t < CUT.miss1 ? sr(c, 8.6, 9.75) * (0.75 + 0.25 * Math.sin(t * 9)) : t >= CUT.lift && t < CUT.xray ? sr(c, 8.8, 9.75) : t < CUT.title ? 0.8 * (1 - sr(t, 2, 3)) : t > CUT.safe && t < CUT.demo ? sr(c, 8.9, 9.75) : 0; D.u.uStress.value = st; A.u.uStress.value = 0
    // arrows: hips up, hands down
    const face = (m, p, dir, s, o) => { m.visible = o > 0.001; if (!m.visible) return; m.position.copy(p); m.scale.setScalar(s); p2.copy(cam.position).sub(p); m.up.set(0, 1, 0); const y = dir, z = p2.sub(y.clone().multiplyScalar(p2.dot(y))).normalize(), xx = new THREE.Vector3().crossVectors(y, z); m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(xx, y, z)); m.material.opacity = o }
    const Y = V(0, 1, 0), N = V(0, -1, 0), on = (a, b) => sr(t, a, a + 0.25) * (1 - sr(t, b - 0.25, b)), hu = say('xray1', 1.6), hd = say('xray1', 2.7), end = CUT.lig + 0.3; A.joint('pelvis', p1); p1.y -= 0.30 - 0.08 * spring((t - hu) * 1.2, 2, 4); p1.x -= 0.06; face(up, p1, Y, 0.27, x ? on(hu, end) : 0)
    D.joint('hand_r', p1).lerp(el, 0.2); p1.y += 0.34 - 0.07 * spring((t - hd) * 1.2, 2, 4); face(down, p1, N, 0.27, x ? on(hd, end) : 0); D.joint('upperarm_r', p1); p1.y += 0.34 - 0.06 * spring((t - hd - 0.12) * 1.2, 2, 4); face(down2, p1, N, 0.27, 0)
    arc.visible = t >= CUT.turn && t < CUT.back; if (arc.visible) { A.joint('pelvis', p1); A.joint('head', p2); const a1 = Math.atan2(p2.z - p1.z, p2.x - p1.x); if (turn0 === null) turn0 = headAngle(3.42); setArc(p1.x, p1.z, 1.02, turn0, a1, 0.05) }
    const L = S.look; L.flash = 0.55 * Math.exp(-Math.max(0, t - CUT.title) * 9) * (t >= CUT.title ? 1 : 0) + 0.35 * Math.exp(-Math.max(0, t - CUT.end) * 8) * (t >= CUT.end ? 1 : 0); L.exposure = x ? 1.05 : 1; L.bloom = x ? 0.13 : 0.07; L.vig = 0.2
    center.set(0.14, 0.4, 0.05); const focus = cam.position.distanceTo(look); return { center, shadow: 1.9, focus, aperture: t < 1.5 ? 0.0012 : clamp(0.0056 * dist, 0.0012, 0.02) }
  }
  return { S, F, W, world, motion }
}
