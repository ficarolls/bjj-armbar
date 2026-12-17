// Colours of the five belts, and the shader code that every material shares: the dye that runs through the world and the X-ray lens.
import * as THREE from 'three'
const C = h => new THREE.Color(h)
// mat, second mat, backdrop low, backdrop high, rashguard panels, letters
export const BELTS = [
  { id: 'white', name: 'White belt', mat: C('#efe9dd'), mat2: C('#e9e2d4'), low: C('#efe8db'), high: C('#cfc4b0'), suit: C('#f4f0e6'), bar: C('#0d0d10'), ink: C('#16130f'), key: '#fff1dc', rim: '#ffd2a0' },
  { id: 'blue', name: 'Blue belt', mat: C('#1746e8'), mat2: C('#1340d8'), low: C('#1d50f2'), high: C('#06178a'), suit: C('#2a5cff'), bar: C('#0d0d10'), ink: C('#f4f0e6'), key: '#f3f6ff', rim: '#7fd0ff' },
  { id: 'purple', name: 'Purple belt', mat: C('#6a22dc'), mat2: C('#611dcf'), low: C('#7a30ea'), high: C('#2a0672'), suit: C('#8f45ff'), bar: C('#0d0d10'), ink: C('#f4f0e6'), key: '#fff0fb', rim: '#ff8fe0' },
  { id: 'brown', name: 'Brown belt', mat: C('#9a4d17'), mat2: C('#8f4613'), low: C('#a9571c'), high: C('#431a04'), suit: C('#b5631f'), bar: C('#0d0d10'), ink: C('#f4f0e6'), key: '#fff0da', rim: '#ffbe6b' },
  { id: 'black', name: 'Black belt', mat: C('#0f1013'), mat2: C('#0c0d10'), low: C('#0b0c10'), high: C('#020203'), suit: C('#1b1b20'), bar: C('#e01d12'), ink: C('#f4f0e6'), key: '#f2f5ff', rim: '#cfe0ff' },
]
const v = value => ({ value })
export const U = { uDyeO: v(new THREE.Vector3()), uDyeR: v(99), uLens: v(new THREE.Vector3(0, 0, 0)), uRes: v(new THREE.Vector2(1, 1)), uT: v(0), uGlow: v(0) }
for (const k of ['mat', 'mat2', 'low', 'high', 'suit', 'bar']) { U[k + '0'] = v(BELTS[0][k].clone()); U[k + '1'] = v(BELTS[0][k].clone()) }
const tmp = new THREE.Color()
// from belt a to belt b, with the front of the dye at radius r around a point; fractions blend the palette itself
export function setBelt(a, b, r, o) { for (const k of ['mat', 'mat2', 'low', 'high', 'suit', 'bar']) { U[k + '0'].value.copy(BELTS[a][k]); U[k + '1'].value.copy(BELTS[b][k]) } U.uDyeR.value = r; if (o) U.uDyeO.value.copy(o) }
export const mixBelt = (k, a, b, t) => tmp.copy(BELTS[a][k]).lerp(BELTS[b][k], t).clone()
export const LOOK = /* glsl */`
uniform vec3 uDyeO; uniform float uDyeR; uniform vec3 uLens; uniform vec2 uRes; uniform float uT; uniform float uGlow;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float h31(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float vn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y), mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z); }
// 0 = old belt, 1 = new belt; y = the wet edge of the dye
vec2 dye(vec3 w){ float d = length((w - uDyeO) * vec3(1., 1.15, 1.)), n = (vn(w * 2.3) - .5) * .55 + (vn(w * 7.) - .5) * .18; float e = uDyeR + n * min(uDyeR * .6, 1.) - d; return vec2(smoothstep(-.01, .02, e), exp(-abs(e) * 14.)); }
float lens(){ return uLens.z <= 0. ? 0. : smoothstep(1.0, -1.0, (length(gl_FragCoord.xy - uLens.xy) - uLens.z) / 1.0); }
float lensEdge(){ return uLens.z <= 0. ? 0. : exp(-abs(length(gl_FragCoord.xy - uLens.xy) - uLens.z) / (uRes.y * .0016)); }
`
// adds the shared code to a three.js material
export function weave(m, { uniforms = {}, vHead = '', vBody = '', fHead = '', fColor = '', fRough = '', fNormal = '', fEnd = '', key = '' }) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, uniforms)
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW;\n${vHead}`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${vBody}`).replace('#include <project_vertex>', `#include <project_vertex>\n{ vec4 w4 = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\nw4 = instanceMatrix * w4;\n#endif\nvW = (modelMatrix * w4).xyz; }`)
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW;\n${['mat', 'mat2', 'low', 'high', 'suit', 'bar'].map(k => `uniform vec3 ${k}0, ${k}1;`).join('')}\n${LOOK}\n${fHead}`).replace('#include <map_fragment>', `#include <map_fragment>\n${fColor}`).replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${fRough}`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${fNormal}`).replace('#include <opaque_fragment>', `${fEnd}\n#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => key || vBody + fColor + fRough + fNormal + fEnd; return m
}
