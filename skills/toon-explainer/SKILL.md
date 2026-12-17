---
name: toon-explainer
description: Make a short vertical "3D toon" explainer video: a cel-shaded 3D cut-away dollhouse filmed in one continuous camera move (no cuts), with TTS voice-over, word-by-word captions with yellow keywords, game-UI pop-up cards and a rewind gag. Use when the user wants a video in the 3D toon / dollhouse / cozy-game style, asks to remake or make a new one like the cat-introduction reference, or wants a script, camera beat sheet, scene build or captions for that format.
---

# toon-explainer: make a 3D toon dollhouse explainer

This skill rebuilds one proven format that was reverse-engineered with rea-video (`skills/rea-video`). It is a 1–3 minute vertical how-to video set inside one **3D cut-away apartment rendered with a toon shader**. A **single continuous camera** floats through it with no cuts: it orbits the action, flies through doorways from room to room, cranes up to a top-down view, pushes into a clock, and rewinds. Each piece of advice gets its own room, a quick wrong-way demo, a rewind and the right way. It works for any "how to handle X at home" topic: pets, babies, cleaning, plants, roommates, home safety.

What the reference does is measured in `references/`. Follow those numbers. Change the topic, not the format.

| File | Read it when |
|---|---|
| `references/format.md` | always: the measured spec (oner, camera beats, voice, captions, overlays, sound), and the lessons from the first, wrong analysis |
| `references/script-formula.md` | writing the script; it includes the reference script annotated beat by beat |
| `references/style-bible.md` | building the scene: toon shading, outlines, set, characters, palette, camera language |
| `references/prompts.md` | making concept art and textures, or the AI-video fallback |
| `references/example.md` | you want a worked 60 s example (script and camera beat sheet for a new topic) |
| `scripts/check_cuts.py` | checking that a video has no hard cuts (the reference has 0) |
| `scripts/captions.py` | turning word timings into burned-in captions (ASS) |

## The two things that define this format

1. **No cuts.** The whole video is one camera move. What looks like a new "shot" every ~2 s is a **camera beat**: the camera settles on a new framing while it keeps moving. Moving to another room is done with the camera (a fly-through or a whip-pan), never with an edit. Check every render with `check_cuts.py`; it must report 0 hard cuts.
2. **Real 3D with a toon shader.** The furniture turns in correct perspective when the camera orbits. Flat colours and ink outlines come from the shader, not from 2D drawings. Image-to-video AI clips can't hold one 2–3 minute camera move, so they are only a fallback (`prompts.md`).

## Inputs to settle first (ask only what is missing)

1. **Topic and the one mistake** the viewer is about to make (that is the hook).
2. **Language and voice** (the reference is Brazilian Portuguese, a calm female TTS voice). The script is written in that language from the start, not translated afterwards.
3. **Length**: 10–170 s. Plan about 2.7 words per second **of total runtime** (the reference has about 430 words in 162 s), which is about 4.3 words per second while the voice is talking.
4. **Cast**: one human owner plus one to three characters (animals, kids). Design a new owner for each new video; the reference's owner is only for remaking it (`style-bible.md`).
5. **Tools**: a 3D package with a toon/NPR pipeline (Blender is free; it can run headless with `blender -b -P build.py`), a TTS that returns word timestamps (ElevenLabs, Azure, Google, Gemini), and ffmpeg. Without a 3D package, use the AI fallback and tell the user it will have cuts. Paid services run only after the user confirms cost.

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

### 4. Build the scene (`style-bible.md`)

1. **Dollhouse**: model the whole apartment once, with the front walls and ceiling removed. Put it on a slab over a tiled ground plane.
2. **Toon look**: flat cel shader, constant-width ink outlines (Line Art or Freestyle), hand-drawn flat textures, Standard colour management. Match the palette in `style-bible.md`.
3. **Characters**: simple rounded rigged models with the same shader. For the animals, add pose libraries for puffed, hissing, hiding, sniffing and lying down.

Render one still per room and compare it with the style bible before animating.

### 5. Animate to the voice

- **Characters**: key each action to its beat's start time. One clear action per beat, with a 0.2–0.4 s anticipation and a settle.
- **Camera**: one camera, one continuous path. Put a key at each beat's framing, eased in and out, and add the travel move between beats. Hold 0.5–1 s on the framing that matches each keyword.
- **Clock push** (time passes): fly into the wall clock until it fills the frame, spin the hands, then fly back out into the next room or moment.
- **Object wipe**: animate a bag or towel passing just in front of the lens.
- **Rewind**: in the edit, play the previous 1–2 s of the render backwards at 2–3x speed under the ◀◀ icon with a whoosh. Then continue from the earlier camera position, so it still reads as one camera.

### 6. Render and check

Render 720x1280 or 1080x1920 at 30 fps as one sequence. Then:

```bash
python3 skills/toon-explainer/scripts/check_cuts.py render.mp4     # must say 0 hard cuts (the rewind splice may show 1–2)
```

### 7. Captions

```bash
python3 skills/toon-explainer/scripts/captions.py words.json -o captions.ass \
  --keywords "toalha do saquinho" "TV Gato" --width 720 --height 1280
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

Finally, run `rea-video decompose out.mp4 -o out/check --lang en` and `check_cuts.py out.mp4`. Compare the results with `format.md`: 0 hard cuts, the camera moving fast on about 25–30% of frames, a beat every ~2 s, and voice on about 60–65% of the runtime. Note that rea-video lists camera beats as "shots"; that is expected.

## Remaking the reference itself

To remake the original cat video beat for beat, transcribe its camera path from the breakdown's key frames (`video/rhythm.md`): one beat per rea-video "shot", with the move between beats taken from the frames. Then build the reference layout from `style-bible.md`.

## Honesty rules

- If the user asks how the reference was made, say it is a 3D toon render with one continuous camera. Say plainly that the first breakdown wrongly called it AI video with cuts.
- If the fallback (AI clips) is used, tell the user the result has cuts and is not the same format.
- Don't copy the reference's script, characters or exact set for a new video. Keep the format and write new content.
