---
name: toon-explainer
description: Make a short vertical "3D toon" explainer video in Blender (required): a cel-shaded 3D cut-away dollhouse filmed in one continuous camera move (no cuts), with TTS voice-over, word-by-word captions with yellow keywords, game-UI pop-up cards and a rewind gag. Use when the user wants a video in the 3D toon / dollhouse / cozy-game style, or a script, camera beat sheet, Blender scene build or captions for that format.
---

# toon-explainer: make a 3D toon dollhouse explainer

This skill makes one proven format, measured shot by shot from a successful video. It is a 1–3 minute vertical how-to video set inside one **3D cut-away apartment rendered with a toon shader**. A **single continuous camera** floats through it with no cuts: it orbits the action, flies through doorways from room to room, cranes up to a top-down view, pushes into a clock, and rewinds. Each piece of advice gets its own room, a quick wrong-way demo, a rewind and the right way. It works for any "how to handle X at home" topic: pets, babies, cleaning, plants, roommates, home safety.

The measurements are in `references/`. Follow those numbers. Change the topic, not the format. Paths below are relative to this skill's folder (`$SKILL`).

| File | Read it when |
|---|---|
| `references/format.md` | always: the measured spec (oner, camera beats, voice, captions, overlays, sound), and how analyses of this format go wrong |
| `references/script-formula.md` | writing the script; it includes the beat map of a proven 2:40 video |
| `references/style-bible.md` | building the scene: toon shading, outlines, set, characters, palette, camera language |
| `references/prompts.md` | making concept art, textures and UI overlays with an image model |
| `references/example.md` | you want a worked 60 s example (script and camera beat sheet for a new topic) |
| `scripts/setup_blender.sh`, `scripts/check_blender.py` | **step 0, always**: install Blender and prove it renders the toon look |
| `scripts/toon_kit.py` | building the scene in Blender: toon materials, ink outlines, dollhouse walls, cats, owner, one camera |
| `scripts/example_build.py` | a complete working 10 s one-take build to copy from |
| `scripts/check_cuts.py` | checking that a video has no hard cuts (the measured video has 0) |
| `scripts/captions.py` | turning word timings into burned-in captions (ASS) |

## The two things that define this format

1. **No cuts.** The whole video is one camera move. What looks like a new "shot" every ~2 s is a **camera beat**: the camera settles on a new framing while it keeps moving. Moving to another room is done with the camera (a fly-through or a whip-pan), never with an edit. Check every render with `check_cuts.py`; it must report 0 hard cuts.
2. **Real 3D with a toon shader, made in Blender.** The furniture turns in correct perspective when the camera orbits. Flat colours and ink outlines come from the shader, not from 2D drawings. **Blender is required.** Don't fake the look with 2D drawings, and don't use image-to-video AI clips: they can't hold one 2–3 minute camera move. AI tools are only for concept art and textures (`prompts.md`).

## Inputs to settle first (ask only what is missing)

1. **Topic and the one mistake** the viewer is about to make (that is the hook).
2. **Language and voice** (the measured video uses a calm female TTS voice in Brazilian Portuguese). The script is written in that language from the start, not translated afterwards.
3. **Length**: 10–170 s. Plan about 2.7 words per second **of total runtime** (the measured video has about 430 words in 162 s), which is about 4.3 words per second while the voice is talking.
4. **Cast**: one human owner plus one to three characters (animals, kids). Give each channel its own owner and animal coats (`style-bible.md`).
5. **Tools**: **Blender (required, step 0)**, ffmpeg, and a TTS that returns word timestamps (ElevenLabs, Azure, Google, Gemini). Paid services run only after the user confirms cost.

## Step 0: Blender (mandatory, before anything else)

```bash
bash $SKILL/scripts/setup_blender.sh          # uses `blender` if installed, else pip-installs bpy into ~/.toon-blender
```

It must end with `toon test frame OK`. If it fails, stop and fix it; don't continue with another tool. Notes:
- No display or GPU is needed. Rendering uses Cycles on the CPU with only emission shading and Freestyle outlines. EEVEE and Workbench need an OpenGL/EGL context, so headless servers can't use them.
- Builds run as plain Python: `~/.toon-blender/bin/python build.py` (or `blender -b --python build.py`).
- When download.blender.org is blocked, the `bpy` wheel from PyPI is the official Blender build.
- Speed: the 10 s example (270 frames at 720x1280) renders at about 6 s per frame per process; split it across 4 processes with `--from`/`--to` and it takes about 15 minutes on 4 cores. Render stills of the key beats first, look at them, and only then render the full sequence.

