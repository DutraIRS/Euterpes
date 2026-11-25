# Illustrations for "Orpheus' Journey"

The first-run adventure (`euterpes/ui/tutorial.py`) shows one picture across the top of its card for the
prologue, each of the eleven chapters and the finale: **13 images**. This page says exactly how each one
should look, and gives a prompt ready to paste into an image model or to hand to an illustrator.

The story is the descent itself: Orpheus enters the cave that leads down, and each chapter is a
stage on the way to the throne of Hades. The gate, the Styx and its far shore, the stair, the
rivers, the meadows of asphodel, a passage and the last stair. Places under the open sky belong to
the underworld's own country (the myths give it plains and a pale sun of its own).

The program works without them: while a file is missing, the card draws a soft purple banner with the
chapter's symbol. Add the pictures one at a time if you like; each file replaces its banner as soon as it
is in the folder.

## Files

| | |
|---|---|
| Folder | `euterpes/resources/quest/` (packaged by the PyInstaller spec, which copies all of `resources`) |
| Names | exactly the names in the table below, lower case, `.png` |
| Format | PNG, sRGB, 8-bit, **opaque**: no transparency, the picture fills the top of the card edge to edge |
| Size | **1200 × 400 px** (3:1). The card shows it 384 × 128 points wide, so it stays sharp at 300 % scaling |
| Other sizes | Accepted: the program scales the picture to cover the banner and crops the overflow evenly from the sides and the top and bottom. If your tool cannot make 3:1, make 16:9 or 2:1 and crop to 1200 × 400, keeping the subject in the middle |
| Weight | Under 400 KB each (for example `pngquant --quality 70-90`) |

The card is white in the light themes and dark grey in the dark ones, and the picture sits flush against the
card's top edge with its two top corners rounded. Mid-tone backgrounds work in every theme. Keep the
subject inside the **central two thirds**: the sides can be cropped, and on a narrow window the card is
the same width, so nothing is lost, but a face or an object on the very edge reads badly at 128 points tall.

## The images

| # | File | Used for | Chapter's skill |
|---|---|---|---|
| 1 | `prologue.png` | the offer, before the adventure starts | none |
| 2 | `silence.png` | Chapter 1, The Silent Strings | Play the music |
| 3 | `feather.png` | Chapter 2, The Tuning of the Lyre | Edit the text |
| 4 | `eye.png` | Chapter 3, The Eye of the Ferryman | Click a note |
| 5 | `stones.png` | Chapter 4, The Stepping Stones of the Styx | Drag a note on the staff |
| 6 | `crack.png` | Chapter 5, The Cracked Lyre | Break and mend the text |
| 7 | `pulse.png` | Chapter 6, The Stair of Heartbeats | The metronome |
| 8 | `tempo.png` | Chapter 7, The Rivers of Time | Change the tempo |
| 9 | `chorus.png` | Chapter 8, The Chorus of Shades | Practice |
| 10 | `fork.png` | Chapter 9, Apollo's Tuning Fork | The tuner |
| 11 | `glass.png` | Chapter 10, The Lamp of Hermes | Zoom |
| 12 | `keep.png` | Chapter 11, The Last Stair | Save |
| 13 | `finale.png` | the end | none |

The same file shows on the chapter's card and on the card that says "Skill learned!" after it.

## One style for all thirteen

Use the same style prefix for every image, so the set looks like one picture book.

- **Look:** an ancient Greek vase painting reimagined as a calm modern illustration: flat shapes with soft
  gradients, a thin darker tone of each colour for edges instead of black outlines, a subtle paper or
  terracotta grain. Quiet, warm and a little magical; never scary or violent, even in Hades. Think of a
  modern picture book drawn for a calm desktop program.
- **Palette:** the program's own colours, so the card and its picture belong together.
  - Lyre purple `#6b4fa0` and light lavender `#b9a2e0`: the strings, the music, the magic, Euterpe's glow.
  - Terracotta `#c2693c` and sand `#ecd9b8`: clay, stone, the Greek ground and sky at dusk.
  - Night blue `#2a3350` and deep indigo `#1c2238`: the descent and the underworld (never pure black).
  - Gold `#e0b04a`: lamplight, the sun, the tuning fork.
  - River teal `#2f8f8a`: the Styx and water.
  - Pink `#e0457b`: used once or twice only, for Eurydice's heartbeat and love.
  - Avoid pure white and pure black areas; backgrounds in desaturated mid-tones.
- **Light:** soft, diffuse, slightly glowing, with small sparkles where the music is.
- **Composition:** a wide 3:1 banner, the subject centred, lots of calm space around it, one clear focal
  point, readable at 128 points tall. Strong simple shapes beat detail.
