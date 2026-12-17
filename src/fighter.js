// One fighter: pose, skin, soft contact, clothes, hair, eyes, the skeleton inside, and limbs that you can pull.
import * as THREE from 'three'
import { weave } from './look.js'
import { clamp, lerp } from './lib.js'
const Q = THREE.Quaternion, V3 = THREE.Vector3
const RIM = 'outgoingLight += lensEdge() * vec3(.25, .9, 1.4);', CUT = 'if (lens() > .5) discard;'
// quaternions in flat arrays: [x, y, z, w]
const qmul = (o, i, a, j, b, k) => {
  const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3]
  o[i] = ax * bw + aw * bx + ay * bz - az * by; o[i + 1] = ay * bw + aw * by + az * bx - ax * bz; o[i + 2] = az * bw + aw * bz + ax * by - ay * bx; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz
}
const quads = f => { const t = []; for (let i = 0; i < f.length; i += 4) { t.push(f[i], f[i + 1], f[i + 2]); if (f[i + 3] !== f[i + 2]) t.push(f[i], f[i + 2], f[i + 3]) } return t }
const moving = n => new THREE.BufferAttribute(new Float32Array(n), 3).setUsage(THREE.DynamicDrawUsage)
const attrs = (g, o) => { for (const [k, v] of Object.entries(o)) g.setAttribute(k, v); return g }

export class Fighter {
  constructor(id, { meta, A }, tex) {
    const g = this.g = k => A[`${id}.${k}`], n = this.n = meta.names.length, isA = id === 'A'
    this.id = id; this.meta = meta[id]; this.names = meta.names; this.ix = Object.fromEntries(meta.names.map((x, i) => [x, i])); this.parent = meta.parent; this.fps = meta.fps
    this.J = g('J'); this.q = new Float32Array(n * 4); this.qw = new Float32Array(n * 4); this.t = new Float32Array(n * 3); this.M = new Float32Array(n * 12)
    this.extra = new Float32Array(n * 4); for (let i = 0; i < n; i++) this.extra[i * 4 + 3] = 1; this.loose = false
    this.V = g('V'); this.nv = this.V.length / 3; this.F = g('F'); this.nb = g('rash').length; this.bi = g('bi'); this.bw = g('bw')
    this.P = new Float32Array(this.nv * 3); this.N = new Float32Array(this.nv * 3); this.Rv = new Float32Array(this.nv * 3)
    this.ex = [0, 0, 0]; this.gaze = new V3(); this.group = new THREE.Group(); this.q1 = new Q(); this.v1 = new V3()
    this.u = { uSweat: { value: 0.3 }, uStress: { value: 0 }, uMark: { value: new THREE.Vector4() }, uMarkC: { value: new THREE.Color('#ff3b1f') } }
    this.makeBody(tex, isA); this.makeHair(isA); if (A[id + '.SF']) this.makeShorts(A[id + '.SF'], A[id + '.sh']); this.makeFace(tex, isA); this.makeBones(A, isA)
  }

