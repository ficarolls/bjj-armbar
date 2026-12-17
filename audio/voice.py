"""Makes the narration with Kokoro (Apache 2.0), one file per line, then finds when each word is said.
Usage: python audio/voice.py <out folder> [voice] [speed]"""
import sys, json, pathlib, warnings; warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf
from kokoro import KPipeline
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
voice = sys.argv[2] if len(sys.argv) > 2 else 'af_heart'; speed = float(sys.argv[3]) if len(sys.argv) > 3 else 1.06
LINES = [
 ('hook1', "He's twenty kilos heavier. And he just gave up."),
 ('hook2', "That's an armbar. Five belts. Five moves."),
 ('white', "White belt. He sits tall, so he's strong. Lock your legs around him, and pull his head down."),
 ('blue', "Blue belt. Steal one arm. One hand on the wrist, one behind the elbow, and glue it to your chest."),
 ('purple', "Purple belt. Foot on his hip, and turn. Now you're sideways, and your other leg clamps his back."),
 ('brown', "Brown belt. Swing your free leg over his head, and squeeze your knees. The arm is yours."),
 ('black1', "Black belt. His thumb points at the ceiling. His elbow sits on your hips."),
 ('black2', "And now, lift."),
 ('xray1', "Look inside. Your hips push up. Your hands pull down. The elbow has nowhere to go."),
 ('xray2', "And this is the ligament that tears. So, he taps."),
 ('miss1', "Knees open? He's out."),
 ('miss2', "Hips too low? No lever."),
 ('miss3', "Thumb to the side? The elbow just bends."),
 ('safe', "So go slow. And when he taps, let go."),
 ('demo', "Now it's your turn. Grab an arm. Look inside. Make the mistakes."),
 ('end', "Go on. Earn your black belt."),
]
p = KPipeline(lang_code=voice[0], repo_id='hexgrad/Kokoro-82M', device='cpu')
res = []
for k, text in LINES:
    a, words, off = [], [], 0.0
    for r in p(text, voice=voice, speed=speed):
        y = r.audio.numpy()
        for t in r.tokens or []:
            if t.start_ts is not None and t.end_ts is not None and any(c.isalnum() for c in t.text): words.append([t.text, round(off + t.start_ts, 3), round(off + t.end_ts, 3)])
        a.append(y); off += len(y) / 24000
    y = np.concatenate(a); sf.write(out / f'{k}.wav', y, 24000)
    res.append(dict(id=k, text=text, dur=round(len(y) / 24000, 3), words=words)); print(k, res[-1]['dur'], words)
(out / 'lines.json').write_text(json.dumps(res, indent=1)); print('total', round(sum(r['dur'] for r in res), 2))
