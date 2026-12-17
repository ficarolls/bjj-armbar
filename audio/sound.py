"""Mixes the sound of the film: voice, music and effects on the clock of src/plan.js.
Usage: node tools/plan.mjs && python audio/sound.py film/out/sound.wav [music file]"""
import sys, json, pathlib
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfilt, resample_poly
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import synth as S
SR = S.SR; P = json.load(open('film/out/plan.json')); C, V, B, DUR = P['CUT'], P['VOICE'], P['B'], P['DUR']; N = int(DUR * SR)
def load(f):
    x, r = sf.read(f, always_2d=True); x = x.T if x.shape[1] == 2 else np.stack([x[:, 0]] * 2)
    return np.stack([resample_poly(c, SR, r) for c in x]) if r != SR else x
fx, vo = np.zeros((2, N)), np.zeros((2, N))
def put(bus, x, t, g=1., pan=0.):
    x = np.atleast_2d(x); x = np.repeat(x, 2, 0) if len(x) == 1 else x; i = int(t * SR); a = max(0, -i); i = max(0, i); n = min(x.shape[1] - a, N - i)
    if n > 0: bus[:, i:i + n] += x[:, a:a + n] * g * np.array([[np.sqrt(1 - max(0, pan))], [np.sqrt(1 + min(0, pan))]])
eq = butter(2, 85, 'high', fs=SR, output='sos')
for k, t in V.items():
    x = load(f'audio/work/voice/{k}.wav')[0]; x = sosfilt(eq, x); e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same')) + 1e-5; x = x * np.minimum(1.9, (.11 / e) ** .32); x /= np.abs(x).max(); put(vo, S.room(x, .16, .035, 6000), t, .82)
W = {l['id']: l['words'] for l in json.load(open('src/lines.json'))}; at = lambda k, i: V[k] + W[k][i][1]
q = lambda n: n * B
# ---- the first seconds: three slaps
for i, t in enumerate(P['TAPS']): put(fx, S.tap(1.1), t, .95); put(fx, S.slam(1.1), t, .34 + .1 * i)
put(fx, S.riser(1.5), C['title'] - 1.5, .30); put(fx, S.slam(), C['title'], .95)
for i in range(6): put(fx, S.stitch(), C['title'] + .05 + i * .045, .5, (i - 2.5) / 4)
for i in range(5): put(fx, S.dye(.5), q(12 + .75 * i) - .05, .30, (i - 2) / 3)
put(fx, S.rewind(C['white'] - 5.9), 5.75, .42); put(fx, S.whip(), C['white'] - .18, .6)
for k in ('blue', 'purple', 'brown', 'black'): put(fx, S.dye(1.2), C[k] - .18, .50); put(fx, S.slam(1.2), C[k], .34)
for k in ('ankles', 'pull', 'wrist', 'elbow', 'chest', 'hip', 'back', 'squeeze', 'thumb', 'seat'): put(fx, S.whip(.28), C[k] - .13, .26, .3 if len(k) % 2 else -.3)
# ---- words do what they say
for i in range(4): put(fx, S.stitch(), V['white'] + .95 + i * .06, .45, (i - 1.5) / 3)
t = at('white', 11); put(fx, S.stretch(.6), t - .1, .45); put(fx, S.slam(.9), t + .45, .45); put(fx, S.grab(.3), t, .6)
t = V['blue'] + 1.1; put(fx, S.whip(), t + .05, .5, -.5); put(fx, S.whip(), t + .05, .5, .5); put(fx, S.slam(.9), t + .34, .6); put(fx, S.grab(), C['wrist'] + .25, .8); put(fx, S.grab(), C['elbow'] + .4, .8); put(fx, S.tap(.7), at('blue', 18), .35)
for i in range(4): put(fx, S.whip(.22), V['purple'] + .15 + i * .07, .28, (i - 1.5) / 3)
put(fx, S.tap(.8), C['hip'] + .42, .4); put(fx, S.dye(1.5), C['turn'] + .05, .5); put(fx, S.grab(.3), at('purple', 15), .7)
t = V['brown'] + 1.55; [put(fx, S.whip(.5), t + .12 + i * .09, .42, .6 - i * .4) for i in range(4)]; [put(fx, S.stitch(), t + .75 + i * .09, .5, .4 - i * .27) for i in range(4)]; put(fx, S.grab(.3), at('brown', 10), .8); put(fx, S.stretch(.7), at('brown', 10), .25)
put(fx, S.tick(), at('black1', 3), .5); put(fx, S.lens(.6), C['seat'] + .1, .4); put(fx, S.stretch(1.3), C['lift'] + .1, .7); put(fx, S.riser(1.3), C['lift'] - .5, .38); put(fx, S.slam(1.6), C['lift'] + .98, .85)
# ---- inside the elbow
put(fx, S.lens(1.2), C['xray'], .75); [put(fx, S.heart(), C['xray'] + .9 + i * 2 * B, .55) for i in range(8)]
put(fx, S.dye(.5), at('xray1', 2), .35); put(fx, S.dye(.5), at('xray1', 6), .35); put(fx, S.stretch(1.3), at('xray1', 10), .55); put(fx, S.lens(.5), C['lig'] + .8, .35); put(fx, S.stretch(.9), at('xray2', 4), .6)
for t in P['TAPS2']: put(fx, S.tap(1.1), t, .9); put(fx, S.slam(.8), t, .22)
# ---- mistakes
for k in ('miss1', 'miss2', 'miss3'): put(fx, S.buzz(), C[k] + .04, .55); put(fx, S.slam(.8), C[k], .32); put(fx, S.slip(), C[k] + .45, .55)
for k in ('miss2', 'miss3', 'safe'): put(fx, S.rewind(.42), C[k] - .40, .34)
put(fx, S.slam(1.6), C['safe'], .40); put(fx, S.stretch(1.4), C['safe'] + .5, .28); put(fx, S.tap(), P['TAP3'], .85); put(fx, S.whip(), P['TAP3'] + .12, .4); put(fx, S.up(), P['TAP3'] + .55, .25)
# ---- the page: sounds of real touches, written down by film/capture.mjs
try:
    for t, k, g in json.load(open('film/out/ui/sounds.json')): put(fx, getattr(S, k)(), t, g)
