// npm test: builds the page, opens it in Chrome and uses it like a person does: mouse, finger, keyboard.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import { chromium } from 'playwright-core'
import { AxeBuilder } from '@axe-core/playwright'
await import('./build.mjs')
const html = await readFile('dist/index.html', 'utf8'), url = pathToFileURL('dist/index.html').href, errors = []
assert.match(html, /<html lang="en">/); assert.doesNotMatch(html, /\p{Script=Cyrillic}/u)
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] })
async function open(width, height, more = {}, init) {
  const context = await browser.newContext({ viewport: { width, height }, ...more }), page = await context.newPage(); page.setDefaultTimeout(60000)
  page.on('pageerror', e => errors.push(e.stack)); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) }); page.on('request', r => { if (!/^(file|data|blob):/.test(r.url())) errors.push('network: ' + r.url()) })
  if (init) await page.addInitScript(init); await page.goto(url); return page
}
const ready = async p => { await p.waitForSelector('body.ready'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1500) }
const is = (p, f, arg) => p.evaluate(f, arg), until = (p, f, arg) => p.waitForFunction(f, arg, { timeout: 30000 }), pressed = (p, id) => p.getAttribute(id, 'aria-pressed')
const audit = async p => { const { violations } = await new AxeBuilder({ page: p }).analyze(); assert.deepEqual(violations.map(v => [v.id, v.nodes[0].failureSummary, v.nodes[0].target]), []) }
// every control stays inside the window, no two overlap, no text is cut
const layout = async p => { const bad = await is(p, () => { const r = [...document.querySelectorAll('header h1, .tools > *, #card button, #card, #play, #belt')].filter(e => e.getClientRects().length && getComputedStyle(e).opacity !== '0').map(e => [e.id || e.textContent.trim(), e.getBoundingClientRect(), e]), out = []
  for (const [n, a, e] of r) { if (a.left < -1 || a.top < -1 || a.right > innerWidth + 1 || a.bottom > innerHeight + 1) out.push(n + ' outside'); if (e.matches('#card button, h1') && e.scrollWidth > e.clientWidth + 1) out.push(n + ' text is cut') }
  for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const [n, a, e] = r[i], [m, b, f] = r[j]; if (!e.contains(f) && !f.contains(e) && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) out.push(n + ' over ' + m) } return out }); assert.deepEqual(bad, [], JSON.stringify(p.viewportSize())) }
// a point of the screen where a limb is really under the finger
const spot = (p, who, re) => is(p, ([who, re]) => { const R = new RegExp(re), g = innerWidth > 800 ? 14 : 9, hit = []; for (let y = 70; y < innerHeight - 70; y += g) for (let x = 10; x < innerWidth - 10; x += g) if (document.elementFromPoint(x, y)?.id === 'gl') { const h = demo.touch(x, y); if (h && h.f.id === who && R.test(h.bone)) hit.push([x, y]) } let best = null, top = -1; for (const a of hit) { const n = hit.filter(b => Math.hypot(a[0] - b[0], a[1] - b[1]) < g * 2.3).length; if (n > top) { top = n; best = a } } return best }, [who, re])
const drag = async (p, a, b, up = true) => { await p.mouse.move(...a); await p.mouse.down(); for (let i = 1; i <= 8; i++) { await p.mouse.move(a[0] + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * i / 8); await p.waitForTimeout(16) } if (up) await p.mouse.up() }

