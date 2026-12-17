import * as THREE from 'three'
import skinA from './tex/skinA.webp'
import skinD from './tex/skinD.webp'
import normal from './tex/normal.webp'
import browA from './tex/browA.webp'
import browD from './tex/browD.webp'
import lash from './tex/lash.webp'
import eyeA from './tex/eyeA.webp'
import eyeD from './tex/eyeD.webp'
export async function loadTex(aniso = 8) {
  const l = new THREE.TextureLoader(), o = {}
  await Promise.all(Object.entries({ skinA, skinD, normal, browA, browD, lash, eyeA, eyeD }).map(async ([k, u]) => { const t = await l.loadAsync(u); if (k !== 'normal') t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; o[k] = t })); return o
}