  makeBody(tex, isA) { // vertices are split along the texture seams
    const g = this.g, vid = this.vid = g('vid'), nr = vid.length, J = (k, a) => this.J[this.ix[k] * 3 + a], mask = this.mask = new Float32Array(nr * 3), rest = new Float32Array(nr * 3), limb = new Float32Array(nr * 2)
    const arms = ['l', 'r'].map(s => ({ a: ['upperarm', 'ua0', 'lowerarm', 'fa1', 'fa2', 'hand'].map(b => this.ix[b + '_' + s]), S: 'upperarm_' + s, E: 'lowerarm_' + s, W: 'hand_' + s }))
    for (let i = 0; i < nr; i++) {
      const u = vid[i]; mask[i * 3] = g('rash')[u]; mask[i * 3 + 1] = g('low')[u]; mask[i * 3 + 2] = g('hair')[u]; for (let a = 0; a < 3; a++) rest[i * 3 + a] = this.V[u * 3 + a]
      for (const s of arms) { // 0 at the shoulder, 1 at the elbow, 2 at the wrist
        let w = 0, fw = 0; for (let k = 0; k < 4; k++) { const b = s.a.indexOf(this.bi[u * 4 + k]), x = this.bw[u * 4 + k] / 255; if (b >= 0) { w += x; if (b > 1) fw += x } } if (w < 0.02) continue
        const seg = (p, q, o) => { let d = 0, l = 0; for (let a = 0; a < 3; a++) { const e = J(q, a) - J(p, a); d += (this.V[u * 3 + a] - J(p, a)) * e; l += e * e } return o + d / l }
        limb[i * 2] = Math.max(0.0001, fw > 0.5 ? seg(s.E, s.W, 1) : seg(s.S, s.E, 0)) * clamp((w - 0.35) / 0.25)
      }
      const y = rest[i * 3 + 1], hip = J('thigh_l', 1), ank = J('foot_l', 1); if (limb[i * 2] < 0.01 && y < hip) limb[i * 2 + 1] = clamp((hip - y) / (hip - ank), 0.0001, 1.2)
    }
    this.pos = moving(nr * 3); this.nor = moving(nr * 3); this.tri = quads(g('RF'))
    const geo = this.geo = attrs(new THREE.BufferGeometry(), { position: this.pos, normal: this.nor, uv: new THREE.BufferAttribute(g('uv'), 2), aMask: new THREE.BufferAttribute(mask, 3), aRest: new THREE.BufferAttribute(rest, 3), aLimb: new THREE.BufferAttribute(limb, 2) })
    geo.setIndex(this.tri); geo.boundingSphere = new THREE.Sphere(new V3(0, 0.5, 0), 3)
    const head = 'varying vec3 vM; varying vec3 vR; varying vec2 vL;', ns = isA ? 0.62 : 0.85
    // the attacker wears a ranked rashguard: the sleeve is a belt with its bar and stripes
    const suitA = /* glsl */`
      vec3 c = ink; float side = abs(vR.x) - .088 - .075 * smoothstep(1.02, 1.40, vR.y), body = (1. - isArm) * edge(1.235 - vR.y + .5 * (abs(vR.x) - .12));
      c = mix(c, suit, edge(side) * body); c = mix(c, suit, edge(arm - .34) * isArm); c = mix(c, bar, band(arm, 1.50, 1.79) * isArm);
      c = mix(c, white, band(arm, 1.535 + 0. * .060, 1.561 + 0. * .060) * isArm); c = mix(c, white, band(arm, 1.535 + 1. * .060, 1.561 + 1. * .060) * isArm); c = mix(c, white, band(arm, 1.535 + 2. * .060, 1.561 + 2. * .060) * isArm); c = mix(c, white, band(arm, 1.535 + 3. * .060, 1.561 + 3. * .060) * isArm);
      c = mix(c, white * .9, max(band(abs(side), 0., .0018) * body, band(arm, .335, .348) * isArm) * .8);
      vec3 lc = ink; float ls = abs(vR.z + .03) - .030 - .015 * (1. - leg), outer = step(0., abs(vR.x) - mix(.13, .20, leg)); lc = mix(lc, suit, (1. - edge(ls)) * outer); lc = mix(lc, bar, band(leg, .80, .90));
      lc = mix(lc, white, band(leg, .815 + 0. * .02, .823 + 0. * .02)); lc = mix(lc, white, band(leg, .815 + 1. * .02, .823 + 1. * .02)); lc = mix(lc, white, band(leg, .815 + 2. * .02, .823 + 2. * .02)); lc = mix(lc, white, band(leg, .815 + 3. * .02, .823 + 3. * .02)); lc = mix(lc, suit, band(lw, 0., .022) * step(.5, vR.y) * step(leg, .01));`
    const suitD = /* glsl */`
      vec3 neon = vec3(.80, .93, .05), c = neon; float side = abs(vR.x) - .118 - .10 * smoothstep(1.02, 1.36, vR.y), body = (1. - isArm) * edge(1.235 - vR.y + .5 * (abs(vR.x) - .12));
      c = mix(c, ink, edge(side) * body); c = mix(c, ink, band(arm, .40, .62) * isArm); c = mix(c, white, band(arm, .40, .418) * isArm); vec3 lc = ink;`
    const mat = this.mat = weave(new THREE.MeshStandardMaterial({ map: tex['skin' + this.id], normalMap: tex.normal, normalScale: new THREE.Vector2(ns, ns), roughness: 0.5, metalness: 0 }), {
      key: 'body' + this.id, uniforms: this.u, vHead: 'attribute vec3 aMask, aRest; attribute vec2 aLimb; ' + head, vBody: 'vM = aMask; vR = aRest; vL = aLimb;',
      fHead: head + /* glsl */`uniform float uSweat, uStress; uniform vec4 uMark; uniform vec3 uMarkC; float cloth, skinK; vec3 clothC;
        float edge(float x){ float w = fwidth(x) * .8 + 1e-5; return smoothstep(-w, w, x); }
        float band(float x, float a, float b){ return edge(x - a) * (1. - edge(x - b)); }`,
      fColor: /* glsl */`${CUT}
        vec2 dy = dye(vW); vec3 suit = mix(suit0, suit1, dy.x), bar = mix(bar0, bar1, dy.x); float rs = vM.x * .1, lw = vM.y * .1, top = edge(rs), bot = edge(lw); cloth = max(top, bot); skinK = 1. - cloth;
        vec3 white = vec3(.86, .85, .82), ink = vec3(.012, .012, .014); float arm = vL.x, leg = vL.y, isArm = step(.02, arm);
        ${isA ? suitA : suitD}
        clothC = mix(lc, c, top); clothC *= 1. - .45 * max(band(rs, 0., .0045) * top, band(lw, 0., .0045) * bot * (1. - top));
        clothC *= 1. + .05 * sin(vR.x * 1900.) * sin((vR.y + vR.z) * 1900.) * smoothstep(.0012, .0002, fwidth(vR.y)); clothC = mix(clothC, clothC * 1.6 + suit1 * .9, dy.y * .8);
        vec3 sk = diffuseColor.rgb; float hd = clamp(vM.z * 1.5, 0., 1.);
        ${isA ? 'sk = pow(sk, vec3(.90)) * vec3(1.30, 1.22, 1.18); sk = mix(sk, vec3(.016, .011, .009), hd * .9);' : 'sk = mix(sk, sk * vec3(1.02, .93, .90), .6); sk = mix(sk, vec3(.16, .055, .018), hd * .55);'}
        float mk = uMark.w > 0. ? smoothstep(uMark.w, uMark.w * .2, length(vW - uMark.xyz)) : 0.; sk = mix(sk, sk * vec3(1.5, .55, .45), mk * uStress * .8);
        diffuseColor.rgb = mix(sk, clothC, cloth);`,
      fRough: 'float sw = vn(vR * 34.) * .6 + vn(vR * 90.) * .4; roughnessFactor = mix(mix(.56, .30, uSweat * smoothstep(.25, .75, sw)), .66, cloth); roughnessFactor = mix(roughnessFactor, .95, hd * skinK);',
      fEnd: /* glsl */`{ float fr = pow(1. - clamp(dot(normalize(vViewPosition), normal), 0., 1.), 3.); outgoingLight += cloth * fr * (clothC + .03) * .55;
        #if NUM_DIR_LIGHTS > 0
        float nl = dot(normal, directionalLights[0].direction), wr = clamp((nl + .4) / 1.4, 0., 1.) - clamp(nl, 0., 1.); outgoingLight += skinK * wr * diffuseColor.rgb * vec3(1., .30, .16) * directionalLights[0].color * ${isA ? '.16' : '.13'};
        #endif
        outgoingLight += uMarkC * uStress * mk * .5; ${RIM} }`,
    })
    const base = mat.onBeforeCompile; mat.onBeforeCompile = s => { base(s); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replaceAll('mapN.xy *= normalScale;', 'mapN.xy *= normalScale * (1. - .3 * cloth) * (1. - .92 * smoothstep(1.50, 1.56, vR.y));')) }
    const m = this.mesh = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.userData.fighter = this; this.group.add(m)
  }

  makeHair(isA) { // a short crop and a beard: many thin shells over the skin
    const { tri, mask, geo } = this, hi = [], NS = 22; for (let i = 0; i < tri.length; i += 3) if (mask[tri[i] * 3 + 2] + mask[tri[i + 1] * 3 + 2] + mask[tri[i + 2] * 3 + 2] > 0.12) hi.push(tri[i], tri[i + 1], tri[i + 2])
    const hg = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'normal', 'uv', 'aMask', 'aRest']) hg.setAttribute(k, geo.attributes[k])
    hg.setIndex(hi); hg.setAttribute('aShell', new THREE.InstancedBufferAttribute(Float32Array.from({ length: NS }, (_, i) => (i + 0.5) / NS), 1)); hg.instanceCount = NS; hg.boundingSphere = geo.boundingSphere
    const m = weave(new THREE.MeshStandardMaterial({ roughness: 0.75, color: isA ? '#0b0807' : '#8a3a12' }), {
      key: 'hair' + this.id, vHead: 'attribute vec3 aMask, aRest; attribute float aShell; varying vec3 vM, vR; varying float vS;',
      vBody: 'vM = aMask; vR = aRest; vS = aShell; transformed += objectNormal * aShell * ' + (isA ? '.0085;' : '.013 * clamp(aMask.z * 1.6, .25, 1.) + vec3(0., -1., 0.) * aShell * aShell * .005;'), fHead: 'varying vec3 vM, vR; varying float vS;',
      fColor: /* glsl */`${CUT} vec2 hu = vec2(atan(vR.x, vR.z + ${isA ? '.02' : '.05'}) * .09, vR.y) * ${isA ? '620.' : '560.'}; hu += (vn(vR * ${isA ? '260.' : '120.'}) - .5) * ${isA ? '2.6' : '1.6'} * vS;
        vec2 c0 = floor(hu), f0 = fract(hu) - .5; float r0 = h21(c0), th = vS * (.75 + .5 * r0), rad = .62 * (1. - th * .75), den = clamp(vM.z * 1.7 - .12, 0., 1.);
        if (length(f0 - (vec2(r0, h21(c0 + 7.)) - .5) * .3) > rad || h21(c0 + 31.) > den * 1.4 || th > .3 + den) discard; diffuseColor.rgb *= mix(.35, 1.55, vS) * (.7 + .6 * r0);`, fEnd: RIM,
    })
    this.hair = new THREE.Mesh(hg, m); this.hair.frustumCulled = false; this.hair.receiveShadow = true; this.group.add(this.hair)
  }

  makeShorts(sf, sh) {
    const ns = this.nv - this.nb; this.SF = sf; this.sp = moving(ns * 3); this.sn = moving(ns * 3)
    const sg = attrs(new THREE.BufferGeometry(), { position: this.sp, normal: this.sn, aH: new THREE.BufferAttribute(sh, 1), aRest: new THREE.BufferAttribute(this.V.slice(this.nb * 3), 3) }); sg.setIndex(quads(sf))
    const m = weave(new THREE.MeshStandardMaterial({ roughness: 0.8, side: THREE.DoubleSide }), { key: 'shorts', vHead: 'attribute float aH; attribute vec3 aRest; varying float vH; varying vec3 vR;', vBody: 'vH = aH; vR = aRest;', fHead: 'varying float vH; varying vec3 vR; float edge(float x){ float w = fwidth(x) * .8 + 1e-5; return smoothstep(-w, w, x); }',
      fColor: /* glsl */`${CUT} vec3 c = vec3(.016, .016, .019); float s = abs(vR.z + .005) - .03 - vH * .035; c = mix(c, vec3(.80, .93, .05), (1. - edge(s)) * step(.1, abs(vR.x)));
        c = mix(c, vec3(.8), edge(vH - .085) * (1. - edge(vH - .10))); c *= 1. - .5 * smoothstep(.955, .965, vH) * (1. - smoothstep(.975, .985, vH)); c *= .92 + .16 * vn(vR * vec3(30., 8., 30.)); diffuseColor.rgb = c;`,
      fEnd: 'outgoingLight += pow(1. - abs(dot(normalize(vViewPosition), normal)), 3.) * .05;' + RIM })
    this.shorts = new THREE.Mesh(sg, m); this.shorts.castShadow = this.shorts.receiveShadow = true; this.shorts.frustumCulled = false; this.shorts.userData.fighter = this; this.group.add(this.shorts)
  }

  makeFace(tex, isA) {
    const g = this.g
    this.small = ['brow', 'lash'].map(k => {
      const V = g(k + '.V'), bg = attrs(new THREE.BufferGeometry(), { uv: new THREE.BufferAttribute(g(k + '.uv'), 2), position: moving(V.length), normal: moving(V.length) }); bg.setIndex(quads(g(k + '.F')))
      const o = new THREE.Mesh(bg, weave(new THREE.MeshStandardMaterial({ map: tex[k === 'brow' ? 'brow' + this.id : 'lash'], transparent: true, depthWrite: false, side: THREE.DoubleSide, roughness: 0.9, color: isA ? '#1a1210' : k === 'brow' ? '#b0562a' : '#6a3a22' }), { key: 'small', fColor: CUT }))
      o.frustumCulled = false; o.renderOrder = 2; this.group.add(o); return { V, n: g(k + '.n'), w: g(k + '.w'), p: bg.attributes.position, m: bg.attributes.normal }
    })
    const EV = g('eyes.V'), EF = g('eyes.F'), EU = g('eyes.uv'), uv = new THREE.BufferAttribute(EU, 2)
    this.eyes = [0, 1].map(s => {
      const c = this.meta.eyes[s], f = []; for (let i = 0; i < EF.length; i += 4) if ((EV[EF[i] * 3] > 0) === (s === 0) && !(EU[EF[i] * 2] > 0.86 && EU[EF[i] * 2 + 1] < 0.14)) f.push(EF[i], EF[i + 1], EF[i + 2], EF[i + 3])
      const eg = attrs(new THREE.BufferGeometry(), { position: new THREE.BufferAttribute(EV.map((x, i) => x - c[i % 3]), 3), uv }); eg.setIndex(quads(f)); eg.computeVertexNormals()
      const o = new THREE.Mesh(eg, weave(new THREE.MeshStandardMaterial({ map: tex['eye' + this.id], roughness: 0.12, envMapIntensity: 0.6 }), { key: 'eye', fColor: CUT + ' diffuseColor.rgb *= .72;' })); o.matrixAutoUpdate = false; o.frustumCulled = false; this.group.add(o); return { o, c: new V3(...c) }
    })
  }

  makeBones(A, isA) { // the skeleton, seen through the lens, and the body as glass around it
    const g = this.g, V = g('sk.V'), s = this.sk = { V, F: A['sk.F'], bi: g('sk.bi'), bw: g('sk.bw'), p: moving(V.length), n: moving(V.length) }
    const kg = attrs(new THREE.BufferGeometry(), { position: s.p, normal: s.n, aG: new THREE.BufferAttribute(Float32Array.from(A['sk.g']), 1) }); kg.setIndex(new THREE.BufferAttribute(Uint32Array.from(s.F), 1))
    this.bones = new THREE.Mesh(kg, weave(new THREE.MeshStandardMaterial({ color: '#f3ead6', roughness: 0.45 }), { key: 'bone' + this.id, uniforms: this.u, vHead: 'attribute float aG; varying float vG;', vBody: 'vG = aG;', fHead: 'varying float vG; uniform float uStress;',
      fColor: 'if (lens() < .5) discard; float lig = step(3.5, vG) * step(vG, 4.5); ' + (isA ? 'diffuseColor.rgb = vec3(.045, .10, .30);' : 'diffuseColor.rgb = vec3(.07, .13, .16); if (vG > .5 && vG < 3.5) diffuseColor.rgb = vec3(.92, .74, .48); if (lig > .5) diffuseColor.rgb = mix(vec3(.9, .5, .4), vec3(1., .05, .02), uStress); else if (vG > 3.5 && vG < 9.5) diffuseColor.rgb = vec3(.75, .65, .6);'),
      fEnd: `float fr = pow(1. - clamp(dot(normalize(vViewPosition), normal), 0., 1.), 2.); outgoingLight += ${isA ? 'vec3(.05, .25, .9)' : 'vec3(.1, .45, .55)'} * fr * .8; ${isA ? '' : 'outgoingLight += lig * uStress * vec3(2.6, .22, .08);'}` }))
    this.glass = new THREE.Mesh(this.geo, weave(new THREE.MeshBasicMaterial({ color: '#000', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), { key: 'glass' + this.id, vHead: 'varying vec3 vNg, vVg;', vBody: 'vNg = normalize(normalMatrix * normal); vVg = (modelViewMatrix * vec4(position, 1.)).xyz;', fHead: 'varying vec3 vNg, vVg;', fColor: 'if (lens() < .5) discard;',
      fEnd: `float fr = pow(1. - abs(dot(normalize(vVg), normalize(vNg))), 2.2); outgoingLight = ${isA ? 'vec3(.07, .34, 1.)' : 'vec3(.20, .75, .62)'} * fr * .38;` }))
    this.glass.renderOrder = 5; for (const o of [this.bones, this.glass]) { o.visible = false; o.frustumCulled = false; this.group.add(o) }
  }

  // bones at a moment of a clip
  pose(clip, time) {
    const q = this.g(clip + '.q'), r = this.g(clip + '.r'), n = this.n, T = r.length / 3, f = clamp(time * this.fps, 0, T - 1), a = Math.min(Math.floor(f), T - 2), u = f - a, o = this.q, i0 = a * n * 4, i1 = i0 + n * 4
    for (let i = 0; i < n * 4; i += 4) { let x = 0; for (let k = 0; k < 4; k++) { o[i + k] = q[i0 + i + k] * (1 - u) + q[i1 + i + k] * u; x += o[i + k] ** 2 } x = 1 / Math.sqrt(x); for (let k = 0; k < 4; k++) o[i + k] *= x }
    this.root = [0, 1, 2].map(k => lerp(r[a * 3 + k], r[a * 3 + 3 + k], u)); this.clip = clip; this.frame = f; this.fk()
  }
  fk() {
    const { n, parent: p, J, qw, t, q, extra: e } = this
    for (let i = 0; i < n; i++) {
      const a = p[i]
      if (a < 0) { for (let k = 0; k < 4; k++) qw[i * 4 + k] = q[i * 4 + k]; for (let k = 0; k < 3; k++) t[i * 3 + k] = this.root[k] } else {
        qmul(qw, i * 4, qw, a * 4, q, i * 4); const x = J[i * 3] - J[a * 3], y = J[i * 3 + 1] - J[a * 3 + 1], z = J[i * 3 + 2] - J[a * 3 + 2], b = a * 4, qx = qw[b], qy = qw[b + 1], qz = qw[b + 2], w = qw[b + 3], cx = 2 * (qy * z - qz * y), cy = 2 * (qz * x - qx * z), cz = 2 * (qx * y - qy * x)
        t[i * 3] = t[a * 3] + x + w * cx + qy * cz - qz * cy; t[i * 3 + 1] = t[a * 3 + 1] + y + w * cy + qz * cx - qx * cz; t[i * 3 + 2] = t[a * 3 + 2] + z + w * cz + qx * cy - qy * cx
      }
      if (this.loose && e[i * 4 + 3] !== 1) qmul(qw, i * 4, e, i * 4, qw.slice(i * 4, i * 4 + 4), 0)
    }
  }
  // a point given in the rest pose and carried by a bone
  at(bone, v, o = new V3()) { const i = this.ix[bone] ?? bone; return o.set(v[0] - this.J[i * 3], v[1] - this.J[i * 3 + 1], v[2] - this.J[i * 3 + 2]).applyQuaternion(this.q1.fromArray(this.qw, i * 4)).add(this.v1.fromArray(this.t, i * 3)) }
  // the reverse: where a world point sits in the rest pose of a bone
  rest(bone, p) { const i = this.ix[bone] ?? bone, o = p.clone().sub(this.v1.fromArray(this.t, i * 3)).applyQuaternion(this.q1.fromArray(this.qw, i * 4).invert()); return [o.x + this.J[i * 3], o.y + this.J[i * 3 + 1], o.z + this.J[i * 3 + 2]] }
  lm(k, o) { const [b, v] = this.meta.lm[k]; return this.at(b, v, o) }
  joint(k, o = new V3()) { return o.fromArray(this.t, this.ix[k] * 3) }
  dir(bone, v, o = new V3()) { return o.set(...v).applyQuaternion(this.q1.fromArray(this.qw, this.ix[bone] * 4)) }
  // pulls a point of a bone to a target by turning the joints above it
  reach(chain, bone, local, target, steps = 6) {
    const tip = new V3(), j = new V3(), d = new Q(), a = new V3(), b = new V3(), ex = new Q(), one = new Q(); this.loose = true
    for (let s = 0; s < steps; s++) for (const [k, w] of chain) {
      this.at(bone, local, tip); if (tip.distanceToSquared(target) < 1e-7) return; this.joint(k, j); a.copy(tip).sub(j); b.copy(target).sub(j); if (a.lengthSq() < 1e-8 || b.lengthSq() < 1e-8) continue
      d.setFromUnitVectors(a.normalize(), b.normalize()).slerp(one, 1 - w); const i = this.ix[k] * 4; ex.fromArray(this.extra, i).premultiply(d).normalize().toArray(this.extra, i); this.fk()
    }
  }
  // balls that fill the body: rough solids for limbs that are pulled. Which of them move with a joint?
  balls(o = new Float32Array(this.g('ball.r').length * 3)) { const c = this.g('ball.c'), b = this.g('ball.b'), { J, qw, t } = this; for (let i = 0; i < b.length; i++) { const k = b[i] * 3, a = b[i] * 4, x = c[i * 3] - J[k], y = c[i * 3 + 1] - J[k + 1], z = c[i * 3 + 2] - J[k + 2], qx = qw[a], qy = qw[a + 1], qz = qw[a + 2], w = qw[a + 3], cx = 2 * (qy * z - qz * y), cy = 2 * (qz * x - qx * z), cz = 2 * (qx * y - qy * x); o[i * 3] = t[k] + x + w * cx + qy * cz - qz * cy; o[i * 3 + 1] = t[k + 1] + y + w * cy + qz * cx - qx * cz; o[i * 3 + 2] = t[k + 2] + z + w * cz + qx * cy - qy * cx } return o }
  below(joint) { const r = this.ix[joint], k = new Uint8Array(this.n); for (let i = 0; i < this.n; i++) k[i] = i === r || (this.parent[i] >= 0 && k[this.parent[i]]) ? 1 : 0; return Array.from(this.g('ball.b'), b => k[b]) }
  free() { if (!this.loose) return; this.extra.fill(0); for (let i = 3; i < this.extra.length; i += 4) this.extra[i] = 1; this.loose = false; this.fk() }

  skin() {
    const { n, J, qw, t, M, V, Rv, P, N, bi, bw, nv, nb } = this, dk = this.g(this.clip + '.dk'), D = this.g(this.clip + '.d'); let k = 0; while (k < dk.length - 2 && this.frame >= dk[k + 1]) k++
    const u = clamp((this.frame - dk[k]) / (dk[k + 1] - dk[k])), o0 = k * nv * 3, o1 = o0 + nv * 3; for (let i = 0; i < nv * 3; i++) Rv[i] = V[i] + D[o0 + i] * (1 - u) + D[o1 + i] * u
    const ei = this.g('exi'), E = this.g('ex'), ne = ei.length; for (let e = 0; e < 3; e++) { const w = this.ex[e]; if (w) for (let i = 0; i < ne; i++) { const v = ei[i] * 3, j = (e * ne + i) * 3; Rv[v] += E[j] * w; Rv[v + 1] += E[j + 1] * w; Rv[v + 2] += E[j + 2] * w } }
    for (let i = 0; i < n; i++) {
      const a = i * 4, x = qw[a], y = qw[a + 1], z = qw[a + 2], w = qw[a + 3], m = i * 12; M[m] = 1 - 2 * (y * y + z * z); M[m + 1] = 2 * (x * y - w * z); M[m + 2] = 2 * (x * z + w * y); M[m + 4] = 2 * (x * y + w * z); M[m + 5] = 1 - 2 * (x * x + z * z); M[m + 6] = 2 * (y * z - w * x); M[m + 8] = 2 * (x * z - w * y); M[m + 9] = 2 * (y * z + w * x); M[m + 10] = 1 - 2 * (x * x + y * y)
      for (let r = 0; r < 3; r++) M[m + r * 4 + 3] = t[i * 3 + r] - M[m + r * 4] * J[i * 3] - M[m + r * 4 + 1] * J[i * 3 + 1] - M[m + r * 4 + 2] * J[i * 3 + 2]
    }
    for (let v = 0; v < nv; v++) {
      const x = Rv[v * 3], y = Rv[v * 3 + 1], z = Rv[v * 3 + 2]; let px = 0, py = 0, pz = 0
      for (let c = v * 4; c < v * 4 + 4; c++) { const w = bw[c]; if (!w) continue; const m = bi[c] * 12; px += w * (M[m] * x + M[m + 1] * y + M[m + 2] * z + M[m + 3]); py += w * (M[m + 4] * x + M[m + 5] * y + M[m + 6] * z + M[m + 7]); pz += w * (M[m + 8] * x + M[m + 9] * y + M[m + 10] * z + M[m + 11]) }
      P[v * 3] = px / 255; P[v * 3 + 1] = py / 255; P[v * 3 + 2] = pz / 255
    }
    N.fill(0); addQuads(P, N, this.F, 0); if (this.SF) addQuads(P, N, this.SF, nb); unit(N)
    const pa = this.pos.array, na = this.nor.array, vid = this.vid; for (let i = 0; i < vid.length; i++) { const v = vid[i] * 3, j = i * 3; pa[j] = P[v]; pa[j + 1] = P[v + 1]; pa[j + 2] = P[v + 2]; na[j] = N[v]; na[j + 1] = N[v + 1]; na[j + 2] = N[v + 2] } this.pos.needsUpdate = this.nor.needsUpdate = true
    if (this.shorts) { this.sp.array.set(P.subarray(nb * 3)); this.sn.array.set(N.subarray(nb * 3)); this.sp.needsUpdate = this.sn.needsUpdate = true }
    for (const s of this.small) { // brows and lashes ride on the nearest skin
      const p = s.p.array, nn = s.m.array, h = this.ix.head * 12
      for (let i = 0; i < p.length / 3; i++) {
        let x = s.V[i * 3], y = s.V[i * 3 + 1], z = s.V[i * 3 + 2] + 0.0006; for (let c = 0; c < 3; c++) { const v = s.n[i * 3 + c] * 3, w = s.w[i * 3 + c]; x += (Rv[v] - V[v]) * w; y += (Rv[v + 1] - V[v + 1]) * w; z += (Rv[v + 2] - V[v + 2]) * w }
        for (let r = 0; r < 3; r++) { p[i * 3 + r] = M[h + r * 4] * x + M[h + r * 4 + 1] * y + M[h + r * 4 + 2] * z + M[h + r * 4 + 3]; nn[i * 3 + r] = N[s.n[i * 3] * 3 + r] }
      } s.p.needsUpdate = s.m.needsUpdate = true
    }
    const hq = new Q().fromArray(qw, this.ix.head * 4), inv = hq.clone().invert(), one = new V3(1, 1, 1)
    for (const { o, c } of this.eyes) { const w = this.at('head', [c.x, c.y, c.z]), d = this.gaze.clone().sub(w).applyQuaternion(inv).normalize(); o.matrix.compose(w, hq.clone().multiply(new Q().setFromEuler(new THREE.Euler(clamp(-Math.asin(d.y), -0.35, 0.35), clamp(Math.atan2(d.x, d.z), -0.5, 0.5), 0, 'YXZ'))), one) }
    if (this.bones.visible) {
      const s = this.sk, p = s.p.array, nn = s.n.array
      for (let v = 0; v < p.length / 3; v++) { const x = s.V[v * 3], y = s.V[v * 3 + 1], z = s.V[v * 3 + 2]; p[v * 3] = p[v * 3 + 1] = p[v * 3 + 2] = 0; for (let c = v * 2; c < v * 2 + 2; c++) { const w = s.bw[c], m = s.bi[c] * 12; if (w) for (let r = 0; r < 3; r++) p[v * 3 + r] += w * (M[m + r * 4] * x + M[m + r * 4 + 1] * y + M[m + r * 4 + 2] * z + M[m + r * 4 + 3]) } }
      nn.fill(0); addTris(p, nn, s.F); unit(nn); s.p.needsUpdate = s.n.needsUpdate = true
    }
  }
}
function addQuads(P, N, F, off) {
  for (let i = 0; i < F.length; i += 4) {
    const a = (F[i] + off) * 3, b = (F[i + 1] + off) * 3, c = (F[i + 2] + off) * 3, d = (F[i + 3] + off) * 3, ux = P[c] - P[a], uy = P[c + 1] - P[a + 1], uz = P[c + 2] - P[a + 2], vx = P[d] - P[b], vy = P[d + 1] - P[b + 1], vz = P[d + 2] - P[b + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx
    N[a] += x; N[a + 1] += y; N[a + 2] += z; N[b] += x; N[b + 1] += y; N[b + 2] += z; N[c] += x; N[c + 1] += y; N[c + 2] += z; N[d] += x; N[d + 1] += y; N[d + 2] += z
  }
}
function addTris(P, N, F) {
  for (let i = 0; i < F.length; i += 3) {
    const a = F[i] * 3, b = F[i + 1] * 3, c = F[i + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx
    N[a] += x; N[a + 1] += y; N[a + 2] += z; N[b] += x; N[b + 1] += y; N[b + 2] += z; N[c] += x; N[c + 1] += y; N[c + 2] += z
  }
}
function unit(N) { for (let i = 0; i < N.length; i += 3) { const l = 1 / (Math.sqrt(N[i] * N[i] + N[i + 1] * N[i + 1] + N[i + 2] * N[i + 2]) || 1); N[i] *= l; N[i + 1] *= l; N[i + 2] *= l } }
