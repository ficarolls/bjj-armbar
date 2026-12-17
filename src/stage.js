// The picture: lights, soft shadows, bloom, tone. The film adds up many slightly different pictures per frame, which gives true motion blur,
// depth of field and soft shadows. The interactive page draws one picture with antialiasing and contact shade.
import * as THREE from 'three'
import { U } from './look.js'
import { halton, hash } from './lib.js'
const VS = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }'

function studio(R) { // a photo studio: a dark room with large soft boxes, for reflections
  const s = new THREE.Scene(), box = (w, h, x, y, z, i, c = '#fff') => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0.5, 0); s.add(m) }
  s.add(new THREE.Mesh(new THREE.SphereGeometry(40, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 p; void main(){ float h = p.y * .5 + .5; gl_FragColor = vec4(mix(vec3(.16), vec3(.62), smoothstep(.25, 1., h)), 1.); }' })))
  box(9, 5, 0, 12, 0, 7); box(3, 9, -12, 5, 3, 6); box(2, 9, 12, 5, -4, 5); box(8, 1.2, 2, 4, -13, 5); box(5, 2, 3, 6, 13, 2.2)
  const g = new THREE.PMREMGenerator(R), t = g.fromScene(s, 0.02).texture; g.dispose(); return t
}

export class Stage {
  constructor(canvas, { film = false, msaa = 4, shadow = 2048 } = {}) {
    this.film = film; const R = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: film })
    R.autoClear = false; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.NoToneMapping; R.info.autoReset = false
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(30, 9 / 16, 0.05, 80); this.scene.environment = studio(R)
    const light = (cast) => { const l = new THREE.DirectionalLight('#fff', 1); if (cast) { l.castShadow = true; l.shadow.mapSize.set(shadow, shadow); Object.assign(l.shadow.camera, { left: -2, right: 2, top: 2, bottom: -2, near: 0.5, far: 16 }); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.012; l.shadow.radius = film ? 1 : 5 } this.scene.add(l, l.target); return l }
    this.key = light(true); this.fill = light(film); this.rimL = light(false); this.rimR = light(false)
    this.look = { exposure: 1, bloom: 0.07, vig: 0.22, sat: 1.04, grain: 0.018, flash: 0, ao: 1 }; this.lights = { key: 3.1, fill: 0.9, rim: 2.2, env: 0.55, keyCol: new THREE.Color('#fff4e6'), rimCol: new THREE.Color('#ffd2a0'), dir: new THREE.Vector3(-0.55, 1, 0.62) }
    const q = this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); q.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(q); this.qc = new THREE.Camera(); this.msaa = film ? 0 : msaa
    const mat = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o }), t = () => ({ value: null })
    this.mCopy = mat('varying vec2 v; uniform sampler2D tC, tA; uniform float uAO; void main(){ vec3 c = texture2D(tC, v).rgb; if (uAO > 0.) c *= mix(1., texture2D(tA, v).r, uAO); c = min(max(c, 0.), vec3(40.)); if (!(c.r + c.g + c.b < 1e4)) c = vec3(0.); gl_FragColor = vec4(c, 1.); }', { tC: t(), tA: t(), uAO: { value: 0 } })
    this.mAdd = mat('varying vec2 v; uniform sampler2D t; uniform float k; void main(){ gl_FragColor = texture2D(t, v) * k; }', { t: t(), k: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true })
    this.mDown = mat('varying vec2 v; uniform sampler2D t; uniform vec2 px; uniform float first; vec3 s(float x, float y){ vec3 c = texture2D(t, v + vec2(x, y) * px).rgb; return first > 0.5 ? c / (1.0 + max(c.r, max(c.g, c.b)) * 0.12) : c; } void main(){ vec3 c = s(0., 0.) * 0.125 + (s(-2., 2.) + s(2., 2.) + s(-2., -2.) + s(2., -2.)) * 0.03125 + (s(0., 2.) + s(-2., 0.) + s(2., 0.) + s(0., -2.)) * 0.0625 + (s(-1., 1.) + s(1., 1.) + s(-1., -1.) + s(1., -1.)) * 0.125; if (first > 0.5) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(0.9, 2.4, l); } gl_FragColor = vec4(c, 1.0); }', { t: t(), px: { value: new THREE.Vector2() }, first: { value: 0 } })
    this.mUp = mat('varying vec2 v; uniform sampler2D t, b; uniform vec2 px; uniform float k; vec3 s(float x, float y){ return texture2D(t, v + vec2(x, y) * px).rgb; } void main(){ vec3 c = s(0., 0.) * 4. + (s(-1., 0.) + s(1., 0.) + s(0., -1.) + s(0., 1.)) * 2. + s(-1., -1.) + s(1., -1.) + s(-1., 1.) + s(1., 1.); gl_FragColor = vec4(texture2D(b, v).rgb + c / 16. * k, 1.0); }', { t: t(), b: t(), px: { value: new THREE.Vector2() }, k: { value: 0.9 } })
    this.mOut = mat(`varying vec2 v; uniform sampler2D t, b, ui; uniform float uEx, uBl, uVig, uSat, uFl, uGr, uUi, uS, uAsp; uniform vec3 uFc;
      vec3 neutral(vec3 c){ float x = min(c.r, min(c.g, c.b)), o = x < 0.08 ? x - 6.25 * x * x : 0.04; c -= o; float p = max(c.r, max(c.g, c.b)); const float s = 0.76; if (p < s) return c; float d = 1.0 - s, np = 1.0 - d * d / (p + d - s); c *= np / p; float g = 1.0 - 1.0 / (0.15 * (p - np) + 1.0); return mix(c, vec3(np), g); }
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + uS) * 43758.5453); }
      void main(){ vec2 q = v - 0.5; float ca = dot(q, q) * 0.0016; vec3 c = texture2D(t, v).rgb; c.r = texture2D(t, v + q * ca).r; c.b = texture2D(t, v - q * ca).b; c += texture2D(b, v).rgb * uBl; c = mix(c, uFc, uFl); c *= uEx; float r = length(q * vec2(min(uAsp, 1.0), min(1.0 / uAsp, 1.0)) * 1.15); c *= 1.0 - uVig * smoothstep(0.25, 0.9, r * 1.2);
        c = pow(c * 1.03, vec3(1.07)); float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = max(mix(vec3(l), c, uSat), 0.0); c = neutral(c); c = mix(c * 12.92, 1.055 * pow(max(c, 1e-5), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); c += (h(gl_FragCoord.xy) - 0.5) * uGr * (1.0 - 0.6 * l);
        if (uUi > 0.0) { vec4 u = texture2D(ui, v); c = c * (1.0 - u.a * uUi) + u.rgb * uUi; } gl_FragColor = vec4(c, 1.0); }`, { t: t(), b: t(), ui: t(), uEx: { value: 1 }, uBl: { value: 0.1 }, uVig: { value: 0.3 }, uSat: { value: 1 }, uFl: { value: 0 }, uFc: { value: new THREE.Color(1.6, 1.6, 1.6) }, uGr: { value: 0.02 }, uUi: { value: 0 }, uS: { value: 0 }, uAsp: { value: 1 } })
    if (!film) {
      this.mAO = mat(`varying vec2 v; uniform sampler2D tD; uniform mat4 uPI, uP; uniform vec2 px; vec3 pos(vec2 u){ u = (floor(u / px + .25) + .5) * px; vec4 p = uPI * vec4(u * 2.0 - 1.0, texture2D(tD, u).r * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
        void main(){ vec3 p = pos(v); if (p.z < -11.0) { gl_FragColor = vec4(1.0); return; } vec3 a = pos(v + vec2(px.x, 0.)) - p, a2 = p - pos(v - vec2(px.x, 0.)), b = pos(v + vec2(0., px.y)) - p, b2 = p - pos(v - vec2(0., px.y)); if (abs(a2.z) < abs(a.z)) a = a2; if (abs(b2.z) < abs(b.z)) b = b2; vec3 n = normalize(cross(a, b));
        float o = 0.0, an = 6.2831853 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); const int N = 16; for (int i = 0; i < N; i++) { float r = (float(i) + 0.5) / float(N), t = an + float(i) * 2.39996; float R = mix(0.008, 0.2, r * r); vec2 u = v + vec2(cos(t), sin(t)) * R * vec2(uP[0][0], uP[1][1]) * 0.5 / -p.z; vec3 s = pos(u) - p; float l = length(s) + 1e-5; o += max(0.0, dot(n, s / l) - 0.1) * smoothstep(0.32, 0.03, l); } gl_FragColor = vec4(vec3(mix(1.0, pow(clamp(1.0 - o / float(N) * 2.0, 0.0, 1.0), 1.25), smoothstep(11.0, 6.0, -p.z))), 1.0); }`, { tD: t(), uPI: { value: new THREE.Matrix4() }, uP: { value: new THREE.Matrix4() }, px: { value: new THREE.Vector2() } })
      this.mBlur = mat('varying vec2 v; uniform sampler2D t, tD; uniform vec2 px; void main(){ float d0 = texture2D(tD, v).r, s = 0.0, w = 0.0; float z0 = 1.0 / (1.0005 - d0); for (int i = -2; i < 2; i++) for (int j = -2; j < 2; j++) { vec2 u = v + (vec2(i, j) + 0.5) * px; float z = 1.0 / (1.0005 - texture2D(tD, u).r), k = exp(-abs(z - z0) / z0 * 60.0) + 1e-3; s += texture2D(t, u).r * k; w += k; } gl_FragColor = vec4(vec3(s / w), 1.0); }', { t: t(), tD: t(), px: { value: new THREE.Vector2() } })
    }
  }
  size(w, h) {
    if (this.w === w && this.h === h) return; this.w = w; this.h = h; this.r.setPixelRatio(1); this.r.setSize(w, h, false); for (const k of ['rt', 'acc', 'sum', 'ao', 'ao2']) this[k]?.dispose(); this.bl?.forEach(b => b.dispose()); this.blu?.forEach(b => b.dispose())
    const H = THREE.HalfFloatType, rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { type: H, depthBuffer: false, ...o }); U.uRes.value.set(w, h)
    this.rt = rt(w, h, { depthBuffer: true, samples: this.msaa }); if (!this.film) this.rt.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); this.acc = rt(w, h); if (this.film) this.sum = rt(w, h, { type: THREE.FloatType }); else { this.ao = rt(w / 2, h / 2, { type: THREE.UnsignedByteType }); this.ao2 = rt(w / 2, h / 2, { type: THREE.UnsignedByteType }) }
    this.bl = []; for (let i = 1; i <= 7; i++) this.bl.push(rt(w >> i, h >> i)); this.blu = this.bl.map(b => rt(b.width, b.height)); this.cam.aspect = w / h
  }
  pass(m, to) { this.q.material = m; this.r.setRenderTarget(to); this.r.render(this.qs, this.qc) }
  aim(o, size = 1.6) {
    const L = this.lights, d = this._d ||= new THREE.Vector3(), j = this.j || [0.5, 0.5, 0.5, 0.5], set = (l, k) => { l.target.position.copy(o); l.position.copy(o).addScaledVector(k, 8); l.target.updateMatrixWorld(); const c = l.shadow?.camera; if (l.castShadow && c.right !== size) { c.left = c.bottom = -size; c.right = c.top = size; c.updateProjectionMatrix() } }
    this.key.intensity = L.key; this.key.color.copy(L.keyCol); this.fill.intensity = L.fill; this.fill.color.copy(L.keyCol); this.rimL.intensity = L.rim; this.rimR.intensity = L.rim * 0.75; this.rimL.color.copy(L.rimCol); this.rimR.color.copy(L.rimCol); this.scene.environmentIntensity = L.env
    d.copy(L.dir).normalize(); d.x += (j[0] - 0.5) * 0.16; d.z += (j[1] - 0.5) * 0.16; set(this.key, d.normalize())
    if (this.film) { const a = j[2] * Math.PI * 2, r = Math.sqrt(j[3]) * 0.97; d.set(Math.cos(a) * r, Math.sqrt(1 - r * r) + 0.15, Math.sin(a) * r).normalize() } else d.set(0.5, 0.8, 0.5).normalize(); set(this.fill, d)
    // the rim lights stand behind the subject, seen from the camera
    const f = this._f ||= new THREE.Vector3(); f.copy(o).sub(this.cam.position); f.y = 0; f.normalize(); set(this.rimL, d.set(f.x * 0.8 + f.z * 0.9, 0.55, f.z * 0.8 - f.x * 0.9).normalize()); set(this.rimR, d.set(f.x * 0.8 - f.z * 0.9, 0.35, f.z * 0.8 + f.x * 0.9).normalize())
  }
  lens(jx, jy, dx, dy, focus) { // sub-pixel shift and lens shift, the plane in focus stays still
    const c = this.cam; c.updateProjectionMatrix(); c.updateMatrixWorld(); const e = c.projectionMatrix.elements; if (dx || dy) { const m = c.matrixWorld.elements; c.position.x += m[0] * dx + m[4] * dy; c.position.y += m[1] * dx + m[5] * dy; c.position.z += m[2] * dx + m[6] * dy; c.updateMatrixWorld(); e[8] -= dx / focus * e[0]; e[9] -= dy / focus * e[5] } e[8] += jx * 2 / this.w; e[9] += jy * 2 / this.h; c.projectionMatrixInverse.copy(c.projectionMatrix).invert()
  }
  draw() {
    const r = this.r, c = this.cam; r.setRenderTarget(this.rt); r.setClearColor(0, 1); r.clear(); r.render(this.scene, c); const a = this.mCopy.uniforms; a.tC.value = this.rt.texture
    if (this.mAO && this.look.ao > 0) { const o = this.mAO.uniforms; o.tD.value = this.rt.depthTexture; o.uPI.value.copy(c.projectionMatrixInverse); o.uP.value.copy(c.projectionMatrix); o.px.value.set(1 / this.w, 1 / this.h); this.pass(this.mAO, this.ao); const b = this.mBlur.uniforms; b.t.value = this.ao.texture; b.tD.value = this.rt.depthTexture; b.px.value.set(2 / this.w, 2 / this.h); this.pass(this.mBlur, this.ao2); a.tA.value = this.ao2.texture; a.uAO.value = this.look.ao } else a.uAO.value = 0
    this.pass(this.mCopy, this.acc)
  }
  finish(src, ui, frame = 0, to = null) {
    const D = this.mDown.uniforms, P = this.mUp.uniforms, b = this.bl, u = this.blu; let s = src.texture, w = this.w, h = this.h
    b.forEach((x, i) => { D.t.value = s; D.px.value.set(1 / w, 1 / h); D.first.value = i ? 0 : 1; this.pass(this.mDown, x); s = x.texture; w = x.width; h = x.height })
    for (let i = b.length - 2; i >= 0; i--) { const from = i === b.length - 2 ? b[i + 1] : u[i + 1]; P.t.value = from.texture; P.b.value = b[i].texture; P.px.value.set(1 / from.width, 1 / from.height); P.k.value = 0.92; this.pass(this.mUp, u[i]) }
    const o = this.mOut.uniforms, L = this.look; o.t.value = src.texture; o.b.value = u[0].texture; o.uEx.value = L.exposure; o.uBl.value = L.bloom; o.uVig.value = L.vig; o.uSat.value = L.sat; o.uFl.value = L.flash; o.uGr.value = L.grain; o.uS.value = frame % 97; o.uAsp.value = this.w / this.h; o.ui.value = ui || null; o.uUi.value = ui ? 1 : 0; this.pass(this.mOut, to)
  }
  live(center, shadow) { this.r.info.reset(); this.cam.updateProjectionMatrix(); this.cam.updateMatrixWorld(); this.aim(center, shadow); this.draw(); this.finish(this.acc, null, (performance.now() / 33) | 0) }
  // film frame: pose(t) puts the world in place, n pictures are added up; the open shutter never reaches over a cut
  shoot(pose, t, fps, n, ui, cuts = [], shutter = 0.5) {
    this.r.info.reset(); this.r.setRenderTarget(this.sum); this.r.setClearColor(0, 0); this.r.clear(); this.r.setClearColor(0, 1); const f = Math.round(t * fps)
    for (let i = 0; i < n; i++) {
      const k = i + 1, q = hash(f, 5); this.j = [halton(k, 2), halton(k, 3), (halton(k, 5) + q) % 1, (halton(k, 7) + q) % 1]
      let at = t + (n > 1 ? (halton(k, 2) - 0.5) * shutter / fps : 0); for (const x of cuts) at = t >= x - 1e-6 ? Math.max(at, x) : Math.min(at, x - 1e-5)
      const c = pose(at); this.aim(c.center, c.shadow); const a = halton(k, 5) * Math.PI * 2, r = Math.sqrt(halton(k, 7)) * (n > 1 ? c.aperture || 0 : 0); this.lens(n > 1 ? halton(k, 3) - 0.5 : 0, n > 1 ? halton(k, 11) - 0.5 : 0, Math.cos(a) * r, Math.sin(a) * r, c.focus || 3)
      this.draw(); this.mAdd.uniforms.t.value = this.acc.texture; this.mAdd.uniforms.k.value = 1 / n; this.pass(this.mAdd, this.sum)
    }
    this.finish(this.sum, ui, f)
  }
}
