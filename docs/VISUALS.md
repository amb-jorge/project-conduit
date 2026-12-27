# The Remaster look

Everything here is optional and starts at **Original**. *Look* in the launcher or in *Pause > Settings* sets it all with one switch; *Custom* shows the parts.
In the game a change is seen at once.

![Graphics, Detail](img/detail.png)

None of it is ray tracing. Reflections and shadows in corners are worked out from the picture and its depth: what is outside the picture cannot appear in them.

| Part | What it does | Code |
|---|---|---|
| **Colour Style** | a colour grade after the game's last scene pass and before the HUD, which keeps its colours. *Modern* goes with the Remaster look | `rsx_look.c` |
| **Light Glow** | a soft halo around lamps, neon, sky and lightning | `rsx_look.c` |
| **Modern Effects** | *1* darker corners (ambient occlusion) and light shafts; *2* adds bounced light and damp ground; *3* wet streets that mirror lamps and houses | `rsx_look.c` |
| **Materials** | a pass between the game's surfaces and its lights: relief taken from the drawing of the texture, darker joints, and gloss. The game gives nearly everything in the city a gloss of 0 | `rsx_look.c` |
| **Sun Shadows** | the sun's map grows from 1024² to 2048² or 4096², and the edge gets softer with the distance from what casts it. *Ultra* adds small contact shadows | `rsx_d3d12_backend.c` |
| **PS3 Haze and Blur** | takes away what veils the picture: a blurred quarter-size copy of the lights, the blur of the distance, and a haze that takes colour and contrast. The pause page is white because of the same three, so there the picture goes back to the game's own | `rsx_d3d12_backend.c` |
| **Textures** | HD packs made from your own game: [TEXTURES](TEXTURES.md) | `rsx_texhd.c` |

The shaders of `rsx_look.c` can be changed while the game runs: `LOOK_HLSL=<file>`. `scripts\reborn\bench\hlsl.py` compiles all of them without the game.

## What it costs

On an RTX 3070 at 1440p with DLSS Quality the processor is the limit, so the frame rate hardly changes: 109.0 fps with Remaster at the bridge against 108.4
without the effects. The graphics card does more work, which a weaker one will notice: use *Remaster Light* there.

The HD textures take about 3.9 GB of graphics memory.

## Checked and not checked

Seen working: Archer Square, the bridge, a long walk through the city, day and sunset light, with and without an upscaler, saved and loaded again.
Not checked: interiors, night, cutscenes, AMD cards, HDR screens.
