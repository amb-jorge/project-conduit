# Settings

Almost everything is in the launcher (*Settings*, *Components*, *Extras*) or in the game (*Pause > Settings*). Both write to the same files, in
the `cache` folder beside `ProjectConduit.exe`:

![Settings in the launcher](img/settings.png)

- `settings.ini`: what the game's own menu has too
- `launcher.ini`: the rest

Each line is `NAME=value`. The names are environment variables of the engine; any other switch below can be tried by adding its line to `launcher.ini`.

## Picture

| Menu | Name | Values |
|---|---|---|
| Resolution | `RES_SCALE` | `1` 720p, `1.5` 1080p, `2` 1440p, `2.5` 1800p, `3` 2160p |
| Picture Shape | `ASPECT` | `auto`, `16:9`, `16:10` (more picture above and below) |
| Upscaling and its Quality | `UPSCALER` | `off`; `dlaa`, `dlss_quality`, `dlss_balanced`, `dlss_performance`; `xess_…` and `fsr_…` with `native`, `quality`, `balanced`, `performance` |
| DLSS Model (NVIDIA RTX only) | `DLSS_PRESET` | `0` best picture, `E` faster (171 instead of 160 fps on an RTX 3070 at the bridge; an older model, may leave more traces behind moving things) |
| Frame Generation and Multiply by | `FSR_FG` | `0` off, `1` FSR 2x, `2` XeSS 2x, `3` `4` XeSS 3x 4x (Intel Arc), `5` `6` `7` DLSS 2x 3x 4x (needs MFG-Unlocker) |
| Frame Rate Limit | `UI_FPS_CAP` | `0` = the monitor's rate, `999` no limit, or 30 to 240 |
| Low Latency | `LOW_LATENCY` | `0` off, `1` on (any card), `2` with NVIDIA Reflex, `3` Reflex + Boost |
| Buffering | `PRESENT_BUFFERS` | `3` triple, `2` double |
| Sharp HUD (only with upscaling) | `HUD_NATIVE` | `0`, `1`: health, map and text at the size of the screen |
| Map Symbols | `MAP_ICONS` | `1` drawn again and sharp, `0` the game's |
| Skip Intro Logos | `SKIP_INTRO` | `0`, `1` |
| Display Mode | `FULLSCREEN` | `1`, `0`; F11 while playing |
| Screen Refresh Rate | `SCREEN_HZ` | `0` as in Windows, `max` the highest, only while the game runs |
| FPS Counter | `SHOW_FPS` | `0`, `1`, `2` also the time of each picture and the slowest 1 % of the last ten seconds; F1 while playing. With frame generation: *FPS* is what the game draws, *FG* what reaches the screen |
| VSync | `PRESENT_VSYNC` | `1`, `0`; always off with frame generation |
| Game Language | `PS3_LANG` | `english` (default), `british`, `portuguese`, `spanish`, `french`, `german`, `italian`, `dutch`, `polish`, `russian`, `korean`, `chinese_t`; the menus list those on your disc |
| Language of these menus | `LAUNCHER_LANG` | `en` (default), `pt` |
| Look by itself (*Extras > Updates*) | `UPDATE_AUTO` | `1`, `0`: look for a new version once a day |

Upscaling and frame generation count from the next start of the game. The menus ask first whose (NVIDIA, Intel, AMD) and then how, and only offer what the graphics
card can do:

| | Needs |
|---|---|
| DLSS, DLAA | an NVIDIA **RTX** card. GTX, MX and older ones have no DLSS |
| DLSS frame generation (mod) | an RTX card, MFG-Unlocker and NVIDIA driver 621.24 or newer |
| XeSS | any card whose driver has shader model 6.4 |
| XeSS 3x, 4x | Intel Arc |
| FSR | any card whose driver has shader model 6.2 |

A choice that the card does not have, from a file of another PC for example, is replaced by the nearest one: XeSS instead of DLSS.

## Detail

