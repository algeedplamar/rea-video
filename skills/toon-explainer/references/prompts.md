# Prompt templates

`{STYLE}` is the style block from `style-bible.md`. Write prompts in English even when the video is in another language. Describe only what should be there; image and video models handle "no X" badly.

## 1. Set master (text-to-image)

```text
{STYLE}. High three-quarter overhead view of the whole dollhouse apartment: {rooms, left to right, with their key furniture}.
All rooms visible at once, open ceiling, floating on a pale grey tiled ground, empty of characters.
```

## 2. Character sheet (text-to-image, then edit with the set master as a style reference)

```text
{STYLE}. Character turnaround sheet on a plain off-white background: {character description}, shown front, side and back,
full body, same scale, neutral standing pose, flat colours, thick dark-brown outline.
```

## 3. Room plate (image edit of the set master)

```text
Using the reference image, show only the {room} from eye level, as if the camera stands at the open front of the dollhouse,
keeping the same furniture, colours and outlines. Floor edge and grey tiles visible at the bottom. 9:16 vertical.
```

## 4. Keyframe (image edit of the room plate + character sheets)

```text
{STYLE}. In the {room} from the reference, {framing: wide / mid / low close-up at cat height}.
{Character A} {pose and action, mid-action}, {position in frame: left third / centre / right foreground}.
{Character B} {pose}, {position}. {Prop} on the floor {where}. Same characters as the reference sheets.
```

Tips:
- Pick the most expressive frame of the action (the hiss with fur up, the paw mid-swipe), not the start of it.
- Leave the lower 35% of the frame calm (floor), because the captions sit there.

## 5. Image-to-video motion prompt

Write one action and one camera move, in the present tense, plus an ending state.

```text
{Character} {single action}, {secondary motion: tail swish / ears flatten / curtain sways}.
Camera {slowly pushes in / pans left / tilts down / stays still} {amount}. Ends with {final pose}.
Flat cel-shaded cartoon style, outlines steady, set unchanged.
```

Examples from the reference:
- `The tuxedo kitten steps out of the carrier, both cats freeze and puff up their fur and hiss, the orange tabby arches its back. Camera slowly pushes in. Ends with both cats facing each other, fur raised.`
- `The woman flings the teal door open and a cartoon dust cloud bursts out with paws and tails poking from it. Camera still. Ends with the cloud filling the doorway.`
- `Camera pushes in to the round wall clock and the hands spin quickly forward, then pulls back to show the woman walking in with the carrier.` (clock transition)

## 6. Overlay assets (text-to-image on a flat background, then cut out)

- Item card: `flat game UI inventory card, rounded rectangle, lilac fill, darker purple title tab reading "{word}", simple flat icon of {object} in the centre, thick dark outline, isolated on plain white`
- Map pin: `flat game map pin, teardrop shape, white border, round portrait of {character head} inside, thick dark outline, isolated on plain white`
- Rewind: draw it with code instead (two white triangles with a black 6 px outline). It is cleaner than generating it.

Write any text on a card in the video's language, and check the spelling on the image; regenerate or overlay real text if it is wrong.
