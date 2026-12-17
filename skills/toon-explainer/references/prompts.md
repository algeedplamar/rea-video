# Prompts: concept art, textures and overlays

The real pipeline is a 3D scene (`style-bible.md`). Image models are useful *before* modelling, for concept art, character turnarounds and flat hand-drawn textures. Video models are not used. `{STYLE}` is the prompt block at the end of `style-bible.md`. Write prompts in English even when the video is in another language, and describe only what should be there.

## Concept art (for the modeller)

Set master:

```text
{STYLE}. High three-quarter overhead view of the whole cut-away dollhouse apartment: {rooms, left to right, with their key furniture}.
All rooms visible at once, open ceiling, interior walls with doorways, floating on a pale grey tiled ground, empty of characters.
```

Character turnaround:

```text
{STYLE}. Character turnaround sheet on a plain off-white background: {character description}, front, side and back, full body,
same scale, neutral pose, flat colours, even dark-brown ink outline.
```

## Flat textures (paint onto the 3D models)

```text
Seamless flat 2D texture, top-down, light honey wooden floor planks {#DEBF94}, wavy darker grain lines {#C49E70} drawn as thin ink strokes,
no shading, no photo detail, square tile.
```

Do the same for rugs with ring lines, the checked runner, the cushions and the picture frames. Check that the colours match the palette hexes.

## Game-UI overlays

- Item card: `flat game UI inventory card, rounded rectangle, lilac fill, darker purple title tab reading "{word}", simple flat icon of {object} in the centre, thick dark outline, isolated on plain white`
- Map pin: `flat game map pin, teardrop shape, white border, round portrait of {character head} inside, thick dark outline, isolated on plain white`
- Rewind: draw it with code (two white triangles with a black 6 px outline). It is cleaner than generating it.

Write any card text in the video's language, check the spelling, and set real text over the card if the model gets it wrong.

## No AI-video fallback

Earlier versions offered chained image-to-video clips as a fallback. That produces cuts and drifting geometry, which is not this format. Blender is required (`SKILL.md`, step 0). Use image models only for concept art, textures and UI overlays.
