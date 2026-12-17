# How the Fighters Were Made

These scripts made `src/data/fight.bin`. You need them only to change the bodies or the motion. Run them in one working folder. They need Blender with MPFB and the CC0 asset packs of MakeHuman, the repository [GrappleMap](https://github.com/Eelis/GrappleMap) in `../ref/GrappleMap`, the FBX files `SkeletalSystem100` and `Joints100` of [Z-Anatomy](https://github.com/LluisV/Z-Anatomy) in `../dl/anat`, and Python with PyTorch, NumPy and SciPy. A GPU helps.

1. `chars.py`, `vg.py` (Blender): two people, their skin weights and faces.
2. `sk1.py`, `sk2.py` (Blender), `sk3.py`: the skeleton, simplified and fitted into each body.
3. `gm.py`: reads the poses of GrappleMap. `model.py`: the body as a function of joint angles. `solve.py`: finds angles that match the goals, with no body inside the other one.
4. `s0.py`, `keys.py`, `terms.py`, `seq.py`: the first version of the motion. It gives the starting poses for the next step.
5. `body2.py`: the same body with separate joints for every finger. `fit2.py`, `keys3.py`, `keys4.py`: the seven key poses. The rules of the technique are in `fit2.py`: who holds what and from which side, the head outside the legs, the thumb up, the elbow on the hips.
6. `flow.py`, `seq2.py`: the whole motion at 15 frames a second and the three mistakes, with contact measured on the skin in every frame.
7. `bake.py`: clothes, hair and the soft contact of skin. `pack.py none <project folder>`: writes `src/data/fight.bin`.
8. `measure.py`: counts the points of each body that are inside the other one. `side.py`: on which side of the leg the head is. Run both after every change of the motion.