| Menu | Name | Values |
|---|---|---|
| **Look** | | *Original*, *Remaster Light*, *Remaster*, *Remaster Classic* set the nine rows below together. Change one of the first seven and it says *Custom* |
| Bloom | `BLOOM` | `0` Original, `1` Less, `2` Off: the game's own glare around lights and sky. Changes at once |
| Haze | `HAZE` | `0` Original, `1` Less, `2` Off: the game's veil over what is far away. Changes at once |
| Distance Blur | `FAR_BLUR` | `0` Original, `1` Less, `2` Off. Changes at once |
| Colour Style | `LOOK` | `0` Original, `1` Warm, `2` Sunset, `3` Cinema, `4` Vivid, `5` Cold, `6` Modern |
| Extra Light Glow | `LIGHTS` | `0` off, to `3`: ours, on top of the game's bloom |
| Modern Effects | `MODERN` | `0` off, `4` natural, `1` shadows and light, `2` full, `3` wet streets |
| Materials | `MATERIALS` | `0` to `2` |
| Sun Shadows | `SHADOW_HD` | `0` Original, `1` Soft, `2` Ultra |
| Textures | `TEX_HD` | `0` Original, `1` HD, `2` Remaster; only with the [packs](TEXTURES.md) |
| Sharpness | `OUT_SHARP` | `0` to `1` |
| Shadow Distance | `SHADOW_DIST` | `1` PS3 (30 m), `1.5`, `2`, `3`: the near ones get a little coarser, so best with *Soft* or *Ultra* |
| Shadows | `SHADOWS` | `1`, `0` |
| Texture Filtering | `TEX_ANISO` | `-1` as the game, `0` bilinear, `4`, `8`, `16` |
| Mipmaps | `TEX_MIPS` | `1`, `0` |
| Detail Distance | `LOD_CLASS_SCALE` | `1` PS3, `1.5`, `2`: costs processor time |
| Far Detail | `LOD_LIGHT` | `0` Original, `1` Lighter Shadows, `2` Light, `3` Lighter: distant things take their plain form earlier, for more fps. Changes at once |
| People and Traffic | `CROWD` | `0` Original, `1` Fewer (60 %), `2` Few (35 %). Changes at once |
| City Blocks in Full | `CITY_BLOCKS` | `8` PS3, `10`, `12`, `16`: how many blocks around you are the real ones; costs fps. Changes at once |
| Parkour Grab Search | `JUMP_HZ` | `0` every frame, `120`, `90`, `60`, `30` times a second: less work while Cole is in the air |
| Parked Cars | `CAR_PARK_SCALE` | `1` PS3, `1.5`, `2`, `3` |

| Look | `BLOOM` | `HAZE` | `FAR_BLUR` | `LOOK` | `LIGHTS` | `MODERN` | `MATERIALS` | `SHADOW_HD` | `TEX_HD` |
|---|---|---|---|---|---|---|---|---|---|
| Original | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Remaster Light | 2 | 1 | 2 | 0 | 0 | 4 | 1 | 1 | 1 |
| Remaster | 2 | 1 | 2 | 0 | 0 | 4 | 2 | 2 | 2 |
| Remaster Classic | 2 | 1 | 2 | 6 | 2 | 3 | 2 | 2 | 2 |

Until 0.3.6 bloom, haze and distance blur were one setting, `PS3_SOFT`. A file that still has it is converted at the next start.

## Controls

| Menu | Name | Values |
|---|---|---|
| Vibration | `PAD_RUMBLE` | `1`, `0` |
| Stick Deadzone | `PAD_DEADZONE` | per cent, `10` |
| Move Stick and Camera Stick Dead Zone | `PAD_DZ_LEFT`, `PAD_DZ_RIGHT` | the game's own, per cent: `35` PS3, `0` to `50` |
| Camera Acceleration | `PAD_CAM_ACCEL` | `100` PS3, `50`, `25`, `0` off |
| Motion Sensors | `PAD_MOTION` | `1`, `0` (then the left stick steers the Lightning Storm) |
| Light Bar | `PAD_LIGHTBAR` | `karma`, a colour as `RRGGBB`, `off` |
| Touchpad | `PAD_TOUCHPAD` | `1` = SELECT (map), `0` |
| Button Prompts | `KBM_GLYPHS` | `1` those of what you are using, `0` controller, `2` keyboard and mouse, or always those of `3` DualShock 3, `6` DualShock 4, `7` DualSense, `8` Xbox 360, `4` Xbox One, `9` Xbox Series, `5` Switch Pro |
| Mouse Speed, Invert Mouse | `PAD_MOUSE_SPEED`, `PAD_MOUSE_INVERT_Y` | larger = slower; `0` turns the mouse off in the game (also *Controller > Mouse in Game*) |
| In-game Trainer (F10) | `TRAINER` | `1`, `0` |

## Suggested starting points

| | Resolution | Upscaling | Look |
|---|---|---|---|
| RTX 3070, 1440p screen (tested) | 1440p | DLSS Quality | Remaster |
| Radeon R7 360 2 GB, 1080p screen (tested with 0.3.4) | 1080p, or 720p for more fps | off | Original |
| Integrated Arc, 1440p screen (tested with an early engine only) | 1080p | off: our own upscaler is faster there | Original |
| Integrated Radeon, handhelds (not tested) | 1080p | FSR Quality | Original or Remaster Light |

With integrated graphics the engine also lowers the internal size by itself for a moment when the card cannot keep up (`RES_DYN`, `0` turns it off).

## Performance test

*Extras > Performance Test* plays by itself: nothing to press, about two and a half minutes. Esc stops it. The camera flies through five scenes of the first
district: Archer Square with its people, the avenue by the park at the height of a car, the rooftops, the elevated railway, and the whole district from above.

- **The same on every PC.** It runs in the city of the title page, before any story, so it needs no saved game and does not touch yours. The camera goes by the clock:
  a slow PC sees the same places as a fast one.
