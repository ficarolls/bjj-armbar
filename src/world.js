// The room: puzzle mats on a smooth backdrop. Everything takes the colour of the belt.
import * as THREE from 'three'
import { weave } from './look.js'
const RIM = 'outgoingLight += lensEdge() * vec3(.25, .9, 1.4);'

// one 1 m mat with interlocking teeth, like the real ones
function tile() {
  const n = 4, h = 0.5, step = 1 / (n + 1), r = 0.058, gap = 0.0016
  // an edge along +x from -h to h; the teeth alternate so that neighbours fit
  const side = (f, flip) => {
    const o = [f([-h, 0])]
    for (let i = 0; i < n; i++) { const c = -h + (i + 1) * step, up = (i % 2 === 0) !== flip ? 1 : -1; o.push(f([c - 0.042, 0])); for (let k = 0; k <= 10; k++) { const a = Math.PI * (1.2 - 1.4 * k / 10); o.push(f([c + Math.cos(a) * r, up * (0.053 + Math.sin(a) * r)])) } o.push(f([c + 0.042, 0])) } return o
  }
  const s = new THREE.Shape([...side(([x, y]) => [x, -h + y], false), ...side(([x, y]) => [h + y, x], false), ...side(([x, y]) => [-x, h + y], true), ...side(([x, y]) => [-h + y, -x], true)].map(p => new THREE.Vector2(...p)))
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.03, bevelEnabled: true, bevelThickness: 0.004, bevelSize: 0.0035, bevelOffset: -0.0035 - gap, bevelSegments: 2, curveSegments: 1 }); g.rotateX(-Math.PI / 2); g.translate(0, -0.034, 0); return g
}

export function makeWorld({ size = 19 } = {}) {
  const group = new THREE.Group(), geo = tile(), count = size * size
  const mat = weave(new THREE.MeshStandardMaterial({ roughness: 0.82 }), {
    key: 'mat', vHead: 'attribute float aAlt; varying float vAlt; varying vec3 vO, vUp;', vBody: 'vAlt = aAlt; vO = position; vUp = normal;', fHead: 'varying float vAlt; varying vec3 vO, vUp;',
    fColor: /* glsl */`vec2 dy = dye(vW); diffuseColor.rgb = mix(mix(mat0, mat1, dy.x), mix(mat20, mat21, dy.x), vAlt); diffuseColor.rgb = mix(diffuseColor.rgb, mat1 * 1.8 + .12, dy.y * .75); diffuseColor.rgb *= .97 + .06 * vn(vW * 9.); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.006, .012, .028), lens()); float far = smoothstep(3.2, 8.5, length(vW.xz));`,
    // the straw weave pressed into the foam
    fNormal: /* glsl */`{ vec2 p = vW.xz * 46., c = floor(p), f = fract(p) - .5; float fade = smoothstep(.55, .12, fwidth(p.x) + fwidth(p.y)), o = mod(c.x + c.y, 2.); vec2 d = o > .5 ? vec2(f.x * 1.9, f.y * .5) : vec2(f.x * .5, f.y * 1.9); normal = normalize(normal + (viewMatrix * vec4(d.x, 0., d.y, 0.)).xyz * .34 * fade * step(.9, vUp.y)); }`,
    fEnd: `${RIM} outgoingLight = mix(outgoingLight, mix(mix(low0, low1, dy.x), vec3(.002, .005, .012), lens()), far); { float L = lens(); if (L > 0.) { vec2 g = abs(fract(vW.xz * 2.) - .5); outgoingLight += (1. - far) * L * vec3(.02, .16, .34) * smoothstep(fwidth(vW.x * 2.) + fwidth(vW.z * 2.), 0., .5 - max(g.x, g.y)) * .8; } }`,
  })
  const mats = new THREE.InstancedMesh(geo, mat, count), alt = new Float32Array(count), M = new THREE.Matrix4(); let i = 0
  for (let x = 0; x < size; x++) for (let z = 0; z < size; z++) { alt[i] = (x + z) % 2; mats.setMatrixAt(i++, M.makeTranslation(x - (size - 1) / 2, 0, z - (size - 1) / 2)) }
  geo.setAttribute('aAlt', new THREE.InstancedBufferAttribute(alt, 1)); mats.receiveShadow = true; mats.frustumCulled = false; group.add(mats)
  // the backdrop: a floor that bends up into a wall, all around
  const prof = []; for (let k = 0; k <= 40; k++) { const u = k / 40, a = (u - 0.5) * Math.PI; prof.push(u < 0.5 ? new THREE.Vector2(0.01 + u * 18, -0.04) : new THREE.Vector2(9 + 5 * Math.sin(a), -0.04 + 5 * (1 - Math.cos(a)))) } prof.push(new THREE.Vector2(14, 26))
  const cyc = new THREE.Mesh(new THREE.LatheGeometry(prof, 96), weave(new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), {
    key: 'cyc', fColor: /* glsl */`vec2 dy = dye(vW * .7); vec3 lo = mix(low0, low1, dy.x), hi = mix(high0, high1, dy.x); diffuseColor.rgb = mix(lo, hi, smoothstep(.2, 8., vW.y)); diffuseColor.rgb = mix(diffuseColor.rgb, high1 * 1.6 + .1, dy.y * .6); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.002, .005, .012), lens());`, fEnd: RIM,
  })); cyc.frustumCulled = false; group.add(cyc)
  return { group, mats, cyc }
}
