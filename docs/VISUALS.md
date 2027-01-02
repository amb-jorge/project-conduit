# The Remaster look

Everything here is optional and starts at **Original**. *Look* in the launcher or in *Pause > Settings* sets it all with one switch; *Custom* shows the parts.
In the game a change is seen at once.

| Look | |
|---|---|
| **Original** | the picture of the game |
| **Remaster Light** | the new Remaster with lighter materials and shadows, for handhelds and weaker cards |
| **Remaster** | made anew in 0.3.0: clean light, lively colours that are not oversaturated, clear distance, sky with depth |
| **Remaster Classic** | the Remaster of the versions before: warmer, with more glow and wet streets that mirror lamps and houses |

Who had *Remaster* or *Remaster Light* gets the new one with the update, once. *Remaster Classic* brings the other one back.

![Settings, Picture](img/detail.png)

None of it is ray tracing. Reflections and shadows in corners are worked out from the picture and its depth: what is outside the picture cannot appear in them.

| Part | What it does | Code |
|---|---|---|
| **Colour Style** | a colour grade after the game's last scene pass and before the HUD, which keeps its colours. *Modern* goes with the Remaster look | `rsx_look.c` |
| **Extra Light Glow** | a soft halo around lamps, neon, sky and lightning | `rsx_look.c` |
| **Modern Effects** | *1* darker corners (ambient occlusion) and light shafts; *2* adds bounced light and damp ground; *3* wet streets that mirror lamps and houses. *Natural* (4) is the new Remaster: light from the sky and from surfaces nearby, colour by colour livelier, distance without the brown veil, wet ground in moderation | `rsx_look.c`; *Natural*: `rsx_look2.hlsl`, `rsx_look2.h` |
| **Materials** | a pass between the game's surfaces and its lights: relief taken from the drawing of the texture, darker joints, and gloss. The game gives nearly everything in the city a gloss of 0 | `rsx_look.c` |
| **Sun Shadows** | the sun's map grows from 1024² to 2048² or 4096², and the edge gets softer with the distance from what casts it. *Ultra* adds small contact shadows | `rsx_d3d12_backend.c` |
| **Bloom**, **Haze**, **Distance Blur** | take away what veils the picture, each by itself: a blurred quarter-size copy of the lights, a haze that takes colour and contrast, and the blur of the distance. The pause page is white because of the same three, so there the picture goes back to the game's own | `rsx_d3d12_backend.c` |
| **Textures** | HD packs made from your own game: [TEXTURES](TEXTURES.md) | `rsx_texhd.c` |

The shaders of `rsx_look.c` can be changed while the game runs: `LOOK_HLSL=<file>`. `src\bench\hlsl.py` compiles all of them without the game, and
`src\bench\look_lab.c` runs those of *Natural* on recorded views.

## What it costs

On an RTX 3070 at 1440p with DLSS Quality, at the bridge, the graphics card is the limit now. The new *Remaster* effects take 0.28 ms of a frame there
(167 fps without them, 160 with), the ones of *Remaster Classic* more (151). *Ultra* sun shadows cost about 0.1 ms. A weaker card will notice it more: use
*Remaster Light* there.

The HD textures take about 3.9 GB of graphics memory.

## Checked and not checked

Seen working: Archer Square, the bridge, a long walk through the city, day and sunset light, with and without an upscaler, saved and loaded again.
Not checked: interiors, night, story films, AMD cards, HDR screens.
