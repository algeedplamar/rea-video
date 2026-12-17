# Measured format spec

Measured on a successful 2:42 pet-care explainer in this style (720x1280, 30 fps), with rea-video, a frame-by-frame review and `scripts/check_cuts.py`. Treat these as targets, not suggestions.

> **Important.** At thumbnail size this format looks like ~55 separate shots of AI or 2D animation. It isn't. A frame-difference test over all 4,856 frames finds **0 hard cuts**: the "shots" are camera beats inside one continuous move, and orbits show correct 3D perspective. See "Lessons" at the end before analysing any similar video.

## Picture

| Item | Reference | Target |
|---|---|---|
| Aspect / size | 9:16, 720x1280, 30 fps | 9:16; 1080x1920 is fine, and captions scale with `--width/--height` |
| How it is made | **3D scene with a toon shader**: flat cel colours, ink outlines, hand-drawn textures (wavy wood grain), a cut-away dollhouse | same |
| Editing | **one continuous camera for the whole video (a oner): 0 hard cuts** | 0 cuts; check with `check_cuts.py` |
| Camera beats | about 55 in 162 s: the camera settles on a new framing every 1–5 s (median ≈ 2.2 s), timed to the narration | one beat per spoken clause |
| Camera motion | moving fast on about 29% of frames: orbits around the action, dollies along hallways, cranes up to a top-down view of the whole dollhouse, whip-pans from room to room through doorways and cut-away walls; slow drift between the fast moves | the same moves; never a static locked-off frame for long |
| "Transitions" (all done with the camera) | push into the wall clock while its hands spin, then pull back out (time passes); a plastic bag swept across the lens; ◀◀ rewind (the same camera move played backwards) | same set |

## Voice

- TTS voice-over, laid on in post (rea-video: TTS 64%). Calm, friendly, mid pitch (median F0 ≈ 158 Hz), conversational Brazilian Portuguese.
- Voice is on about 63% of the runtime. Short pauses after each punchline let the camera and the animation carry the gag.
- About 2.7 words per second over the whole runtime, which is about 4.3 words per second while the voice is talking.

## Captions

| | Plain caption | Keyword caption |
|---|---|---|
| Content | 1–2 words at a time, following the voice word for word | a 2–4 word key phrase, held for the whole phrase |
| Font | rounded geometric sans, semi-bold (Poppins SemiBold) | heavy rounded display (Lilita One), slight slant |
| Size (720 wide) | ≈ 52 px (about 31 px per character) | ≈ 64 px (about 33 px per character) |
| Colour | white `#FFFFFF`, thin black outline (≈ 2 px) | yellow `#FFD23F`, thick black outline (≈ 4 px) plus a drop shadow straight down |
| Position | centred, middle of the text at ≈ 69% of the height | centred, ≈ 79% of the height |
| How often | all the time | 2–4 per minute, on the named techniques and the payoff |

Captions are all lowercase except proper names, with no punctuation.

## Overlays (game UI, composited in 2D)

- **Rewind**: two big black-outlined white ◀◀ triangles over the replay (used 3 times).
- **Item card**: a rounded lilac card with a darker purple title tab naming an object, and a flat icon. It pops in next to the object it names.
- **Info cards**: pairs of small rounded labels with an icon (for example "home smell" / "outside smell") floating above a character.
- **Map pins**: teardrop pins with a character's head inside, over the top-down dollhouse view.
- **In-scene effects** (part of the 3D animation): cartoon dust clouds for a fight, purple wavy stink lines for a smell, motion lines.

## Sound

- No music bed.
- About 11 short effects: a soft **pop** when a card, pin or keyword appears, a **ding** on the clock and the final beat, and a rewind **whoosh**.
- Loudness around −17 dBFS RMS, peaks below −2 dBFS.

## Structure timing (reference)

| Part | Time |
|---|---|
| Hook: the mistake and the hiss | 0–12 s |
| Reframe | 12–16 s |
| Fix loops (own room, hide box, scent swap, TV Gato gate, extra litter box) | 16–99 s |
| Second story (the vet trip), with a wrong fix and the real fix | 99–153 s |
| CTA and mid-sentence loop | 153–162 s |

## Lessons (how an analysis of this format goes wrong)

1. **Cuts were counted on thumbnails.** Every change of framing was called a cut. Run `check_cuts.py` before calling anything a cut: a cut is one isolated frame of big change, while a camera move spreads the change over several frames.
2. **The look was labelled too early.** Calling it "AI video" first biased the rest of the review. Check perspective during a camera orbit: if the furniture turns correctly in 3D, it's a 3D scene.
3. **Style was mistaken for artefacts.** Wavy wood grain and rubbery cartoon limbs are design choices. AI artefacts are things that *change* between frames (markings drift, objects melt).
4. **The length of a take was never tested.** An unbroken, geometrically stable 2:42 camera move can't come from 5–10 s AI clips.
