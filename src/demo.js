// The interactive lesson: the same fighters and the same mats as in the film, in your hands.
import * as THREE from 'three'
import { Stage } from './stage.js'
import { makeFight, KEY, TAP } from './fight.js'
import { EDGE, STEPS, MISTAKES } from './steps.js'
import { U, BELTS } from './look.js'
import { clamp, lerp, smooth, into } from './lib.js'
import { sfx } from './sfx.js'
import { count } from './count.js'
const { sin, cos, PI, abs, max, min, exp, hypot } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D2R = PI / 180
const $ = s => document.querySelector(s), embed = document.documentElement.classList.contains('embed'), still = matchMedia('(prefers-reduced-motion: reduce)')
const DYE = ['#f4efe4', '#1d4df0', '#8a45f5', '#a5571f', '#1b1b20'], END = 11.1, TOP = 9.75

start().catch(e => { console.error(e); count('no-3d'); document.body.classList.add('dead') })

async function start() {
  const canvas = $('#gl'), coarse = matchMedia('(pointer: coarse)').matches, st = new Stage(canvas, { shadow: coarse ? 1024 : 2048 }), F = await makeFight(st), { A, D } = F
  // t: the moment of the technique. m: the mistake and how far it went. tug: the limb in your hand
  const S = { t: 0.3, to: null, play: false, slow: false, step: 0, point: -1, m: null, k: 0, kTo: 0, xray: false, eyes: false, tug: null, tapped: 0, stress: 0 }
  const cam = { az: 60, el: 14, dist: 5.6, tgt: V(0.14, 0.5, 0.05), azTo: 24, elTo: 11, distTo: 3.5, tgtTo: V(0.14, 0.5, 0.05), zoom: 1, auto: true, vAz: 0, vEl: 0, shake: 0 }
  const belt = { from: 0, to: 0, r: 99, o: V(0.2, 0.3, 0.05) }, lens = { x: 0, y: 0, tx: 0, ty: 0, r: 0 }
  let time = 0, last = performance.now(), scale = min(devicePixelRatio || 1, coarse ? 1.75 : 2), slowFrames = 0

  // ---------------------------------------------------------------- the belt: position 0..5 <-> clip time
  const posOf = t => { let i = 0; while (i < 4 && t >= EDGE[i + 1]) i++; return i + clamp((t - EDGE[i]) / (EDGE[i + 1] - EDGE[i])) }, tOf = p => { const i = min(4, Math.floor(p)); return lerp(EDGE[i], EDGE[i + 1], p - i) }
  const el = { belt: $('#belt'), knot: $('#knot'), title: $('#title'), text: $('#text'), points: $('#points'), wrong: $('#wrong'), marks: $('#marks'), say: $('#say'), hint: $('#hint') }, seg = [...el.belt.querySelectorAll('i')]
  const press = (b, v) => b.setAttribute('aria-pressed', String(v)); let sayT = 0
  const say = (s, d = 2.2) => { el.say.textContent = s; sayT = time + d }
  function words() {
    const s = STEPS[S.step], p = s.points[S.point], m = S.m && S.kTo === 1 ? MISTAKES[S.m] : null; el.title.textContent = m ? m.title : s.title; el.text.textContent = m ? m.text : p ? p.text : s.why
    ;[...el.points.children].forEach((b, i) => press(b, !m && i === S.point)); [...el.marks.children].forEach((b, i) => b.classList.toggle('on', i === S.point)); for (const b of el.wrong.querySelectorAll('button')) press(b, !!m && b.dataset.m === S.m)
  }
  function setStep(i, quiet) {
    if (i === S.step && el.points.children.length) return; const was = S.step; S.step = i; S.point = -1; el.points.replaceChildren(...STEPS[i].points.map((p, k) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = p.name; press(b, false); b.onclick = () => pick(k); return b }))
    el.marks.replaceChildren(...STEPS[i].points.map((p, k) => { const b = document.createElement('button'); b.type = 'button'; b.tabIndex = -1; b.onclick = () => pick(k); return b })); el.wrong.hidden = i !== 4; seg.forEach((s, k) => s.classList.toggle('on', k === i)); words()
    document.documentElement.style.setProperty('--dye', DYE[i]); document.documentElement.style.setProperty('--line', i === 4 ? '#f7f3ea' : 'rgba(16, 16, 19, .62)'); document.documentElement.style.setProperty('--on', i === 0 ? '#101013' : '#f7f3ea'); document.querySelector('meta[name=theme-color]').content = '#' + BELTS[i].mat.getHexString()
    if (!quiet) { belt.from = belt.r < 6 ? belt.to : was; belt.to = i; belt.r = still.matches ? 99 : 0.05; D.joint('hand_r', belt.o); sfx('dye', 0.5); count('belt-' + BELTS[i].id) } else { belt.from = belt.to = i; belt.r = 99 }
    if (cam.auto) view(STEPS[i].view)
  }
  const tall = () => clamp((1.12 - innerWidth / innerHeight) / 0.6), side = () => innerWidth > 760 && innerHeight > 420 ? 1 : 0
  function view([az, e, d], at) { // turn the short way round
    cam.azTo = cam.az + ((az - cam.az + 540) % 360 + 360) % 360 - 180; cam.elTo = e; cam.distTo = d; cam.tgtTo.copy(at || V(0.14, 0.46, 0.05)); cam.zoom = 1; cam.near = !!at; cam.auto = true; if (still.matches) { cam.az = cam.azTo; cam.el = e; cam.dist = d; cam.tgt.copy(cam.tgtTo) }
  }
  // ---------------------------------------------------------------- what the buttons do
  const at = (p, o = V()) => (p.at[0] === 'A' ? A : D).joint(p.at[1], o)
  function go(t, then) { S.play = false; S.to = t; S.then = then || null; back(); if (still.matches) S.t = t }
  function back() { S.kTo = 0; words() }
  function pick(i) {
    const p = STEPS[S.step].points[i]; hint(); if (S.point === i && !S.m) { S.point = -1; words(); view(STEPS[S.step].view); return } eyes(false); S.point = i; back(); go(p.t); words(); sfx('tick', 0.5); count('detail-' + p.name.toLowerCase().replaceAll(' ', '-'))
    const keep = [A, D].map(f => [f.clip, f.frame / f.fps]); A.pose('main', p.t); D.pose('main', p.t); const w = at(p); [A, D].forEach((f, j) => f.pose(...keep[j])); view(p.view, w.lerp(V(0.14, 0.46, 0.05), p.view[2] > 1.9 ? 0.6 : 0.12))
  }
  function wrong(id) { hint(); S.play = false; S.to = null; S.point = -1; eyes(false); if (S.m === id && S.kTo === 1) { back(); view(STEPS[4].view); return } S.m = id; S.k = min(S.k, 0.02); S.kTo = 1; S.t = KEY.base; setStep(4); words(); view(MISTAKES[id].view); sfx('slip', 0.6); count('mistake-' + id) }
  el.wrong.append(Object.assign(document.createElement('div'), {})); for (const id in MISTAKES) { const b = document.createElement('button'); b.type = 'button'; b.dataset.m = id; b.textContent = MISTAKES[id].name; press(b, false); b.onclick = () => wrong(id); el.wrong.lastChild.append(b) }
  function play(v = !S.play) { hint(); S.play = v; S.to = null; document.body.classList.toggle('playing', v); $('#play').setAttribute('aria-label', v ? 'Pause' : 'Play'); if (v) { S.point = -1; back(); if (S.t > END - 0.15) { S.t = 0; setStep(0) } S.tapped = TAP.filter(x => x < S.t).length; if (!S.eyes) view(STEPS[S.step].view); words(); count('play') } }
  function xray(v = !S.xray) { S.xray = v; press($('#xray'), v); sfx(v ? 'lens' : 'tick', 0.5); if (v) { D.joint('lowerarm_r', p0); const q = screen(p0); lens.x = lens.tx = q[0]; lens.y = lens.ty = q[1]; count('x-ray') } hint() }
  function eyes(v = !S.eyes) { if (v === S.eyes) return; S.eyes = v; press($('#eyes'), v); if (v) { count('your-eyes'); S.point = -1; words() } else view(STEPS[S.step].view); hint() }
  const hint = () => document.body.classList.add('moved')
  $('#play').onclick = () => play(); $('#xray').onclick = () => xray(); $('#eyes').onclick = () => eyes(); $('#slow').onclick = () => { S.slow = !S.slow; press($('#slow'), S.slow); count('slow') }
  $('#mute').onclick = () => { sfx.off = !sfx.off; press($('#mute'), sfx.off) }; $('#reset').onclick = () => { eyes(false); S.point = -1; back(); view(STEPS[S.step].view); words() }
  addEventListener('pointerdown', () => sfx.wake(), true); addEventListener('keydown', () => sfx.wake(), true)

  // ---------------------------------------------------------------- the belt as a slider
  const slide = x => { const r = el.belt.getBoundingClientRect(); seek(tOf(clamp((x - r.left) / r.width) * 5)) }, seek = t => { S.play = false; document.body.classList.remove('playing'); $('#play').setAttribute('aria-label', 'Play'); S.to = null; S.t = clamp(t, 0, END); S.m = null; S.k = S.kTo = 0; S.point = -1; S.tapped = TAP.filter(x => x < S.t).length; words(); hint() }
  let sliding = false; el.belt.onpointerdown = e => { sliding = true; el.belt.setPointerCapture(e.pointerId); cam.auto = cam.auto || cam.near; eyesKeep(); slide(e.clientX); sfx('grab', 0.4); count('belt-dragged') }; el.belt.onpointermove = e => { if (sliding) slide(e.clientX) }; el.belt.onpointerup = el.belt.onpointercancel = () => { sliding = false }
  const eyesKeep = () => { if (!S.eyes && cam.auto) view(STEPS[S.step].view) }
  el.belt.onkeydown = e => { const p = posOf(S.t), d = { ArrowRight: 0.1, ArrowUp: 0.1, ArrowLeft: -0.1, ArrowDown: -0.1, PageUp: 1, PageDown: -1 }[e.key]; if (d) seek(tOf(clamp(p + d, 0, 5))); else if (e.key === 'Home') seek(0); else if (e.key === 'End') seek(END); else return; e.preventDefault(); e.stopPropagation() }

  // ---------------------------------------------------------------- hands on the fighters
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), p0 = V(), p1 = V(), p2 = V(), plane = new THREE.Plane(), pts = new Map(); let pinch = 0, act = null
  const screen = v => { const q = p2.copy(v).project(st.cam); return [(q.x + 1) / 2 * innerWidth, (1 - q.y) / 2 * innerHeight, q.z] }
  function touch(x, y) {
    ndc.set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2); ray.setFromCamera(ndc, st.cam); const h = ray.intersectObjects([A.mesh, D.mesh, D.shorts], false)[0]; if (!h) return null; const f = h.object.userData.fighter, v = h.object === f.mesh ? f.vid[h.face.a] : f.nb + h.face.a; let b = 0; for (let k = 1; k < 4; k++) if (f.bw[v * 4 + k] > f.bw[v * 4 + b]) b = k; return { f, bone: f.names[f.bi[v * 4 + b]], p: h.point.clone(), d: h.distance }
  }
  const ARM = s => [['lowerarm_' + s, 0.9], ['ua0_' + s, 0.8], ['clavicle_' + s, 0.15], ['spine_03', 0.07]], LEG = s => [['calf_' + s, 0.85], ['th0_' + s, 0.8]], TRUNK = [['spine_03', 0.35], ['spine_02', 0.35], ['spine_01', 0.35]]
  const kind = b => { const s = b.at(-1); return /^(hand|index|middle|ring|pinky|thumb|fa\d|lowerarm)/.test(b) ? ['arm', s, ARM(s)] : /^(upperarm|ua0|clavicle)/.test(b) ? ['arm', s, ARM(s).slice(1)] : /^(foot|ball|calf)/.test(b) ? ['leg', s, LEG(s)] : /^(thigh|th0)/.test(b) ? ['leg', s, LEG(s).slice(1)] : /^(head|neck)/.test(b) ? ['head', '', [['head', 0.35], ['neck_01', 0.6], ['spine_03', 0.25]]] : ['trunk', '', TRUNK] }
  // how far a limb gives: the tighter the hold, the less it moves
  function slack(f, what, s) { const t = S.t, tight = smooth((t - 1.6) / 1.2), lock = smooth((t - 6.6) / 1); if (f === D && what === 'arm' && s === 'r') return lerp(lerp(0.34, 0.12, tight), 0.035, lock); if (f === D && what === 'head') return lerp(0.22, 0.06, lock); if (f === D && what === 'trunk') return lerp(0.16, 0.05, lock); if (f === A && what === 'leg') return lerp(0.24, 0.16, lock); return 0.3 }
  function grab(h) {
    const [what, s, chain] = kind(h.bone); S.play && play(false); plane.setFromNormalAndCoplanarPoint(st.cam.getWorldDirection(V()).negate(), h.p); S.tug = { f: h.f, bone: h.bone, what, s, chain, local: h.f.rest(h.bone, h.p), from: h.p.clone(), off: V(), vel: V(), held: true, max: slack(h.f, what, s) }
    // at the end, your hands can break or finish the armbar
    const late = S.t > 7.9 || S.m; S.tug.drive = !late ? null : h.f === A && what === 'leg' ? 'knees' : h.f === A && what === 'trunk' ? 'hips' : h.f === D && what === 'arm' && s === 'r' ? 'thumb' : null; S.tug.t0 = S.t; S.tug.k0 = S.m ? S.k : 0; sfx('grab', 0.5); count('pulled-' + (h.f === A ? 'your-' : 'his-') + what)
  }
  function pull(x, y) {
    const g = S.tug; ndc.set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2); ray.setFromCamera(ndc, st.cam); if (!ray.ray.intersectPlane(plane, p0)) return; g.want = p0.clone().sub(g.from); const l = g.want.length()
    if (g.drive) {
      const down = -g.want.y, lift = g.drive === 'hips' && down < 0 && (!S.m || S.k < 0.03); if (lift && l > 0.02) { S.m = null; S.k = S.kTo = 0; S.t = clamp(g.t0 - down * 9, 8.1, TOP); return } if (g.drive === 'thumb' && l < 0.05 && !S.m) return
      const d = { knees: 0.34, hips: 0.22, thumb: 0.26 }[g.drive], k = clamp((g.drive === 'hips' ? down : l - 0.04) / d); if (k > 0.02 || S.m === g.drive) { if (S.m !== g.drive) { S.t = KEY.base; S.m = g.drive; words() } S.k = S.kTo = max(0.001, k) }
    } else g.off.copy(g.want).multiplyScalar(l < 1e-5 ? 0 : g.max * (1 - exp(-l / g.max)) / l)
    if (g.f === D && g.what === 'arm' && g.s === 'r' && l > 0.2 && S.t > 6.6 && S.t < 7.9 && !g.told) { g.told = true; say('He can’t pull it out') }
  }
  function drop() {
    const g = S.tug; if (!g) return; g.held = false; if (g.drive && S.m) { if (S.k > 0.5) { S.kTo = 1; S.point = -1; words(); view(MISTAKES[S.m].view); count('mistake-' + S.m); sfx('slip', 0.6) } else S.kTo = 0; S.tug = null } else if (g.drive) S.tug = null; else if (g.off.length() > 0.03) sfx('snap', 0.5)
  }
  canvas.onpointerdown = e => {
    canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); hint(); if (pts.size === 2) { drop(); act = 'pinch'; const [a, b] = [...pts.values()]; pinch = hypot(a[0] - b[0], a[1] - b[1]); return } if (pts.size > 2) return
    if (S.xray && e.pointerType !== 'mouse' && hypot(e.clientX - lens.x, e.clientY - lens.y) < lens.r) act = 'lens'; else { const h = S.eyes ? null : touch(e.clientX, e.clientY); if (h) { grab(h); act = 'tug' } else act = 'turn' } cam.vAz = cam.vEl = 0; document.body.classList.add('grab')
  }
  let hoverT = 0; canvas.onpointermove = e => {
    if (S.xray && e.pointerType === 'mouse') { lens.tx = e.clientX; lens.ty = e.clientY } const o = pts.get(e.pointerId)
    if (!o) { if (time - hoverT > 0.08) { hoverT = time; document.body.classList.toggle('pull', !S.eyes && !!touch(e.clientX, e.clientY)) } return } const dx = e.clientX - o[0], dy = e.clientY - o[1]; pts.set(e.pointerId, [e.clientX, e.clientY])
    if (act === 'pinch' && pts.size === 2) { const [a, b] = [...pts.values()], d = hypot(a[0] - b[0], a[1] - b[1]); zoom(d / pinch); pinch = d } else if (act === 'lens') { lens.tx += dx; lens.ty += dy } else if (act === 'tug') pull(e.clientX, e.clientY)
    else if (act === 'turn') { if (!S.eyes) cam.auto = false; cam.vAz = -dx * 0.32; cam.vEl = dy * 0.24; turn(cam.vAz, cam.vEl); count('turned') }
  }
  canvas.onpointerup = canvas.onpointercancel = e => { pts.delete(e.pointerId); if (act === 'tug') drop(); if (!pts.size) { act = null; document.body.classList.remove('grab') } else act = 'turn' }
  canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(exp(-e.deltaY * 0.0012)); hint() }, { passive: false })
  const turn = (a, e) => { cam.azTo += a; cam.elTo = clamp(cam.elTo + e, 2, 86); if (act === 'turn') { cam.az += a; cam.el = clamp(cam.el + e, 2, 86) } }, zoom = k => { cam.zoom = clamp(cam.zoom * k, 0.55, 3.4); cam.auto = false }
  canvas.onkeydown = e => { const k = { ArrowLeft: [-9, 0], ArrowRight: [9, 0], ArrowUp: [0, 7], ArrowDown: [0, -7] }[e.key]; if (k) { cam.auto = false; turn(...k) } else if (e.key === '+' || e.key === '=') zoom(1.15); else if (e.key === '-') zoom(1 / 1.15); else if (e.key === ' ') play(); else return; e.preventDefault(); hint() }
  addEventListener('keydown', e => { if (e.key === 'Escape') { if (S.xray) xray(false); eyes(false); S.point = -1; back(); view(STEPS[S.step].view); words() } })

  // ---------------------------------------------------------------- one moment
  const q0 = new THREE.Quaternion(), FULL = { w: 0, h: 0 }, chA = ['l', 'r'].map(ARM)
  function tick(dt) {
    time += dt; U.uT.value = time; if (sayT && time > sayT) { el.say.textContent = ''; sayT = 0 }
    if (S.play) { // slower where it matters
      const was = S.t, sp = (S.slow ? 0.35 : 1) * (S.t < 8 ? 0.82 : S.t < 9.8 ? 0.6 : 0.85); S.t += dt * sp; while (S.tapped < 3 && S.t >= TAP[S.tapped]) { S.tapped++; sfx('tap', 0.9); cam.shake = still.matches ? 0 : 1; navigator.vibrate?.(18); if (S.tapped === 1) { say('He taps. Let go.', 2.6); count('tapped') } } if (S.t >= END) { S.t = END; play(false); S.point = -1 } if (was < 8.2 && S.t >= 8.2) sfx('stretch', 0.35)
    } else if (S.to !== null) { const d = S.to - S.t; S.t += clamp(d, -1, 1) * min(1, dt * 5) + Math.sign(d) * min(abs(d), dt * 0.5); if (abs(S.to - S.t) < 0.01) { S.t = S.to; S.to = null } }
    if (S.m && !(S.tug?.held)) { const d = S.kTo - S.k; S.k += Math.sign(d) * min(abs(d), dt * (S.kTo ? 0.9 : 2.4) * (S.slow ? 0.4 : 1)); if (S.kTo === 0 && S.k <= 0) { S.m = null; S.k = 0; words() } }
    let i = 0; while (i < 4 && S.t >= EDGE[i + 1] - 1e-4 && !(S.point >= 0 && i >= S.step)) i++; if (S.point < 0 || S.to === null && i !== S.step && S.point < 0) setStep(i)
    // ---- bodies
    const sway = still.matches || S.play ? 0 : 0.018 * sin(time * 1.5), clip = S.m && S.k > 0 ? S.m : 'main', ct = clip === 'main' ? clamp(S.t + sway, 0, 11.6) : 1.8 * smooth(S.k); F.pose(clip, ct, { time }); hands(dt)
    S.stress = lerp(S.stress, clip === 'main' ? F.stress : max(0, 1 - S.k * 3), min(1, dt * 12)); D.u.uStress.value = S.stress * (S.xray ? 1 : 0.55); F.lens(S.xray && lens.r > 1); F.skin()
    // ---- colour
    if (belt.r < 90) { belt.r += dt * (1.2 + belt.r * 4.2); if (belt.r > 26) { belt.r = 99; belt.from = belt.to } } F.belt(belt.from, belt.to, belt.r > 90 ? 1 : smooth(belt.r / 5), belt.r, belt.o)
    look(dt); const p = posOf(S.t), r = el.belt.clientWidth; el.knot.style.transform = `translateX(${(p / 5 * r).toFixed(1)}px)`; const v = Math.round(p * 20); if (+el.belt.getAttribute('aria-valuenow') !== v) { el.belt.setAttribute('aria-valuenow', v); el.belt.setAttribute('aria-valuetext', `${BELTS[S.step].name}: ${STEPS[S.step].title}`) }
    lens.r += ((S.xray ? min(innerWidth, innerHeight) * (embed ? 0.26 : coarse ? 0.24 : 0.21) : 0) - lens.r) * min(1, dt * 10); if (lens.r < 1) lens.r = S.xray ? 1.1 : 0; lens.x += (lens.tx - lens.x) * min(1, dt * 16); lens.y += (lens.ty - lens.y) * min(1, dt * 16); const k = st.w / innerWidth; U.uLens.value.set(lens.x * k, st.h - lens.y * k, lens.r * k); st.look.bloom = S.xray ? 0.1 : 0.07
  }
  // the pulled limb, and the hands that hold on to it
  const rel = { r: null, l: null }
  function hands(dt) {
    const g = S.tug; A.free(); D.free(); if (!g) return
    if (!g.held) { g.vel.addScaledVector(g.off, -170 * dt).multiplyScalar(exp(-9 * dt)); g.off.addScaledVector(g.vel, dt); if (g.off.length() < 0.0015 && g.vel.length() < 0.02) { S.tug = null; return } } if (g.drive) return
    // what each hand of the attacker holds at this moment; mistakes keep the grip of the finish
    const t = clipMain() ? S.t : 9, hold = { r: t < 0.9 ? 'fa2_l' : t > 1.5 ? 'fa2_r' : null, l: t < 0.7 || t > 2.8 && t < 6.6 ? 'upperarm_r' : t > 7 ? 'fa2_r' : null }; for (const s of ['r', 'l']) rel[s] = hold[s] ? { b: hold[s], v: D.rest(hold[s], A.joint('hand_' + s)) } : null
    solid(g); if (g.f === D && g.what !== 'leg') for (const s of ['r', 'l']) if (rel[s]) A.reach(chA[s === 'l' ? 0 : 1], 'hand_' + s, jointRest(A, 'hand_' + s), D.at(rel[s].b, rel[s].v, p1).clone(), 4)
    if (g.f === A && g.what === 'arm' && rel[g.s]) { const q = rel[g.s].b.at(-1); D.joint('hand_' + q, p1); D.reach(ARM(q), 'hand_' + q, jointRest(D, 'hand_' + q), p1.clone().addScaledVector(g.real || g.off, 0.7), 4) }
  }
  // a pulled limb is solid: it slides along the bodies and the mat and does not go through them
  function solid(g) {
    const f = g.f, o = f === A ? D : A, mine = g.moves ||= f.below(g.chain.at(-1)[0]), R = f.g('ball.r'), Ro = o.g('ball.r'), me0 = f.balls(), other = o.balls(), home = f.at(g.bone, g.local, V()), off = g.off.clone(), me = new Float32Array(me0.length), push = V(), n = V()
    const hit = () => { let deep = 0; push.set(0, 0, 0); for (let i = 0; i < R.length; i++) { if (!mine[i]) continue; const x = me[i * 3], y = me[i * 3 + 1], z = me[i * 3 + 2], low = R[i] - y - max(0, R[i] - me0[i * 3 + 1]) - 0.004; if (low > 0) { push.y = max(push.y, low); deep = max(deep, low) }
        for (const [C, C0, S, own] of [[other, other, Ro, false], [me, me0, R, true]]) for (let j = 0; j < S.length; j++) { if (own && mine[j]) continue; const r = R[i] + S[j], dx = x - C[j * 3], dy = y - C[j * 3 + 1], dz = z - C[j * 3 + 2], d2 = dx * dx + dy * dy + dz * dz; if (d2 >= r * r) continue; const d = Math.sqrt(d2) || 1e-5, bx = me0[i * 3] - C0[j * 3], by = me0[i * 3 + 1] - C0[j * 3 + 1], bz = me0[i * 3 + 2] - C0[j * 3 + 2], b = r - Math.sqrt(bx * bx + by * by + bz * bz); if (own && b > -0.03) continue; const v = r - d - max(0, b) - 0.004; if (v > 0) { n.set(dx / d, dy / d, dz / d); const al = push.dot(n); if (al < v) push.addScaledVector(n, v - al); deep = max(deep, v) } } } return deep }
    let good = 0; for (let k = 0; k < 6; k++) { f.free(); f.reach(g.chain, g.bone, g.local, p0.copy(home).add(off), 5); f.balls(me); if (hit() < 0.006) { good = 1; break } off.addScaledVector(push, 1.15) }
    for (let k = 0; k < 6 && !good; k++) { off.multiplyScalar(0.62); f.free(); f.reach(g.chain, g.bone, g.local, p0.copy(home).add(off), 5); f.balls(me); good = hit() < 0.008 } if (!good) f.free(); g.real = off
  }
  const clipMain = () => !(S.m && S.k > 0), jointRest = (f, k) => { const i = f.ix[k] * 3; return [f.J[i], f.J[i + 1], f.J[i + 2]] }
  function look(dt) {
    const c = st.cam, tl = tall(), e = 1 - exp(-dt * 4.2); if (act !== 'turn') { if (!S.eyes && (abs(cam.vAz) > 0.01 || abs(cam.vEl) > 0.01)) { turn(cam.vAz, cam.vEl); cam.vAz *= exp(-dt * 5); cam.vEl *= exp(-dt * 5) } cam.az += (cam.azTo - cam.az) * (cam.auto ? e : min(1, dt * 14)); cam.el += (cam.elTo - cam.el) * (cam.auto ? e : min(1, dt * 14)) }
    cam.tgt.lerp(cam.tgtTo, e); cam.dist += (cam.distTo / cam.zoom - cam.dist) * min(1, dt * (cam.auto ? 4.2 : 12)); cam.shake *= exp(-dt * 9); const sh = cam.shake * sin(time * 70) * 0.012
    if (S.eyes) { // from the eyes of the one who attacks
      const h = A.at('head', [0, A.J[A.ix.head * 3 + 1] + 0.1, A.J[A.ix.head * 3 + 2] + 0.12], p0), to = D.joint('lowerarm_r', p1).lerp(D.joint('head', p2), 0.45); eye.p.lerp(h, eye.on ? min(1, dt * 12) : 1); eye.t.lerp(to, eye.on ? min(1, dt * 7) : 1); eye.on = true; c.fov = 78 + 14 * tl; c.near = 0.03; c.position.copy(eye.p); c.position.y += sh; c.up.set(0, 1, 0); c.lookAt(eye.t); A.hair.visible = false; for (const s of A.eyes) s.o.visible = false; A.gaze.copy(eye.t)
    } else {
      eye.on = false; A.hair.visible = true; for (const s of A.eyes) s.o.visible = true; const a = cam.az * D2R, l = cam.el * D2R, d = cam.dist * lerp(1.02, 1.42, tl); c.fov = 29; c.near = 0.05; c.position.set(cos(a) * cos(l), sin(l), -sin(a) * cos(l)).multiplyScalar(d).add(cam.tgt); c.position.y = max(0.06, c.position.y) + sh; c.up.set(0, 1, 0); c.lookAt(cam.tgt)
      // leave room for the card and the belt
      const X = side() ? -min(0.15, 200 / innerWidth) : 0, Y = side() ? 0.045 : embed ? 0.10 : 0.13; c.setViewOffset(st.w, st.h, X * st.w, Y * st.h, st.w, st.h)
    }
    if (S.eyes) c.clearViewOffset(); c.updateProjectionMatrix(); c.updateMatrixWorld(); const ka = (cam.az + 52) * D2R; st.lights.dir.set(cos(ka), 1.15, -sin(ka))
    const show = !S.eyes && !S.play && !S.tug && !S.m; [...el.marks.children].forEach((b, i) => { const pt = STEPS[S.step].points[i], q = screen(at(pt, p0)); b.style.transform = `translate(${q[0].toFixed(1)}px, ${q[1].toFixed(1)}px)`; b.classList.toggle('off', !show || q[2] > 1 || q[1] < 70) })
  }
  const eye = { p: V(), t: V(), on: false }
  function size() { const w = innerWidth, h = innerHeight, k = min(scale, Math.sqrt(3.4e6 / (w * h))); st.size(Math.round(w * k), Math.round(h * k)) }
  function frame(now) {
    const dt = min(0.05, (now - last) / 1000); last = now; if (demo.hold || document.hidden) return; size(); tick(dt); st.live(V(0.14, 0.4, 0.05), 1.7)
    // a slow computer gets fewer pixels
    if (dt > 0.034) { if (++slowFrames > 25 && scale > 0.7) { scale *= 0.82; slowFrames = 0 } } else slowFrames = max(0, slowFrames - 0.5)
  }
  const demo = window.demo = { S, cam, lens, F, st, view, pick, play, wrong, xray, eyes, seek, touch, screen, tick, sfx, hold: false, draw() { size(); st.live(V(0.14, 0.4, 0.05), 1.7) } }
  setStep(0, true); S.step = 0; view(STEPS[0].view); if (!still.matches) { cam.az = 75; cam.el = 20; cam.dist = 6 } size(); tick(0.016); st.live(V(0.14, 0.4, 0.05), 1.7); document.body.classList.add('ready'); st.r.setAnimationLoop(frame)
}
