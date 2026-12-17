"""Writes the outlines of the big letters to src/glyphs.json.  uv run --with fonttools --with brotli python tools/glyphs.py"""
import json
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
out = {}
for name, width in (('wide', 100), ('tall', 62)):
    f = instantiateVariableFont(TTFont('node_modules/@fontsource-variable/anybody/files/anybody-latin-standard-normal.woff2'), {'wght': 900, 'wdth': width}); gs, cm = f.getGlyphSet(), f.getBestCmap(); cap = f['OS/2'].sCapHeight; o = out[name] = {}
    for c in 'ABEFILMNOPRTUVKSGHWYCD0123456789°!?×':
        if ord(c) not in cm: continue
        p = DecomposingRecordingPen(gs); gs[cm[ord(c)]].draw(p); d = []
        for op, a in p.value:
            a = [[round(v / cap, 4) for v in q] for q in a if q]
            if op == 'qCurveTo':  # implied points between off-curve points
                for i in range(len(a) - 1):
                    e = a[i + 1] if i == len(a) - 2 else [(a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2]; d.append(['Q', *a[i], *e])
            elif op == 'curveTo': d.append(['C', *sum(a, [])])
            elif op == 'moveTo': d.append(['M', *a[0]])
            elif op == 'lineTo': d.append(['L', *a[0]])
        o[c] = dict(w=round(gs[cm[ord(c)]].width / cap, 4), d=d)
json.dump(out, open('src/glyphs.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in out.items()})
