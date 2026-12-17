"""Makes candidate music tracks with ACE-Step 1.5 (MIT), local GPU.
Usage: <python with ACE-Step> audio/music_gen.py <ace-step folder> <out folder> [seeds]"""
import os, sys, shutil
root, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); seeds = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '3,8,21').split(',')]
sys.path.insert(0, root); os.chdir(root); os.makedirs(out, exist_ok=True)
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
ck = os.path.join(root, 'checkpoints')
d = AceStepHandler(); print(d.initialize_service(project_root=root, config_path='acestep-v15-turbo', device='cuda', offload_to_cpu=True))
l = LLMHandler(); print(l.initialize(checkpoint_dir=ck, lm_model_path='acestep-5Hz-lm-0.6B', backend='pt', device='cuda', offload_to_cpu=True))
P = {
 'baile': "Instrumental, no vocals, Brazilian bass meets baile funk for a premium sports commercial, twangy berimbau hook, tamborzao drum pattern, punchy kick, deep sliding 808 sub bass, tight claps and taiko hits, short tense intro then a huge drop, confident, swagger, clean modern mix",
 'samba': "Instrumental, no vocals, modern electronic samba batucada, surdo drums, cuica and agogo, berimbau riff, distorted bass stabs, stadium energy, tension risers and big drops, Nike style sports film, crisp punchy mix",
 'tech': "Instrumental, no vocals, dark minimal tech house with Brazilian percussion, plucked berimbau motif, rolling bassline, sharp snaps, cinematic impacts, breakdown in the middle with only heartbeat bass, final euphoric drop, premium commercial, clean mix",
}
for s in seeds:
  for k, c in P.items():
    p = GenerationParams(caption=c, lyrics='[Instrumental]', instrumental=True, bpm=128, keyscale='E minor', timesignature='4', duration=76, inference_steps=8, shift=3.0, seed=s, thinking=True)
    r = generate_music(d, l, p, GenerationConfig(batch_size=1, use_random_seed=False, seeds=[s], audio_format='flac'), save_dir=out)
    if r.success:
      for a in r.audios: shutil.move(a['path'], os.path.join(out, f'{k}-{s}.flac')); print('OK', k, s, flush=True)
    else: print('ERR', r.error, flush=True)
