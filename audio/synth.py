"""All sounds of the film and of the page, made from noise and sine waves. No samples.
Usage: python audio/synth.py <out folder>   writes the short sounds of the page as mp3"""
import sys, pathlib, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
noise = lambda d: rng.standard_normal(int(d * SR))
def filt(x, lo=None, hi=None, o=2):
    if lo and hi: return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
    return sosfilt(butter(o, lo or hi, 'high' if lo else 'low', fs=SR, output='sos'), x)
def sweep(x, f, q=1.2):  # band-pass whose centre follows f (Hz per sample), state-variable filter
    lo = bp = 0.; out = np.empty(len(x)); g = 2 * np.sin(np.pi * np.minimum(f, SR / 6.5) / SR)
    for i in range(len(x)): lo += g[i] * bp; hi = x[i] - lo - bp / q; bp += g[i] * hi; out[i] = bp
    return out
env = lambda d, a, p=5.: np.minimum(1, T(d) / a) * np.exp(-T(d) * p / d)
norm = lambda x, v=.9: x / (np.abs(x).max() + 1e-9) * v
def sine(f, d): return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, len(T(d)))) / SR)
def room(x, d=.35, mix=.18, hi=5000): ir = filt(noise(d), 200, hi) * np.exp(-T(d) * 11 / d * .6); y = fftconvolve(x, ir)[:len(x) + int(d * SR)]; return np.pad(x, (0, len(y) - len(x))) + mix * norm(y, np.abs(x).max())
def tap(h=1.):  # an open palm on a body over a foam mat
    d = .42; slap = filt(noise(d), 700, 6500) * np.exp(-T(d) * 95) + .5 * filt(noise(d), 1800, 9000) * np.exp(-((T(d) - .006) / .003) ** 2); body = sine(62 + 95 * np.exp(-T(d) * 42), d) * np.exp(-T(d) * 17); cloth = filt(noise(d), 200, 900) * np.exp(-T(d) * 30)
    return norm(room(norm(slap) * .8 * h + body * .95 + cloth * .35, .3, .14))
def dye(d=1.1): f = 260 * (9 ** np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ); return norm(sweep(noise(d), f, 1.6) * np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ** 1.3 + .25 * sine(70 + 60 * T(d), d) * np.sin(np.pi * T(d) / d), .8)
def whip(d=.34): t = T(d); return norm(sweep(noise(d), 500 + 5200 * np.exp(-((t - .15) / .06) ** 2), 2.2) * np.exp(-((t - .16) / .075) ** 2))
def grab(d=.2): return norm(filt(noise(d), 500, 3800) * env(d, .012, 6) * (1 + .6 * np.sin(2 * np.pi * 37 * T(d))) + .5 * sine(120, d) * env(d, .004, 9), .7)
def snap(d=.36): t = T(d); return norm(sine(240 + 170 * np.exp(-t * 14) * np.cos(2 * np.pi * 13 * t), d) * np.exp(-t * 14) * .8 + filt(noise(d), 1200, 5200) * np.exp(-t * 60) * .6, .7)
def tick(d=.07): return norm(sine(1500, d) * np.exp(-T(d) * 85) + .5 * filt(noise(d), 3000, 9000) * np.exp(-T(d) * 160), .6)
def lens(d=.8): t = T(d); return norm(sine(300 + 900 * (1 - np.exp(-t * 7)), d) * np.exp(-t * 5) * .4 + sine(96, d) * (.7 + .3 * np.sin(2 * np.pi * 24 * t)) * np.sin(np.pi * t / d) * .7 + sweep(noise(d), 600 + 5000 * t / d, 5) * np.sin(np.pi * t / d) * .16, .75)
def slip(d=.6): t = T(d); return norm(sweep(noise(d), 2600 * np.exp(-t * 3.4) + 260, 1.7) * np.minimum(1, t / .04) * np.exp(-t * 5) + sine(330 * np.exp(-t * 3) + 60, d) * np.exp(-t * 7) * .5, .75)
def stretch(d=1.4): t = T(d); w = 60 + 90 * (t / d) ** 2; crk = np.sin(2 * np.pi * np.cumsum(w) / SR); g = np.maximum(0, crk) ** 14; return norm(filt(noise(d), 300, 2400) * g * (.3 + t / d) + .25 * sine(70 + 60 * (t / d) ** 2, d) * (t / d), .7) * np.minimum(1, (d - t) / .1)
def slam(d=1.5): t = T(d); return norm(room(sine(38 + 130 * np.exp(-t * 26), d) * np.exp(-t * 4.6) + filt(noise(d), 90, 1800) * np.exp(-t * 22) * .9 + filt(noise(d), 2500, 9000) * np.exp(-t * 60) * .35, .9, .25))
def stitch(d=.09): return norm(filt(noise(d), 1500, 7000) * np.exp(-T(d) * 70) + sine(210, d) * np.exp(-T(d) * 60) * .7, .6)
def riser(d=1.8): t = T(d) / d; return norm(sweep(noise(d), 200 * 22 ** t, 3) * t ** 2.2 + sine(90 * 4 ** t, d) * t ** 3 * .35, .8)
def rewind(d=1.6): t = T(d); u = t / d; f = 500 + 2600 * np.abs(np.sin(2 * np.pi * (3 + 9 * u) * t * .5)); return norm(sweep(noise(d), f, 3.5) * np.sin(np.pi * u) ** .7 + .3 * sine(180 + 900 * u, d) * np.sin(np.pi * u) * (1 + np.sin(2 * np.pi * 31 * t)) * .5, .75)
def heart(d=.5): t = T(d); b = lambda o: np.where(t > o, np.sin(2 * np.pi * 52 * np.maximum(0, t - o)) * np.exp(-np.maximum(0, t - o) * 26), 0); return norm(b(0) + .7 * b(.17), .9)
def buzz(d=.34): t = T(d); return norm(np.sign(sine(104, d)) * .3 * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .05) + sine(52, d) * .5 * np.exp(-t * 4), .55)
def up(d=.5): t = T(d); return norm(sum(sine(f, d) * np.maximum(0, t - i * .06 > 0) * np.exp(-np.maximum(0, t - i * .06) * 11) for i, f in enumerate((329.6, 493.9, 659.3))), .6)
PAGE = dict(tap=tap, dye=dye, grab=grab, snap=snap, tick=tick, lens=lens, slip=slip, stretch=stretch)
if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for k, f in PAGE.items(): sf.write(out / f'{k}.wav', f(), SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out / f'{k}.wav', '-b:a', '80k', '-ac', '1', out / f'{k}.mp3'], check=True); (out / f'{k}.wav').unlink(); print(k, (out / f'{k}.mp3').stat().st_size)
