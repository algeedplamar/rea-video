# Measured format spec

Measured with rea-video on the reference (a 2:42 cat-introduction explainer, 720x1280, 30 fps), with all 55 shots reviewed by eye. Treat these as targets, not suggestions.

## Picture

| Item | Reference | Target |
|---|---|---|
| Aspect / size | 9:16, 720x1280, 30 fps | 9:16; 1080x1920 is fine, scale captions with `--width/--height` |
| How it is made | AI image-to-video from cartoon keyframes, all in one consistent set | same |
| Shots | 55 in 162 s | one per clause: about 1 shot per 3 s of runtime |
| Shot length | median 2.2 s, 10 under 1 s, 11 over 5 s, longest 11 s | mostly 1.5–4 s; long shots only for a continuous action |
| Camera | almost every shot moves: slow push-in, pan, tilt-down, one overhead pull-out | one smooth move per shot, never handheld shake |
| Transitions | hard cuts; zoom into a wall clock ("hours later"); a bag sweeping across the lens as a wipe; ◀◀ rewind | same set of four |

## Voice

- TTS voice-over, laid on in post across the cuts (rea-video: TTS 64%). Calm, friendly, mid pitch (median F0 ≈ 158 Hz), conversational Brazilian Portuguese.
- Voice is on about 63% of the runtime. There are short pauses after each punchline, where the picture carries the gag.
- About 2.7 words per second over the whole runtime, which is about 4.3 words per second while the voice is talking.

## Captions

| | Plain caption | Keyword caption |
|---|---|---|
| Content | 1–2 words at a time, following the voice word for word | a 2–4 word key phrase, held for the whole phrase |
| Font | rounded geometric sans, semi-bold (Poppins SemiBold) | heavy rounded display (Lilita One-like), slight slant |
| Size (720 wide) | ≈ 52 px (about 31 px per character) | ≈ 64 px (about 33 px per character) |
| Colour | white `#FFFFFF`, thin black outline (≈ 2 px) | yellow `#FFD23F`, thick black outline (≈ 4 px) plus a drop shadow straight down |
| Position | centred, middle of the text at ≈ 69% of the height | centred, ≈ 79% of the height |
| How often | all the time | 2–4 per minute, on the named techniques and the payoff |

Captions are all lowercase except proper names, with no punctuation.

## Overlays (game UI)

- **Rewind**: two big black-outlined white ◀◀ triangles over a replay of the previous few seconds (the reference uses it 3 times).
- **Item card**: a rounded lilac card with a darker purple title tab ("toalha") and a flat icon. It pops in next to the object it names.
- **Info cards**: pairs of small rounded labels with an icon ("cheiro de casa" / "cheiro de fora") floating above a character.
- **Map pins**: teardrop pins with a character's head inside, over the overhead dollhouse shot.
- **In-picture effects** generated with the clip: cartoon dust clouds for a fight, purple wavy stink lines for a smell, motion lines.

## Sound

- No music bed.
- About 11 short effects: a soft **pop** when a card, pin or caption keyword appears, a **ding** on the clock zoom and the final beat, and a rewind **whoosh**.
- Loudness around −17 dBFS RMS, peaks below −2 dBFS.

## Structure timing (reference)

| Part | Time |
|---|---|
| Hook: the mistake and the hiss | 0–12 s |
| Reframe | 12–16 s |
| Fix loops (own room, hide box, scent swap, TV Gato gate, extra litter box) | 16–99 s |
| Second story (the vet trip) with a wrong fix and the real fix | 99–153 s |
| CTA and mid-sentence loop | 153–162 s |