- **No text:** no letters, words, numbers or runes anywhere. The program is translated into eleven
  languages. Music notation is allowed, but only as symbols: staves, notes, rests, clefs, never words.
- **Recurring characters:** keep them identical across the set.
  - **Orpheus:** a young man with dark curly hair and a laurel wreath, a plain cream tunic with a lyre-purple
    cloak and sandals, a lyre on a strap over his shoulder. Gentle, a little anxious, determined. He is
    often seen from behind or in profile so that the reader can step into his place.
  - **Euterpe:** the Muse of music: a tall calm woman in a pale lavender gown with a gold-edged sash,
    long dark hair tied with a lavender ribbon, holding an aulos (a double flute). She is made of soft
    light: her edges glow and fade into lyre-purple sparkles, which is how she "speaks from the strings of
    his lyre". She never carries a weapon and is never frightening.
  - **The lyre:** the one from the program's icon: two curved arms, seven straight strings, a rounded base,
    in lyre purple with gold fittings. It appears in most pictures.
  - **Eurydice:** only ever seen at a distance, in the finale, as a soft pink-and-white figure in the
    light. No close face.
  - **The underworld:** a calm, beautiful twilight place, not a horror scene: a long stone stair, a still
    teal river, indigo mist, lamps. No skulls, no monsters, no flames.

**Style prefix** (paste before each scene prompt):

> Calm modern picture-book illustration inspired by ancient Greek vase painting: flat shapes with soft
> gradients and subtle grain, thin darker-tone edges instead of black outlines, palette of lyre purple
> #6b4fa0, lavender #b9a2e0, terracotta #c2693c, sand #ecd9b8, night blue #2a3350, gold #e0b04a and teal
> #2f8f8a, desaturated mid-tone background, soft diffuse glowing light with small sparkles, wide 3:1
> banner composition with the subject centred and calm empty space around it, no text, no letters, no
> numbers. Characters: Orpheus, a young man with dark curly hair and a laurel wreath in a cream tunic and
> a purple cloak, a lyre over his shoulder; Euterpe, the Muse of music, a tall calm woman in a pale
> lavender gown made of soft glowing light, holding a double flute.

## The scenes

Each scene says what to show, where the eye should go, and what the picture must make a reader feel.

### 1. `prologue.png`: the offer

Orpheus stands at the mouth of a dark cave at dusk, seen from behind, the lyre on his back. Far above the
cave, small and faint, the stars. Beside him, half-formed in lavender light that rises from the strings of
the lyre, Euterpe leans towards his shoulder, as if whispering. **Focus:** the glow between the lyre and
Euterpe. **Feeling:** a quiet beginning, an invitation, the weight of the task. Background: night blue
fading to sand at the horizon.

> *Prompt:* Orpheus seen from behind at the mouth of a cave at dusk, his lyre on his back; Euterpe, a
> figure of soft lavender light, rises from the strings of the lyre and whispers at his shoulder; stars
> above, a sand-coloured horizon line.

### 2. `silence.png`: The Silent Strings

Close on the lyre propped against a stone: its seven strings hang slack and grey, and a few tiny faded
music notes lie on the ground like fallen leaves. One string, the middle one, has just begun to glow
purple. Euterpe's hand, glowing, hovers over the strings without touching them. **Focus:** the one glowing
string. **Feeling:** waiting, stillness, a spark about to start.

> *Prompt:* a lyre leaning on a stone, its seven strings slack and grey, tiny grey music notes on the
> ground like fallen leaves, one string glowing purple, a luminous hand hovering over the strings.

### 3. `feather.png`: The Tuning of the Lyre

Orpheus kneels beside the lyre and turns a tuning peg at the top of one arm with great care. The strings
are now purple and a row of small bright notes rises from them, one of them being nudged up a step by his
finger. A faint staff of five thin lines floats behind, as if the notes were being written in the air.
**Focus:** his hand on the peg and the one note moving. **Feeling:** careful craft, changing a little to
make it better.

> *Prompt:* Orpheus kneeling, turning a tuning peg of his lyre, a row of glowing notes rising from the
> strings with one note nudged upwards, a faint five-line staff floating behind them.

### 4. `eye.png`: The Eye of the Ferryman

The river Styx at dusk, still and teal, with a small ferry in the middle distance. The ferryman is only a
hooded silhouette with a long pole and one large calm golden eye in the shadow of his hood, looking at a
page of music that hovers above the water. Where the eye looks, one note on the page glows, and a matching
spark rises from the water below it. **Focus:** the eye and the glowing note, joined by a thin line of
light. **Feeling:** being seen, two things answering each other. Not menacing.

