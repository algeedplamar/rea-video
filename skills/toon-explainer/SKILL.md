---
name: toon-explainer
description: Make a short vertical "3D toon" explainer video: a cozy-game cut-away dollhouse set, flat cel-shaded characters animated with image-to-video AI, TTS voice-over, word-by-word captions with yellow keywords, game-UI pop-up cards and a rewind gag. Use when the user wants a video "in the 3D toon / dollhouse / cozy-game style", asks to remake or make a new one like the cat-introduction reference, or wants a script, shot list, prompts or captions for that format.
---

# toon-explainer: make a 3D toon dollhouse explainer

This skill rebuilds one proven format that was reverse-engineered with rea-video (`skills/rea-video`): a 1–3 minute vertical how-to video, set in one cut-away apartment and seen through a moving virtual camera. Each piece of advice gets its own room, a quick wrong-way demo, a rewind and the right way. It works for any "how to handle X at home" topic: pets, babies, cleaning, plants, roommates, home safety.

What the reference does is measured and written down in `references/`. Follow those numbers. Change the topic, not the format.

| File | Read it when |
|---|---|
| `references/format.md` | always: the measured spec (length, cut rate, voice, captions, overlays, sound) |
| `references/script-formula.md` | writing the script; it includes the reference script annotated beat by beat |
| `references/style-bible.md` | writing any image or video prompt; the look, palette, set and character rules |
| `references/prompts.md` | generating the reference sheets, keyframes and clips |
| `references/example.md` | you want a worked 60 s example (script and shot list for a new topic) |
| `scripts/captions.py` | turning word timings into burned-in captions (ASS) |

## Inputs to settle first (ask only what is missing)

1. **Topic and the one mistake** the viewer is about to make (that is the hook).
2. **Language and voice** (the reference is Brazilian Portuguese, a calm female TTS voice). The script is written in that language from the start, not translated afterwards.
3. **Length**: 60–170 s. Plan about 2.7 words per second **of total runtime** (the reference has about 430 words in 162 s). While the voice is actually talking that is about 4.3 words per second, because the voice is on only about 63% of the time.
4. **Cast**: one human owner plus one to three characters (animals, kids). Design a new owner for each new video; the reference's owner is only for remaking it (`style-bible.md`).
5. **Tools** the user has: an image model that keeps a character consistent from a reference (for example Nano Banana / Gemini image, GPT image, Seedream, Flux Kontext), an image-to-video model (Kling, Seedance, Veo, Hailuo/MiniMax, Runway), a TTS that returns word timestamps (ElevenLabs, Azure, Google), and ffmpeg. Paid generation runs only after the user confirms the shot count and cost.

## Workflow

### 1. Script (`script.md`)

Follow `references/script-formula.md`: hook with the mistake, reframe, then 4–6 *problem → fix → why* loops. Show at least one fix the wrong way first, then rewind. Give two techniques a short memorable name, add a CTA for people who already have the problem, and end mid-sentence so the video loops. Write it as spoken lines, one clause per line. Mark the **keyword phrases** (2–4 per minute) in `**bold**`; these become the yellow captions. Show the script to the user before generating anything.

### 2. Shot list (`shots.md`)

One shot per clause, **1–5 s each (median ≈ 2.2 s, mean ≈ 3 s)**, so about one shot per 3 s of runtime (55 shots for 160 s, about 17–23 for 50 s). Each row: number, line(s) of narration, room, framing, camera move, characters and action, overlay (if any), transition (if any). Rules:
- Every shot is inside the same dollhouse. Move between rooms with a cut or a camera move, never a new location.
- Mix wide room shots, mid shots of the owner and low close shots of the animals. Use one overhead pull-out to the whole dollhouse when the advice is about layout (the reference does this at the litter-box rule).
- The gags are the **rewind** (repeat the setup, show ◀◀, play the right way), the **clock zoom** for "hours later", and an **object wipe** where a bag or towel sweeps across the lens into the next shot.

### 2b. Animatic (always; the only output when there are no paid tools)

