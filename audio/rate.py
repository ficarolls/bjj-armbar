"""Measures candidate tracks: tempo, how exactly the beats sit on the grid, punch, bass, and the best start offset.
Usage: python audio/rate.py <folder>"""
import sys, pathlib, warnings; warnings.filterwarnings('ignore')
import numpy as np, librosa
BPM = 128; B = 60 / BPM
for f in sorted(pathlib.Path(sys.argv[1]).glob('*.flac')):
    y, sr = librosa.load(f, sr=22050, mono=True); on = librosa.onset.onset_strength(y=y, sr=sr, hop_length=128); t = np.arange(len(on)) * 128 / sr
    ph = (t / B) % 1; v = (on * np.exp(2j * np.pi * ph)).sum() / on.sum(); off = (np.angle(v) / 2 / np.pi) % 1 * B; early = (on * np.exp(2j * np.pi * ph))[t < 20].sum(); late = (on * np.exp(2j * np.pi * ph))[t > 50].sum(); drift = np.angle(late / early) / 2 / np.pi * B
    S = np.abs(librosa.stft(y, n_fft=2048)) ** 2; fr = librosa.fft_frequencies(sr=sr); bass = S[fr < 120].sum() / S.sum(); rms = librosa.feature.rms(y=y, hop_length=int(sr * B * 4))[0]; H, Pp = librosa.effects.hpss(y[:sr * 40]); bars = ' '.join(f'{20 * np.log10(r + 1e-5):.0f}' for r in rms)
    # where the first strong beat of a bar is
    lo = librosa.onset.onset_strength(S=librosa.power_to_db(S[fr < 150]), sr=sr); tl = librosa.times_like(lo, sr=sr); bar = [np.interp(off + (k + 4 * np.arange(2, 36)) * B, tl, lo).mean() for k in range(4)]
    print(f'{f.stem:10s} lock {abs(v):.2f} offset {off:.3f} drift {drift * 1000:+.0f} ms bass {bass:.2f} perc {np.std(Pp) / np.std(H):.2f} crest {np.abs(y).max() / np.sqrt((y ** 2).mean()):.1f} bar {np.argmax(bar)} {[round(float(b), 1) for b in bar]}\n   {bars}')
