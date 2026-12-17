// Big letters cut from belt cotton: thick, with rows of stitches that follow the outline, like a real jiu-jitsu belt.
import * as THREE from 'three'
import { weave } from './look.js'
import GL from './glyphs.json'

const cache = {}, SD = 160
const inside = (p, poly) => { let r = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if (a.y > p.y !== b.y > p.y && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) r = !r } return r }
// one letter: 1 unit = cap height, standing on y = 0, centred on x
export function glyph(c, cut = 'wide') {
  const key = cut + c; if (cache[key]) return cache[key]; const G = GL[cut][c], sp = new THREE.ShapePath()
  for (const [k, ...a] of G.d) { if (k === 'M') sp.moveTo(...a); else if (k === 'L') sp.lineTo(...a); else if (k === 'C') sp.bezierCurveTo(...a); else sp.quadraticCurveTo(...a) }
  const pts = sp.subPaths.map(s => s.getPoints(6)).filter(p => p.length > 2), area = THREE.ShapeUtils.area, big = pts.reduce((m, p) => Math.abs(area(p)) > Math.abs(m) ? area(p) : m, 0), solid = pts.filter(p => area(p) * big > 0).map(p => ({ p, s: new THREE.Shape(p) })), holes = pts.filter(p => area(p) * big < 0)
  for (const h of holes) (solid.find(s => inside(h[0], s.p)) || solid[0]).s.holes.push(new THREE.Path(h))
  const depth = 0.17, bevel = 0.035, g = new THREE.ExtrudeGeometry(solid.map(s => s.s), { depth: depth - bevel * 2, bevelEnabled: true, bevelSize: bevel, bevelOffset: -bevel, bevelThickness: bevel, bevelSegments: 5, curveSegments: 6 })
  g.translate(-G.w / 2, 0, -(depth - bevel * 2) / 2); g.computeBoundingBox()
  // distance to the outline, for the stitches
  const w = SD, data = new Float32Array(w * w), seg = []; for (const p of pts) for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length]; if (a.distanceToSquared(b) > 1e-10) seg.push([a.x, a.y, b.x, b.y]) }
  for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) { const px = (x + 0.5) / w * 1.4 - 0.2, py = (y + 0.5) / w * 1.4 - 0.2; let d = 9; for (const [ax, ay, bx, by] of seg) { const ex = bx - ax, ey = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * ex + (py - ay) * ey) / (ex * ex + ey * ey))), dx = px - ax - ex * t, dy = py - ay - ey * t, q = dx * dx + dy * dy; if (q < d) d = q } data[y * w + x] = Math.sqrt(d) }
  const t = new THREE.DataTexture(data, w, w, THREE.RedFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true
  return cache[key] = { g, w: G.w, sdf: t }
}
export class Word {
  constructor(text, { cut = 'wide', gap = 0.02, color = '#f4f0e6', thread } = {}) {
    this.text = text; this.group = new THREE.Group(); this.letters = []; let x = 0
    for (const c of text) {
      if (c === ' ') { x += 0.3; continue } const { g, w, sdf } = glyph(c, cut), u = { uSdf: { value: sdf }, uW: { value: w }, uCol: { value: new THREE.Color(color) }, uThr: { value: new THREE.Color(thread || color).multiplyScalar(thread ? 1 : 0.6) }, uBend: { value: 0 }, uShow: { value: 1 }, uHot: { value: 0 } }
      const m = weave(new THREE.MeshStandardMaterial({ roughness: 0.78 }), {
        key: 'belt', uniforms: u, vHead: 'uniform float uBend, uW; varying vec3 vO; varying vec3 vOn;',
        // the letter bends like a strip of cloth: the top leans forward
        vBody: 'vO = position; vOn = normal; { float a = uBend * transformed.y, r = abs(uBend) > 1e-3 ? 1. / uBend : 0.; if (r != 0.) { float z = transformed.z; transformed.z = r * (1. - cos(a)) + z * cos(a); transformed.y = r * sin(a) - z * sin(a); } }',
        fHead: 'uniform sampler2D uSdf; uniform float uW, uShow, uHot; uniform vec3 uCol, uThr; varying vec3 vO; varying vec3 vOn;',
        fColor: /* glsl */`if (uShow <= 0.) discard; vec2 p = vec2(vO.x + uW * .5, vO.y), q = (p + .2) / 1.4; float d = texture2D(uSdf, q).r, e = .006; vec2 gd = normalize(vec2(texture2D(uSdf, q + vec2(e, 0.)).r - texture2D(uSdf, q - vec2(e, 0.)).r, texture2D(uSdf, q + vec2(0., e)).r - texture2D(uSdf, q - vec2(0., e)).r) + 1e-5);
          float face = step(.8, abs(vOn.z)), row = (d - .030) / .026, ri = floor(row + .5), along = dot(p, vec2(-gd.y, gd.x)); float st = smoothstep(.22, .10, abs(row - ri)) * step(.5, row + .5) * smoothstep(.0, .12, fract(along * 26. + ri * .5)) * smoothstep(1., .8, fract(along * 26. + ri * .5)); float fine = smoothstep(.02, .004, fwidth(p.y)); st *= face * fine;
          float wv = sin(p.x * 420.) * sin(p.y * 420.) * smoothstep(.006, .0015, fwidth(p.y)); diffuseColor.rgb = uCol * (.96 + .05 * wv); diffuseColor.rgb *= 1. - .22 * face * fine * smoothstep(.5, .25, abs(row - ri)) * step(.5, row + .5); diffuseColor.rgb = mix(diffuseColor.rgb, uThr, st * .9); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.004, .02, .05), lens());`,
        fNormal: '{ vec3 bump = vec3(gd * sin((row - ri) * 6.2832) * .35 * face * fine * step(.5, row + .5), 0.); normal = normalize(normal + (viewMatrix * vec4(bump, 0.)).xyz); }',
        fEnd: 'float fr = pow(1. - clamp(dot(normalize(vViewPosition), normal), 0., 1.), 3.); outgoingLight += diffuseColor.rgb * .30 * (1. - lens()); outgoingLight += fr * uCol * .25 + uHot * vec3(1.6, .25, .06) * (.3 + fr); outgoingLight += lensEdge() * vec3(.25, .9, 1.4) + lens() * vec3(.05, .4, .8) * fr;',
      }), o = new THREE.Mesh(g, m), box = new THREE.Group(); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; box.add(o); box.position.x = x + w / 2; this.group.add(box); this.letters.push({ o, box, u, x: x + w / 2, w, c }); x += w + gap
    }
    this.w = x - gap; for (const l of this.letters) { l.x -= this.w / 2; l.box.position.x = l.x }
  }
  show(v) { this.group.visible = v; return this }
  each(f) { this.letters.forEach((l, i) => { l.o.position.set(0, 0, 0); l.o.rotation.set(0, 0, 0); l.o.scale.set(1, 1, 1); l.box.position.set(l.x, 0, 0); l.box.rotation.set(0, 0, 0); l.u.uBend.value = 0; l.u.uHot.value = 0; f(l, i, this.letters.length) }) }
}