Before any paid generation, cut an animatic so the user can check pacing:
1. If there is no TTS yet, estimate `words.json`: spread each line's words over its shot at about 4.3 words per second of speech, give longer words more time, and leave a 0.3 s pause after `.`, `?` and `!`.
2. Make one 720x1280 card per shot (the room's palette colour from `style-bible.md`, the shot number and a short description). Round every shot's start and end to whole frames (1/30 s), or the concat demuxer drifts.
3. Run step 6 for the captions, then step 8 with `-f lavfi -i anullsrc=r=48000:cl=stereo` and `-shortest` in place of any audio file you don't have yet.

### 3. Reference sheets, then keyframes

Generate these first and reuse them as references in every later image call (`references/prompts.md` has the templates):
1. **Set master**: the whole dollhouse from 3/4 above, with every room the script needs.
2. **Character sheets**: owner and each animal, front, side and back, same outline and palette.
3. **Room plates**: one clean eye-level plate per room, made by editing the set master.

Then make one **keyframe per shot** by editing the right room plate with the characters placed in it. Keep the outline colour, palette and floor the same. Check each keyframe against the style bible before animating; a wrong keyframe can't be fixed by the video model.

### 4. Animate

Image-to-video per keyframe, 5 s clips (the shortest most models give), with the motion prompt from `references/prompts.md`: one action, one camera move. Plan to trim each clip to its shot length. Regenerate a clip when faces melt, limbs multiply, or the set changes. A little line wobble is part of the look; broken anatomy is not.

### 5. Voice and timings

Generate the TTS from `script.md` with word timestamps and export `words.json` as `[{"word": "...", "start": 0.00, "end": 0.31}, ...]`. If the TTS gives no timestamps, transcribe the voice track with a word-level ASR (for example `faster-whisper` with `word_timestamps=True`) and correct the words against the script.

### 6. Captions

```bash
python3 skills/toon-explainer/scripts/captions.py words.json -o captions.ass \
  --keywords "toalha do saquinho" "TV Gato" --width 720 --height 1280
```

This writes word-by-word white captions and yellow keyword captions to the measured style (`format.md`). It lowercases everything except proper names: capitalised words in the middle of a sentence, and anything passed with `--keep-case`. Each keyword phrase is shown once, at its first match, and any phrase it can't find is printed.

Fonts: install **Poppins SemiBold** and **Lilita One** from Google Fonts (put the .ttf files in `~/.fonts` and run `fc-cache -f`), or pass `--font` / `--key-font`. libass falls back to another font **silently**, so check which ones it really used:

```bash
ffmpeg -v verbose -i in.mp4 -vf ass=captions.ass -frames:v 1 -f null - 2>&1 | grep fontselect
```

### 7. Overlays and sound

Make the game-UI pieces as transparent PNGs: the rewind ◀◀ icon, item cards (a rounded lilac card with a title tab and a flat icon), and map pins with character-head avatars. Lay them in with ffmpeg `overlay` and a 0.15 s scale-pop. Put a short **pop** on every card or pin, and a **ding** on the clock and the reveal. Add no music, or a very low soft bed: the reference has none. Lay the effects on a silent track as long as the video (`adelay` each effect to its time, then `amix`), and export it as `sfx.wav`. With no effects, use `anullsrc` as in step 2b.

### 8. Assemble and check

```bash
# clips.txt lists the trimmed shots in order: file 'shot_001.mp4' ...
ffmpeg -f concat -safe 0 -i clips.txt -i voice.wav -i sfx.wav \
  -filter_complex "[0:v]scale=720:1280,setsar=1,ass=captions.ass[v];[1:a][2:a]amix=inputs=2:normalize=0[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -r 30 out.mp4
```

Then check the **final footage** with rea-video itself (install it with `bash scripts/install_skill.sh` if `rea-video` isn't on the PATH): `rea-video decompose out.mp4 -o out/check --lang en`, then compare `out/check/VIDEO.md` against `format.md` (cut rate, caption timing, voice share around 60–65%). It takes a few minutes. Don't use it to check the cut rate of an animatic: neighbouring cards of the same colour merge into one shot. Fix anything that drifts before calling it done.

## Remaking the reference itself

To remake the original cat video shot for shot instead of making a new one, use rea-video's own remake path (`skills/rea-video/references/remake.md`): the breakdown's generation units, `mine.json` and `rea-video remake`. This skill's style bible and prompts still apply to each unit.

## Honesty rules

- Say that the picture is AI-generated if the user asks; don't call it hand animation or 3D rendering.
- Don't copy the reference's script, characters or exact set for a new video. Keep the format and write new content. The reference's script is in `script-formula.md` only to show the structure.