- **Each scene is flown twice.** The first time quickly and behind a dark picture, so that shaders and textures are ready; only the second counts.
- **Your picture settings**, in a window, without VSync or a limit of frames.
- The result: average, 1 % low (the slowest pictures) and the frame time that 99 % of the pictures stay under, for everything and for each scene, and whether the
  processor or the graphics card is the limit. It stays in `logs/desempenho.tsv`, on your PC.

It has no fights and no crowds: the heaviest moments of the game are slower than this test. With frame generation it counts the pictures the game draws, not the
generated ones.

**Send the Result** is optional. It shows everything that would go and asks first; nothing is sent by itself, and nothing is sent if you never open it.

| Sent | Never sent |
|---|---|
| version of Project Conduit | your name, or the names of the PC and of the user |
| processor and its threads, graphics card, its driver and memory, RAM, Windows version, screen | serial numbers or any number that identifies the PC |
| resolution, look, upscaler, frame generation and the other picture settings | folders, saved games, anything of the game |
| average and slowest 1 %, for everything and for each scene; whether processor or graphics card is the limit | e-mail or account: none is asked for |

It goes to a form of this project at Google Forms, which only the project's owner can read. As with any page, Google sees the internet address it comes from; the
form does not show it to us. The code is [src/launcher/src/Share.cs](../src/launcher/src/Share.cs).

## NVIDIA: the card runs slowly

At a medium load the driver may leave the card at low clocks. *NVIDIA Control Panel > Manage 3D settings > Program settings > Add >*
`inFamousRecomp.exe` (in the `motor` folder beside `ProjectConduit.exe`) *> Power management mode > Prefer maximum performance*. Nothing done from inside the
game changed this; we tried.

## Switches for testing

All of these are on (or automatic) by default where they help; `0` turns the change off. Those marked `ab` alternate by themselves every few seconds in one
run, which is the only fair way to compare on a laptop.

| Name | What it is |
|---|---|
| `OVERLAP` (`ab`), `VIEW_OVERLAP` (`ab`) | the next frame is simulated while meshes / visibility jobs still run |
| `RF_OVERLAP`, `SHZ_LAZY`, `RES_DYN` (`ab`), `VC_UMA` | graphics card and drawing thread overlap, unused depth clears, dynamic size, integrated graphics |
| `SPURS_LANES`, `SPURS_ECORE_LANES`, `CCD_AWARE`, `POWER_SHARE`, `AUDIO_ECORE` | where threads run |
| `SPU_RGN` | whole-function SPU loops |
| `SPU_DMA_LEAN`, `SPU_CODE_SKIP`, `LANE_EVENT` | shorter copies for the SPU jobs, programs not copied, idle lanes asleep at once |
| `VC_COPYQ` | new vertices through a copy queue: `1` only while the card is the slower one (default), `2` always |
| `VC_CLEAN`, `IDX_CLEAN`, `TEX_CLEAN` | meshes, index lists and textures that nobody wrote to are not read again; `check` compares |
| `MAIN_NATIVE` | hot routines of the main thread by hand; `check` compares |
| `ICE_NATIVE`, `VIS_NATIVE` | the character meshes and the choice of what is drawn as native code; `check` compares them with the translated routines (slow) |
| `SPU_FUSE` | the job manager and eight job modules as whole functions: `15` all (default), a sum of 1 interrupt, 2 main loop, 4 services, 8 modules |
| `ANIM_PAR` | helper threads for the characters' animation lists: `2` (default), `0` off, `check` compares |
| `VTX_ASYNC_MIN` | the smallest vertex batch that goes to the helper threads, `24` |
| `WALK_OPT`, `TEX_SUB`, `VC_CHG`, `COH_BUCKET`, `GCM_STATE_PACKET` | command list, texture and vertex checks, reservations |
| `VBLANK_HZ`, `PRESENT_LATENCY` | pace, frames waiting |
| `OUT_SCALE` | what the picture is enlarged to when it is drawn smaller, by our own upscaler or by DLSS, XeSS and FSR: `1.5` 1080p, `2` 1440p. The launcher takes the size of the screen, at most 1440p |
| `SPU_SMC_STAT=1`, `CROWD_STATS=1`, `ANIM_PAR_STATS=1` | where SPU code still runs in the interpreter, people and cars, animation lists |
| `PERF=1`, `GPUPROF=2` or `3`, `SHOWN_STAT=1`, `MAINSTEPS=1` | measurements, written to the log |
| `DEPTH_BLUR` | `0` does not draw the game's distance blur at all, `2` holds back the stronger blur of the areas without power |
| `PROMPTS_HD`, `MOVIE_EDGE` | HD button icons, fix for the edge of films |
| `CUTSCENE_SKIP` | hold Circle (B, Esc) to skip a scene |

[OPTIMIZATIONS.md](OPTIMIZATIONS.md) says what each did.