except FileNotFoundError: print('no page sounds yet')
put(fx, S.whip(), C['demo'] - .12, .5); put(fx, S.riser(1.4), C['end'] - 1.4, .35); put(fx, S.slam(2.2), C['end'], .85)
for i in range(6): put(fx, S.tap(.6), C['end'] + .12 + .5 + i * .07, .30, (i - 2.5) / 4)
# ---- music under the voice
out = vo + fx
if len(sys.argv) > 2:
    src = load(sys.argv[2]); off = .019; m = np.zeros((2, N)); f = int(.012 * SR)
    # the track is cut on its beats to fit the scenes: [beat of the film, beat of the track]
    ARR = [(0, 6), (10, 16), (58, 104), (82, 76), (102, 96), (118, 64), (125, 128), (155, 158)]
    for (a, x), (b, _) in zip(ARR, ARR[1:]):
        n = int(q(b - a) * SR) + f; i = int((x * B + off) * SR); y = src[:, i:i + n].copy(); y = np.pad(y, ((0, 0), (0, n - y.shape[1]))); r = np.linspace(0, 1, f); y[:, :f] *= r if a else 1; y[:, -f:] *= r[::-1]; j = int(q(a) * SR); k = min(n, N - j); m[:, j:j + k] += y[:, :k]
    mt = pyln.Meter(SR); m *= 10 ** ((-17.5 - mt.integrated_loudness(m.T)) / 20)
    e = np.abs(vo).max(0); k = int(.05 * SR); e = np.convolve(e, np.ones(k) / k, 'same'); g = np.where(e > .02, 1., 0.); a = np.ones(int(.16 * SR)) / int(.16 * SR); g = np.convolve(g, a, 'same'); mid = sosfilt(butter(2, [350, 4200], 'band', fs=SR, output='sos'), m)
    m = m * (1 - .42 * g) - mid * .62 * g * (1 - .42 * g); out = vo + fx * (1 - .38 * g); t = np.arange(N) / SR; seg = lambda a, b, f=.12: np.clip((t - a) / f, 0, 1) * np.clip((b - t) / f, 0, 1)
    m *= 1 - .55 * seg(C['xray'] + .1, C['miss1'] - .05) - .45 * seg(C['safe'] + .05, C['demo'] - .1); m *= np.clip((DUR - t) / 1.6, 0, 1) ** .7; out = out + m
band = butter(4, [300, 3400], 'band', fs=SR, output='sos'); bv, bo = sosfilt(band, vo.mean(0)), sosfilt(band, (out - vo).mean(0))
for l in json.load(open('src/lines.json')):  # how far the voice stands above everything else, in the band of speech
    k = np.concatenate([np.arange(int((V[l['id']] + a) * SR), int((V[l['id']] + b) * SR)) for _, a, b in l['words']]); k = k[k < N]; print(l['id'], 'voice over the rest: %.0f dB' % (10 * np.log10((bv[k] ** 2).mean() / (bo[k] ** 2).mean())), end=' | ')
print(); mt = pyln.Meter(SR); out *= 10 ** ((-14 - mt.integrated_loudness(out.T)) / 20); pk = np.abs(out).max(0); w = int(.004 * SR); from scipy.ndimage import maximum_filter1d, uniform_filter1d
g = np.minimum(1, .89 / np.maximum(maximum_filter1d(pk, w * 2 + 1), 1e-6)); out *= uniform_filter1d(g, w); out = np.clip(out, -.95, .95); sf.write(sys.argv[1], out.T, SR, subtype='PCM_24'); print('LUFS', round(mt.integrated_loudness(out.T), 2), 'peak', round(float(np.abs(out).max()), 3), 'seconds', round(N / SR, 2))