## Workflow

### 1. Script (`script.md`)

Follow `references/script-formula.md`: hook with the mistake, reframe, then *problem → fix → why* loops. Show at least one fix the wrong way first, then rewind. Give techniques short memorable names, add a CTA for people who already have the problem, and end mid-sentence so the video loops. Write it as spoken lines, one clause per line. Mark the **keyword phrases** (2–4 per minute) in `**bold**`. Show the script to the user before building anything.

### 2. Voice first, then timings

Generate the TTS now, because the camera is timed to the voice. Export `words.json` as `[{"word": "...", "start": 0.00, "end": 0.31}, ...]`. If the TTS gives no timestamps, transcribe it with a word-level ASR (for example `faster-whisper` with `word_timestamps=True`). With no TTS at all, estimate the timings at about 4.3 words per second of speech, with a 0.3 s pause after `.`, `?` and `!`.

### 3. Camera beat sheet (`beats.md`)

This is one beat per spoken clause, with a median of about 2.2 s and a range of 1–5 s. It is **not** a shot list: there are no cuts. Each row gives:
- the beat number and start time (from `words.json`);
- the narration;
- the framing the camera settles on (room, height, distance, subject);
- **how the camera gets there from the previous beat** (drift, orbit, dolly, fly-through a door, whip-pan, crane up, clock push, object wipe, rewind);
- the character action;
- any overlay.

Plan the room order so each move is short and physical. A beat in another room needs a doorway or a cut-away wall to fly through. Put the one crane-up to the top-down view where the advice is about layout.

### 4. Build the scene in Blender (`toon_kit.py`, `style-bible.md`)

Copy `scripts/example_build.py` to `build.py` and change it. It imports `toon_kit`, which already has the look:
- `setup_render()`: CPU Cycles with emission-only cel shading (hard step on the set, soft 3 tones on characters), Freestyle ink outlines with a slight hand-drawn wobble that also trace material edges, Standard colour.
- `toon()`, `wood()`, `rings()`, `stripes()`, `tiles()`: materials in the palette, including the hand-drawn wavy wood grain and rug rings.
- `dollhouse()` and `wall(a, b, h, colour, doors=[...])`: slab, tiled ground, floor and cut-away walls with doorways the camera can fly through. Keep interior walls short of the open front so they don't block the camera.
- `box()`, `ball()`, `cyl()`, `disc()`, `tube()`: outlined primitives for furniture and props; `contact_shadow()` for the soft blob under each object.
- Characters come from `toon_chars.py` (`import toon_chars as C`). Each is an armature rig with smooth one-piece skinned meshes, so knees, elbows, spines and tails bend without seams, and clothing or coat colours are material regions that Freestyle outlines (sleeve hems, collars, white bibs):
  - `C.person(name, loc, heading, shirt=, trousers=, hair=, skin=, hair_style='short'|'bob'|'long', sleeves='short'|'long')`: big round head, dot eyes, a zig-zag fringe, T-shirt, trousers and sneakers. Pose it with `C.pose(p, t, ...)` and the presets `C.STAND`, `C.KNEEL`, `C.CROUCH`; walk with `C.person_walk()`; talk with `C.mouth(p, t, open_)`. Move it with `K.key_loc(p['rig'], t, loc)`.
  - `C.cat(name, coat, loc, heading, size)`: coats `orange`, `tux`, `grey`, `cream`, `black`, `calico` (`C.CAT_COATS`), with almond eyes and slit pupils, a pink nose, white muzzle and bib, ear insides and cheek tufts. Animate with `C.cat_walk()`, `C.cat_puff()` (arched back, ears flat, hiss), `C.cat_sit()` and `C.cat_pose()`. A grown cat is size 1.0–1.1; a kitten is about 0.85.
  - Angle convention: a positive pose angle swings a limb's tip forward; for a cat's spine and tail it lifts the tip.
- `Camera.key(t, loc, target)`: one camera with a look-at target, keyed per beat.

Design your own rooms for a new topic. Render **one still per beat** (`build.py --frames 1.0 3.5 …`), look at them against the style bible, and fix framing and blocking before rendering the sequence.

### 5. Animate to the voice

