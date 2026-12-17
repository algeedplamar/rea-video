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
- Reference layout (only for remaking the reference): a living room (terracotta arched wall, brown sofa with cream, yellow and green cushions, a cat tree, a round beige rug with ring lines); a bedroom (yellow bedspread, green curtains, white wardrobe, a bedside lamp); and a hallway (teal front door, a round gold mirror, a wall clock, a checked runner rug, a coat rack). For a new video, design your own rooms with the same palette and rules.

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

- Low-poly with rounded shapes: big round head, dot eyes, a small mouth, simple limbs, slightly chunky. Use the same toon shader and outline as the set.
- Rig with simple bones. Limbs may bend softly ("rubber hose"); that is part of the style.
- **Owner**: the reference's owner is a woman with a dark chin-length bob, a teal T-shirt, dark navy jeans and white socks. Use her only to remake the reference itself. For a new video, design your own owner in the same proportions, for example a man with short curly dark hair and round glasses, a mustard sweater, grey trousers and striped socks.
- **Animals**: chunky bodies with markings in 2–3 flat colours. Show emotion with the pose: fur puffed into a jagged silhouette (swap in a spiky mesh), ears flat, back arched, tail up.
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
