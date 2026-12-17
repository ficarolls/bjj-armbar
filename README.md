# Armbar in Five Belts

A 3D jiu-jitsu lesson that you can play with, and the film made from it. Two fighters go from the closed guard to an armbar. Each of the five steps has the colour of a belt.

To play, open [dist/index.html](dist/index.html) in a browser. The file works offline and needs WebGL 2.

![Two grapplers in an armbar under the word ARMBAR](src/card.jpg)

## What You Can Do

- **Drag the belt** at the bottom to move through the technique. The button on the left plays it.
- **Pull an arm, a leg or a head.** The tighter the hold, the less it gives. Once the arm is caught, you can't pull it out.
- **Pull your knee or your hips at the last step** to see the armbar fail. The three buttons under **Make a mistake** do the same.
- **Tap a detail** to fly to it: 15 details, three for each step.
- **X-ray** is a lens. It follows the mouse; on a phone, drag it with a finger.
- **Your eyes** shows the armbar from the eyes of the attacker. **Slow** plays it at a third of the speed.
- **Drag the mat** to turn the view. Scroll or pinch to zoom.

With a keyboard: Tab moves between the controls. When the 3D view has focus, the arrow keys turn it, `+` and `-` zoom, and Space plays. On the belt, the arrow keys move in time and Page Up goes to the next step. Escape resets the view.

This is an illustration, not a replacement for a coach. Lift slowly and let go when your partner taps.

## Where the Technique Comes From

- The starting poses come from [GrappleMap](https://github.com/Eelis/GrappleMap), a public-domain database of grappling positions: the path from the closed guard to the arm lock. The grips, the angle, the finish and the mistakes were added by solving the poses with rules: the wrist stays on the chest, the elbow sits on the hips, the thumb side looks up, the knees squeeze, the shoulder blades lie on the mat.
- The ligament in the X-ray is the ulnar collateral ligament. In [a study of five jiu-jitsu fighters hurt by armbars](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5608741/), all five had torn it.

## Statistics

The published site counts visits and actions with [GoatCounter](https://www.goatcounter.com). It uses no cookies and stores no IP addresses. Each action counts once per visit. The offline file counts nothing. To leave out your own visits, open the site once with `#toggle-goatcounter` at the end of the address.

## Build and Test

Install Node.js 24 and Google Chrome, then run these commands from the repository root:

```powershell
npm ci
npm run build
npm test
```

- `src/index.html`, `src/style.css`, `src/demo.js`, `src/steps.js`: the page and its texts.
- `src/fighter.js`: a fighter: skin, clothes, hair, skeleton, and limbs that can be pulled. `src/fight.js`: the two together. `src/world.js`: mats and backdrop. `src/look.js`: belt colours, the dye, the X-ray lens. `src/stage.js`: lights and camera.
- `src/film.js`, `src/plan.js`, `src/hud.js`, `src/type3d.js`: the film.
- `src/data/fight.bin`: bodies, motion and skeleton, made by `tools/body/`. See [tools/body/README.md](tools/body/README.md).
- `film/`: renders the film. See [film/CREDITS.md](film/CREDITS.md).
- `audio/`: voice, music and sounds.
- `tools/build.mjs`: builds `dist/index.html`, one file. `npm run dev` serves it at `http://127.0.0.1:5180`.
- `tools/check.mjs`: uses the built page like a person does: mouse, fingers, keyboard, ten window sizes, accessibility.

## License

The code is under the [MIT License](LICENSE). The skeleton inside `src/data/fight.bin` is adapted from Z-Anatomy and BodyParts3D and stays under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). All sources are in [film/CREDITS.md](film/CREDITS.md).