try {
  // ---- mouse
  const p = await open(1440, 900, {}, () => { window.events = []; window.goatcounter = { count: e => events.push(e) } }); await ready(p); await audit(p); await layout(p)
  const az = await is(p, () => demo.cam.az); await drag(p, [1250, 300], [1370, 310]); assert.ok(Math.abs(await is(p, () => demo.cam.az) - az) > 8, 'the mat does not turn the view')
  await p.mouse.move(900, 300); await p.mouse.wheel(0, -400); assert.ok(await is(p, () => demo.cam.zoom) > 1.2, 'the wheel does not zoom'); await p.click('#reset'); await p.waitForTimeout(1500)
  let a = await spot(p, 'D', '^(lowerarm|fa)'); await drag(p, a, [a[0] + 90, a[1] - 120], false); await p.waitForTimeout(120); const gave = await is(p, () => demo.S.tug.off.length()); assert.ok(gave > 0.08, 'an arm does not follow the hand'); await p.mouse.up(); await until(p, () => demo.S.tug === null)
  await is(p, () => demo.seek(7.5)); await p.waitForTimeout(1500); a = await spot(p, 'D', '(lowerarm|fa\\d|hand|middle)_.*r$'); assert.ok(a, 'the caught arm is hidden'); await drag(p, a, [a[0] + 90, a[1] - 120], false); await p.waitForTimeout(120); assert.ok(await is(p, () => demo.S.tug.off.length()) < 0.05, 'a caught arm must not come out'); await p.mouse.up(); await until(p, () => demo.S.tug === null)
  await is(p, () => demo.seek(9.75)); await p.waitForTimeout(1800); assert.equal(await is(p, () => demo.S.step), 4); assert.ok(await is(p, () => demo.F.angle()) > 174, 'the arm is not straight'); a = await spot(p, 'A', '^(calf|thigh)_l'); await drag(p, a, [a[0] - 190, a[1] - 60]); await until(p, () => demo.S.k === 1); assert.equal(await p.innerText('#title'), 'He’s out'); assert.ok(await is(p, () => demo.F.angle()) < 110, 'the elbow did not get out'); await layout(p); await audit(p)
  for (const id of ['hips', 'thumb', 'knees']) { await p.click(`[data-m=${id}]`); await until(p, id => demo.S.m === id && demo.S.k === 1, id); assert.ok((await p.innerText('#text')).length > 20); assert.ok(await is(p, () => demo.F.angle()) < 140) } await p.click('[data-m=knees]'); await until(p, () => demo.S.m === null)
  console.log('Mouse: turn, zoom, pull, caught arm, mistakes OK')
  // ---- the belt, the details, the buttons
  const b = await p.locator('#belt').boundingBox(); for (let i = 0; i < 5; i++) { await drag(p, [b.x + b.width * (i + 0.2) / 5, b.y + 30], [b.x + b.width * (i + 0.7) / 5, b.y + 30]); await until(p, i => demo.S.step === i, i); await layout(p); const n = await p.locator('#points button').count(); assert.equal(n, 3); for (let k = 0; k < n; k++) { await p.locator('#points button').nth(k).click(); await until(p, () => demo.S.to === null); assert.equal(await pressed(p, `#points button:nth-child(${k + 1})`), 'true'); assert.equal(await is(p, () => demo.S.step), i, 'a detail left its step'); await layout(p) } }
  await p.click('#xray'); await p.mouse.move(800, 420); await p.waitForTimeout(900); assert.ok(await is(p, () => demo.lens.r > 100 && Math.abs(demo.lens.x - 800) < 6 && demo.F.D.bones.visible)); await p.click('#xray'); await until(p, () => !demo.F.D.bones.visible)
  await p.click('#eyes'); await p.waitForTimeout(500); assert.ok(await is(p, () => demo.st.cam.position.y < 0.6 && demo.st.cam.fov > 70)); await p.click('#eyes'); await p.click('#slow'); assert.equal(await pressed(p, '#slow'), 'true'); await p.click('#slow'); await p.click('#mute'); assert.equal(await pressed(p, '#mute'), 'true')
  await p.keyboard.press('Home').catch(() => {}); await is(p, () => demo.seek(0)); await p.click('#play'); await until(p, () => demo.S.t > 1); await p.click('#play'); const t1 = await is(p, () => demo.S.t); await p.waitForTimeout(300); assert.equal(await is(p, () => demo.S.t), t1); await is(p, () => demo.seek(9.2)); await p.click('#play'); await until(p, () => /taps/.test(document.querySelector('#say').textContent)); await until(p, () => !demo.S.play)
  console.log('Belt, 15 details, X-ray, eyes, slow, mute, play OK')
  // ---- keyboard only
  await p.focus('#gl'); const a0 = await is(p, () => demo.cam.azTo); await p.keyboard.press('ArrowRight'); assert.ok(await is(p, () => demo.cam.azTo) !== a0); await p.focus('#belt'); await p.keyboard.press('Home'); assert.equal(await is(p, () => demo.S.t), 0); await p.keyboard.press('PageUp'); await until(p, () => demo.S.step === 1); await p.keyboard.press('End'); await until(p, () => demo.S.step === 4); assert.match(await p.getAttribute('#belt', 'aria-valuetext'), /Black belt/)
  const seen = new Set(); await p.focus('#gl'); for (let i = 0; i < 16; i++) { await p.keyboard.press('Tab'); seen.add(await is(p, () => { const e = document.activeElement; if (e !== document.body && getComputedStyle(e).outlineStyle === 'none') throw Error('no focus ring on ' + e.id); return e.id || e.dataset.m || e.parentElement?.id })) } for (const id of ['xray', 'eyes', 'slow', 'mute', 'reset', 'points', 'knees', 'play', 'belt']) assert.ok(seen.has(id), 'Tab does not reach ' + id)
  for (const [width, height] of [[320, 568], [360, 640], [390, 844], [430, 932], [667, 375], [844, 390], [768, 1024], [1024, 768], [1280, 720], [1920, 1080]]) { await p.setViewportSize({ width, height }); for (const t of [0.3, 3, 4.9, 7.5, 9.75]) { await is(p, t => demo.seek(t), t); await p.waitForTimeout(140); await layout(p) } await is(p, () => demo.wrong('knees')); await p.waitForTimeout(140); await layout(p) }
  await p.waitForFunction(() => events.length > 25); await p.waitForTimeout(4000); const sent = await is(p, () => events.map(e => e.path)); assert.equal(sent.length, new Set(sent).size, 'an action is counted twice'); for (const e of ['turned', 'pulled-his-arm', 'pulled-your-leg', 'mistake-knees', 'belt-black', 'x-ray', 'your-eyes', 'play', 'tapped', 'stayed-30-seconds']) assert.ok(sent.includes('armbar-' + e), 'not counted: ' + e)
  console.log(`Keyboard, ten window sizes and ${sent.length} counted actions OK`); await p.context().close()
  // ---- fingers
  const t = await open(390, 844, { hasTouch: true, isMobile: true, deviceScaleFactor: 2 }); await ready(t); const cdp = await t.context().newCDPSession(t), touch = (type, ...pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) })
  await touch('touchStart', [150, 120], [240, 120]); for (let i = 1; i <= 8; i++) await touch('touchMove', [150 - i * 9, 120], [240 + i * 9, 120]); await touch('touchEnd'); assert.ok(await is(t, () => demo.cam.zoom) > 1.6, 'pinch does not zoom'); await t.tap('#reset'); await t.waitForTimeout(1500)
  a = await spot(t, 'D', '^(lowerarm|fa)'); await touch('touchStart', a); for (let i = 1; i <= 8; i++) await touch('touchMove', [a[0] + i * 8, a[1] - i * 8]); await t.waitForTimeout(100); assert.ok(await is(t, () => demo.S.tug.off.length()) > 0.05, 'a finger does not pull an arm'); await touch('touchEnd')
  await t.tap('#xray'); await t.waitForTimeout(800); const l = await is(t, () => [demo.lens.x, demo.lens.y]); await touch('touchStart', l); for (let i = 1; i <= 8; i++) await touch('touchMove', [l[0] - i * 7, l[1] - i * 7]); await touch('touchEnd'); await t.waitForTimeout(500); assert.ok(await is(t, l => Math.hypot(demo.lens.x - l[0], demo.lens.y - l[1]), l) > 50, 'a finger does not move the lens'); await audit(t); console.log('Fingers: pinch, pull, lens OK'); await t.context().close()
  // ---- inside a post on X: a square frame without forms, on another site
  for (const size of [270, 320, 350, 516, 598]) {
    const context = await browser.newContext({ viewport: { width: size, height: size } }), post = await context.newPage(), src = 'http://demo.test/?play'; post.on('pageerror', e => errors.push(e.stack))
    await context.route('**/*', r => r.fulfill({ contentType: 'text/html', body: r.request().url() === src ? html : `<!doctype html><title>Post</title><iframe src="${src}" sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox" style="width:100vw;height:100vh;border:0;position:fixed;inset:0"></iframe>` }))
    await post.goto('http://post.test/'); const f = await (await post.waitForSelector('iframe')).contentFrame(); await f.waitForSelector('body.ready'); f.viewportSize = () => ({ size }); for (const t of [0.3, 4.9, 9.75]) { await f.evaluate(t => demo.seek(t), t); await f.waitForTimeout(200); await layout(f) } await f.click('#play'); await f.waitForTimeout(200); await f.click('#xray'); await context.close()
  }
  console.log('Inside a post: five sizes OK')
  // ---- calm motion and no 3D
  const r = await open(1280, 720, { reducedMotion: 'reduce' }); await r.waitForSelector('body.ready'); await r.click('#points button:nth-child(2)'); await r.waitForTimeout(200); assert.ok(await is(r, () => Math.abs(demo.S.t - 1.85) < 0.05)); await r.context().close()
  const before = errors.length, w = await open(390, 844, {}, () => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...o) { return /webgl/.test(k) ? null : g.call(this, k, ...o) } }); await w.waitForSelector('#sorry', { state: 'visible' }); assert.ok(await w.isHidden('footer')); errors.length = before; await w.context().close(); console.log('Reduced motion and the message without WebGL OK')
  assert.deepEqual(errors, [])
} finally { await browser.close() }
