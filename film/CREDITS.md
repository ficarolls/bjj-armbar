# Credits

- **Poses**: [GrappleMap](https://github.com/Eelis/GrappleMap) (public domain), transition from the closed guard to the arm lock.
- **Bodies, skin and muscles**: [MakeHuman](http://www.makehumancommunity.org) system assets and the skin "Aksel" by Mindfront (CC0), made with [MPFB](https://extensions.blender.org/add-ons/mpfb/) in Blender. The fighters are not real people.
- **Skeleton**: [Z-Anatomy](https://www.z-anatomy.com) (CC BY-SA 4.0), based on BodyParts3D, © The Database Center for Life Science (CC BY-SA 2.1 Japan). Simplified, and moved to fit the fighters.
- **Voice**: [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M), voice `af_heart` (Apache 2.0). It is a synthetic voice.
- **Music**: made with [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) (MIT), then cut to the scenes.
- **Sounds**: synthesized in `audio/synth.py`. There are no samples.
- **3D**: [three.js](https://threejs.org) (MIT).
- **Fonts**: Anybody and Instrument Sans (SIL Open Font License).

# Make It Again

The voice and the music of the film are in `audio/work`, so you can skip the Python commands for them. A new run may give other music.

You need Node.js, Google Chrome, FFmpeg and Python with `numpy`, `scipy`, `librosa`, `soundfile` and `pyloudnorm`. The voice and the music also need Kokoro and ACE-Step.

    npm ci && npm run build
    python audio/voice.py audio/work/voice && cp audio/work/voice/lines.json src/lines.json   # the voice
    python audio/music_gen.py <ACE-Step folder> audio/work/music                              # tracks to choose from
    node tools/plan.mjs                                                                       # the clock for the sound
    node film/capture.mjs                                                                     # films the real page
    python audio/sound.py film/out/sound.wav audio/work/music.flac                            # mixes the sound
    node film/make.mjs render film/out/picture.mp4 18 0 72.65                                 # draws the picture
    sh film/join.sh film/out/picture.mp4 film/out/sound.wav film/out/bjj-armbar.mp4

To look at single moments: `node film/make.mjs still shots/a 8 3.4,21.7,40.5 0.5`.
