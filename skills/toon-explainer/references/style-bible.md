# Style bible

The look is a **3D scene rendered with a toon shader**: a real 3D dollhouse with real perspective, lit and shaded to look like a flat, outlined cozy-game illustration. Everything below is for building that scene. The prompt block is only for concept art and textures.

## Rendering recipe (Blender; the same ideas work in Unity or Unreal)

- **Shading**: flat cel colour. Use an Emission shader with the base colour, or Diffuse → Shader to RGB → a Color Ramp with 2 hard steps where the shadow step is only about 10% darker. No specular, no reflections, no ambient occlusion, no bloom, no depth of field.
- **Outlines**: an even dark-brown ink line (`#160802`–`#262D2F`) on every silhouette and major crease. Use Grease Pencil Line Art or Freestyle at about 2–3 px at 720 wide; an inverted-hull (Solidify, flipped normals, black material) also works. Keep the width constant whatever the distance.
- **Textures**: hand-drawn and flat. The wood floor has wavy darker grain lines, and rugs have ring lines. Paint them as 2D images with outlines in the texture, not as photo textures.
- **Light**: soft even daylight. Shadows are only small soft blobs under feet and furniture (a darkened transparent disc, or contact shadows).
- **Colour management**: Standard (not Filmic/AgX), so the palette renders exactly.

## Set: a cut-away dollhouse

- One apartment, modelled once and never redesigned. The front walls and ceiling are removed, so the camera can float into any room.
- The whole apartment sits on a **floor slab** with a visible grey edge, over a pale grey tiled ground plane that runs to the horizon.
- Interior walls have thickness and doorways, so the camera can fly *through* doors and *over* cut walls between rooms. This is how the video moves between rooms without cuts.
- Typical rooms: a living room with a feature wall, a sofa with cushions and a round ring-line rug; a bedroom with a window, curtains and a bedside table with a lamp; a hallway with a door, a round mirror and a wall clock. Design the rooms each topic needs with the same palette and rules (`toon_kit.py` has ready-made props).

## Palette (sampled from the reference)

| Role | Hex |
|---|---|
| Floor planks | `#D8B98F`, `#DEBF94`, `#E1C8A3` |
| Warm wood furniture | `#B2774E`, `#D59D74` |
| Outline / darkest | `#160802`, `#262D2F` |
| Sage-green walls | `#A8BEAF`, `#BCCEAD`, `#819A8D` |
| Off-white walls, rugs | `#ECE0D0`, `#EAE6DF`, `#F6F3EF` |
| Ground tiles | `#E3DED6` with `#CFC8BD` grout |
| Accents | teal `#2F7F7A`, mint `#6DBFA6`, terracotta `#D9876A`, mustard `#E9C25A` |

## Characters

- Smooth, rounded one-piece bodies (no visible joints), outlined like the set. Shade characters in 3 soft tones (lit, mid, shadow) rather than one hard step; `toon3()` in `toon_chars.py` does this.
- Proportions: the owner is about 1.55 m with a head about 1/4.5 of the height. A grown cat reaches the owner's mid-shin (about 0.25 m at the shoulder) with a big round head; kittens are smaller.
- **Owner** (`C.person`): big round head, small black dot eyes set low and wide, no nose, a tiny mouth that opens to an "o", a hair cap with a jagged fringe down to just above the eyes, T-shirt with sleeve hems, long trousers, white sneakers, mitten hands with a thumb. Give each channel its own owner by changing hair style and colour, shirt, trousers and skin; the demo uses an auburn bob, a mustard shirt and grey trousers.
- **Cats** (`C.cat`): almond eyes in a coloured iris with a slit pupil and a small highlight, pink nose, white whisker pads and chin, pink ear insides, cheek tufts that break the outline, a white bib on bicolour coats, and a few broad soft stripes on tabbies (painted in the rest pose so they do not slide). Show emotion with the pose: arched back, tail straight up, ears flat, mouth open for a hiss.
- Use 1–3 characters.

## Camera language (one continuous camera)

| Move | Use |
|---|---|
| Slow orbit around the action at eye level | reactions, a step being done |
| Low dolly at animal height | cats sniffing, hiding, staring |
| Whip-pan or a fly-through a doorway or over a cut wall | getting to the next room (instead of a cut) |
| Crane up to a high 3/4 or top-down view of the whole dollhouse | layout rules, "where things go" (add map pins) |
| Push into the wall clock while the hands spin, then pull out | time passing |
| An object (a bag, a towel) swept across the lens | a wipe from one beat to the next |
| The same move played backwards with ◀◀ | rewind: "that was the wrong way" |

Camera settings: about a 35 mm lens equivalent, slight height above the floor, always moving a little. Ease into and out of every beat (bezier), and hold about 0.5–1 s on the framing that matches the key word.

## Prompt block (concept art and textures only)

```text
cozy life-sim game, 3D cel-shaded toon render, cut-away dollhouse apartment with the front wall removed, floating on a pale grey tiled ground,
flat colours, clean even dark-brown ink outlines, hand-drawn wavy wood grain floor, soft even daylight, small soft contact shadows,
pastel walls, simple rounded furniture, characters with round heads, dot eyes and chunky simple limbs, 9:16 vertical
```