> *Prompt:* a calm teal river at dusk, a hooded ferryman silhouette with one large golden eye looking at a
> floating page of music, one note glowing where he looks, a spark answering from the water.

### 5. `stones.png`: The Stepping Stones of the Styx

Flat stepping stones crossing the teal river, each a different height, as if they were notes climbing a
staff. Orpheus, in profile, stoops to lift one stone by its edge to set it a step higher; the stone he lifts
glows lavender and has a faint dotted line showing where it will land. Five faint horizontal lines run
across the whole scene, behind the stones, so the stones read as notes on a staff. **Focus:** the lifted
stone and its dotted line. **Feeling:** moving something up or down with your own hand.

> *Prompt:* stepping stones across a teal river at different heights like notes on a five-line staff,
> Orpheus in profile lifting one glowing stone to set it a step higher, a dotted line showing where it will
> land.

### 6. `crack.png`: The Cracked Lyre

The wooden arm of a lyre, large in the picture, with a jagged crack in the wood glowing red-orange (use a
warm terracotta, not a harsh red). Orpheus's hands bind it with a fine golden thread, closing the crack.
A small, worried Euterpe-light looks on from the corner, smiling a little. **Focus:** the crack being
bound. **Feeling:** something wrong being put right, not a disaster.

> *Prompt:* a close view of the wooden arm of a lyre with a jagged crack glowing terracotta, hands binding
> it with a golden thread, a small glow of Euterpe looking on from the corner.

### 7. `pulse.png`: The Stair of Heartbeats

A stone stair going down into soft indigo mist. On each step, a faint pink glow in the shape of a heart
pulses, getting smaller with distance, evenly spaced like the beats of a metronome. Orpheus, small, on the
top step, with the lyre, stands in time with them. In the mist ahead, a single large pink pulse. The only
pink in the set so far. **Focus:** the line of evenly spaced pink pulses leading away. **Feeling:** steady
time, a heartbeat to follow, love ahead.

> *Prompt:* a stone stair descending into indigo mist, evenly spaced faint pink heart-shaped glows on the
> steps getting smaller with distance, Orpheus small at the top with his lyre, one large soft pink pulse in
> the mist ahead.

### 8. `tempo.png`: The Rivers of Time

A teal river that flows in two ways: on the left it is wide, slow and glassy, with slow big ripples; on the
right it runs narrow and fast, with long streaks and small bright foam. Between them, floating in the air,
a half-circle tempo dial in gold, with its needle in the middle. Orpheus stands on the bank in profile with
the lyre, turning his head from one to the other. **Focus:** the gold dial where the slow and fast water
meet. **Feeling:** time bending, slower and faster.

> *Prompt:* a teal river wide and slow and glassy on the left and narrow and fast with streaks on the right,
> a golden half-circle dial floating where they meet, Orpheus on the bank with his lyre turning to look.

### 9. `chorus.png`: The Chorus of Shades

A circle of gentle translucent figures in pale blue-lavender, the shades, seated in a half ring in the
twilight, singing: their mouths softly open, their outlines made of drifting music notes. A gap is left in the
ring, a place about the size of one person, lit by a warm gold spot of light: Orpheus's place, where his own
part goes. Orpheus stands at the edge of the gap about to step in, the lyre ready. **Focus:** the lit gap.
**Feeling:** being invited to join in, a part of your own among others.

> *Prompt:* a half ring of gentle translucent pale-lavender figures made of drifting music notes, singing in
> twilight, a gap in the ring lit by a warm gold spot, Orpheus at its edge with his lyre about to step in.

### 10. `fork.png`: Apollo's Tuning Fork

A great golden tuning fork, as tall as a tree, standing in the sand like a monument, glowing at its two
prongs. Rings of soft gold light spread out from it in the air, like ripples. Orpheus, tiny at its foot,
holds up the lyre and plucks one string; a lavender ring from the string reaches out and meets the nearest
gold ring, and where they meet there is a small bright star. **Focus:** the star where the gold and
lavender rings meet. **Feeling:** matching one true note.

> *Prompt:* a huge golden tuning fork standing in sand like a monument, concentric rings of gold light
> spreading from its prongs, tiny Orpheus at its foot plucking his lyre so that a lavender ring meets a gold
> ring in a small bright star.

### 11. `glass.png`: The Lamp of Hermes

