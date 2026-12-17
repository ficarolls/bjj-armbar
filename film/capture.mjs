// Films the real page (dist/index.html) frame by frame, used by a real pointer, for the last part of the film.
// node film/capture.mjs   writes film/out/ui/<frame>.jpg, track.json (the finger) and sounds.json
import { chromium } from 'playwright-core'
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'), dir = join(root, 'film/out/ui'), FPS = 60, { UI } = JSON.parse(readFileSync(join(root, 'film/out/plan.json'))); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force-color-profile=srgb'] }), page = await browser.newPage({ viewport: { width: 360, height: 640 }, deviceScaleFactor: 3 })
page.on('pageerror', e => console.log('[pageerror]', e.stack.slice(0, 600)))
await page.goto(pathToFileURL(join(root, 'dist/index.html')).href); await page.waitForSelector('body.ready'); await page.evaluate(() => document.fonts.ready)
await page.addStyleTag({ content: '*,*::before,*::after{transition:none!important}' })
await page.evaluate(() => { demo.hold = true; demo.sounds = []; demo.sfx.log = (n, g) => demo.sounds.push([n, g]); for (let i = 0; i < 260; i++) demo.tick(1 / 60) })
const ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x) }, mix = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u], joint = (f, k) => page.evaluate(([f, k]) => demo.screen(demo.F[f].joint(k)).slice(0, 2), [f, k]), mid = async s => { const b = await page.locator(s).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2] }
// what the finger does: [from, to, path(u), down at from, up at to]
let hand = [300, 470], track = {}, sounds = [], down = false, act = null
const acts = [
  { a: 0.15, b: 0.85, async go() { const s = [300, 330]; return u => mix(s, [96, 306], ease(u)) } },
  { a: 1.15, b: 1.75, async go() { const s = await joint('D', 'lowerarm_l'); return u => mix(s, [s[0] + 110, s[1] - 92], ease(u * 1.25)) } },
  { a: 2.15, b: 2.22, async go() { const s = await mid('#xray'); return () => s } },
  { a: 2.45, b: 3.0, async go() { const s = await page.evaluate(() => [demo.lens.x, demo.lens.y]); return u => mix(s, [s[0] - 60, s[1] + 34], Math.sin(u * Math.PI)) }, lens: true },
  { a: 3.08, b: 3.14, async go() { const s = await mid('#xray'); return () => s } },
  { a: 3.4, b: 4.0, async go() { const s = await mid('#knot'), b = await page.locator('#belt').boundingBox(); return u => [s[0] + (b.x + b.width * 0.93 - s[0]) * ease(u), s[1]] } },
  { a: 4.45, b: 5.2, async go() { const s = await joint('A', 'calf_l'); return u => mix(s, [s[0] - 112, s[1] - 20], ease(u * 1.1)) } },
  { a: 6.1, b: 6.17, async go() { const s = await mid('#eyes'); return () => s } },
  { a: 6.4, b: 6.47, async go() { const s = await mid('#play'); return () => s } },
]
const F0 = Math.round(UI[0] * FPS), F1 = Math.round(UI[1] * FPS); let goal = null, from = hand, t0 = 0
for (let f = F0; f < F1; f++) {
  const t = f / FPS - UI[0]
  if (!act) { const n = acts[0]; if (n) { if (!goal) { from = hand; t0 = t; goal = (await n.go())(0) } hand = mix(from, goal, ease((t - t0) / Math.max(0.05, n.a - t0 - 0.02))); if (t >= n.a) { act = acts.shift(); act.path = await act.go(); hand = act.path(0); await page.mouse.move(...hand); await page.mouse.down(); down = true; goal = null } } }
  else { hand = act.path((t - act.a) / (act.b - act.a)); if (t >= act.b) { await page.mouse.up(); down = false; act = null } }
  if (act || f % 2 === 0) await page.mouse.move(...hand)
  const s = await page.evaluate(() => { demo.tick(1 / 60); demo.draw(); return demo.sounds.splice(0) }); for (const [n, g] of s) sounds.push([+(f / FPS).toFixed(3), n, g])
  await page.screenshot({ path: join(dir, f + '.jpg'), type: 'jpeg', quality: 93 }); track[f] = acts.length || act ? [hand[0] * 3, hand[1] * 3, down ? 1 : 0] : null; if ((f - F0) % 60 === 0) console.log(t.toFixed(1) + ' s')
}
writeFileSync(join(dir, 'track.json'), JSON.stringify(track)); writeFileSync(join(dir, 'sounds.json'), JSON.stringify(sounds)); await browser.close(); console.log('frames', F1 - F0, 'sounds', sounds.length)