- **Characters**: key each action to its beat's start time. One clear action per beat, with a 0.2–0.4 s anticipation and a settle.
- **Camera**: one camera, one continuous path. Put a key at each beat's framing, eased in and out, and add the travel move between beats. Hold 0.5–1 s on the framing that matches each keyword.
- **Clock push** (time passes): fly into the wall clock until it fills the frame, spin the hands, then fly back out into the next room or moment.
- **Object wipe**: animate a bag or towel passing just in front of the lens.
- **Rewind**: in the scene, key the end of the "wrong way" beat at time T, then at the next frame put every object and the camera back to their state at the start of that beat (time S). Render straight through. In the edit, play frames up to T, then T→S backwards every 2nd frame under the ◀◀ icon with a whoosh, then continue from T+1. The picture is continuous on both sides, so it still reads as one camera (`example_build.py` does this at 2.4–4.4 s).
- **Camera paths**: Blender's bezier keys ease in and out but can swing through walls and doors between keys. Check the stills *between* beats too, and add a key in the middle of a doorway so the camera passes through the gap.

### 5b. Interactive preview (before the long render)

Export the animated scene to one HTML page and look at it (or send it to the user) before rendering:

```bash
python3 $SKILL/scripts/preview_export.py build.py --out preview.html \
  --words words.json --keywords "porta fechada" --edit "0-4.3667,4.3667-2.4@2,4.4-9" --title "Gato novo"
```

It runs the build without rendering (keep the render under `if __name__ == '__main__':`), exports the scene and animation as glTF, samples the camera on every frame and writes a single self-contained `preview.html` (Three.js from a CDN): the same palette and cel steps, ink outlines, the one-take camera, the rewind, the captions, a timeline to scrub and a free orbit camera that draws the camera path. It takes about 10 s instead of about 15 min. `--edit` lists the scene-time pieces in playing order (`a-b`, backwards when a > b, `@2` for double speed); `--words` takes the same `words.json` as `captions.py`.

The preview is for approving blocking, timing and the camera path. The outlines and textures are a real-time approximation, so judge the final look only on Blender stills.

### 6. Render and check

Render 720x1280 or 1080x1920 at 30 fps as one PNG sequence (`build.py --out DIR`). Order the frames for the edit (with the rewind as above), and encode them. Then:

```bash
python3 $SKILL/scripts/check_cuts.py render.mp4     # must say 0 hard cuts
```

A cut that shows up is almost always the camera passing through an object; look at the frames around it.

### 7. Captions

```bash
python3 $SKILL/scripts/captions.py words.json -o captions.ass \
  --keywords "porta fechada" "rota de fuga" --width 720 --height 1280
```

This writes word-by-word white captions and yellow keyword captions in the measured style. It lowercases everything except proper names (capitalised words in the middle of a sentence, and anything passed with `--keep-case`). Each keyword phrase is shown once, at its first match, and any phrase it can't find is printed.

Fonts: install **Poppins SemiBold** and **Lilita One** from Google Fonts (`~/.fonts`, then `fc-cache -f`). libass falls back to another font **silently**, so check which ones it really used:

```bash
ffmpeg -v verbose -i in.mp4 -vf ass=captions.ass -frames:v 1 -f null - 2>&1 | grep fontselect
```

### 8. Overlays, sound and assembly

Make the game-UI pieces as transparent PNGs: the rewind ◀◀, item cards (a rounded lilac card with a title tab and a flat icon) and map pins with character-head avatars. Lay them in with ffmpeg `overlay` and a 0.15 s scale-pop. Add a **pop** on every card or pin, a **ding** on the clock and the final beat, and a **whoosh** on the rewind. Add no music. Mix the effects on a silent track as long as the video (`adelay` each one, then `amix`) and save it as `sfx.wav`; with no effects, use `-f lavfi -i anullsrc=r=48000:cl=stereo`.

```bash
ffmpeg -i render.mp4 -i voice.wav -i sfx.wav \
  -filter_complex "[0:v]scale=720:1280,setsar=1,ass=captions.ass[v];[1:a][2:a]amix=inputs=2:normalize=0[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -r 30 -shortest out.mp4
```

Finally, run `check_cuts.py out.mp4` and compare with `format.md`: 0 hard cuts, the camera moving fast on about 25–30% of frames, a beat every ~2 s, and voice on about 60–65% of the runtime. (If the rea-video CLI is installed, `rea-video decompose out.mp4 -o out/check --lang en` gives a full breakdown; it lists camera beats as "shots", which is expected.)

## Honesty rules

- Never deliver a 2D drawing or AI clips as this format. If Blender can't be installed, stop and say what blocks it.
- Write new scripts, characters and rooms for every video. The format is reusable; someone else's video is not.