A dim stone passage in indigo. In the middle, a small winged golden lamp (Hermes's lamp, with two tiny wings
and a flame) hangs in the air and lights a circle of the wall. In that circle, written on the wall in thin
lines, a few bars of music are shown **large and clear**; outside the circle they are small and faint. The
edge of the circle is like the rim of a magnifying glass, in gold. Orpheus's face is lit from below by the
lamp. **Focus:** the lit circle where the music is large. **Feeling:** looking closer, seeing clearly.

> *Prompt:* a dim indigo stone passage, a small winged golden lamp lighting a circle on the wall like a
> magnifying glass, inside the circle a few bars of music drawn large and clear, outside it small and
> faint, Orpheus lit from below by the lamp.

### 12. `keep.png`: The Last Stair

The long stone stair, seen from above and behind Orpheus as he starts down it, the lyre on his back
humming, a faint lavender glow around it. In his left hand a scroll of music, tied with a purple ribbon,
which he is just tucking into his cloak: his song, saved. Below, the stair winds down into deep indigo, with
tiny gold lamps along it. **Focus:** the scroll going into the cloak and the glow of the lyre. **Feeling:**
leaving safely, everything carried with you.

> *Prompt:* Orpheus seen from above and behind starting down a long stone stair, his lyre glowing lavender
> on his back, tucking a scroll of music tied with a purple ribbon into his cloak, tiny gold lamps along the
> stair winding into indigo.

### 13. `finale.png`: the end

The bottom of the stair opens into a wide, quiet, luminous cavern. The lyre, held up in Orpheus's raised
hand, rings: concentric lavender rings of light spread from it like a bell. At the far end, small and
distant in a soft pool of warm gold and pink light, the figure of Eurydice, turning towards him. Euterpe,
behind Orpheus, gives a small bow, smiling. The only picture in the set that is *bright*. **Focus:** the
rings of the lyre and, far off, the pink figure. **Feeling:** triumph and relief, with a little hope, and
the quiet "do not look back".

> *Prompt:* a wide luminous quiet cavern, Orpheus holding up a lyre from which concentric lavender rings of
> light spread like a bell, far away a small figure of Eurydice in a pool of warm gold and pink light
> turning towards him, Euterpe a lavender light behind him giving a small bow; the brightest picture of the
> set.

## The pictures shipped now, checked against their scenes

Checked on 2026-11-25, each 1200 × 400, opaque, under 400 KB. All thirteen were redrawn on
2026-11-25 in one inked, lightly shaded picture-book look, with the same Orpheus, Euterpe and lyre.

| File | Matches its scene? | To adjust in a better version |
|---|---|---|
| `prologue.png` | Yes: Orpheus from behind at the cave mouth, Euterpe whispering at his shoulder, stars, a sand horizon. | None. |
| `silence.png` | Yes: slack grey strings, fallen grey notes, one string glowing, Euterpe's hand. | None. |
| `feather.png` | Yes: his hand on the peg, notes rising on a staff in the air. | Euterpe is not in it; fine on its own. |
| `eye.png` | Yes: the golden eye's beam to one note, the spark answering from the water. | None. |
| `stones.png` | Yes: the glowing lifted stone, its dashed place a step higher, the staff across the river. | None. |
| `crack.png` | Yes: the crack in the lyre's own arm, bound with gold thread, Euterpe worried and kind. | None. |
| `pulse.png` | Yes: the stair of evenly spaced pink hearts, one large heart ahead. | Orpheus stands near the left edge. |
| `tempo.png` | Yes: one gold half-circle dial, the slow and the fast water, one Orpheus. | Olive trees and a bright sky read as above ground; a dimmer, misty sky would sit better below. |
| `chorus.png` | Yes: the half ring of shades, the lit gap, Orpheus stepping in, Euterpe behind. | Bookshelves stand in the cave walls, which the scene does not ask for. |
| `fork.png` | Yes: the golden fork in the sand, its rings, the star where the lavender ring meets them. | None. |
| `glass.png` | Yes: the winged lamp, its light a golden rim on the wall with the music large inside and small outside. | None. |
| `keep.png` | Yes: the spiral stair from behind, lamps along it, the glowing lyre, the scroll in hand. | None. |
| `finale.png` | Yes: the ringing lyre, Eurydice far off in warm light turning to him, Euterpe smiling behind. | None. |

None of them contains letters or numbers.

## Checking them

1. Put the files in `euterpes/resources/quest/`.
2. Run `python tools/screenshots.py` and look at `tutorial-light.png` and `tutorial-dark.png`, or open the
   program and choose **Help ▸ Orpheus' Journey**.
3. Look at each card at 100 % and 150 % scaling, in a light and a dark theme: the subject must be clear at
   128 points tall, with nothing important in the outer sixths.
4. Check that no picture contains letters or numbers.
