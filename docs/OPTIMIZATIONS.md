# Optimisations

What was changed to make the game faster, what each change gave, and what was tried and dropped. The code comments say *Ronda N* ("round N"): the
numbers below are the same ones.

## How to read the numbers

- **Desktop**: Ryzen 9 5900X, GeForce RTX 3070, 1440p. **Laptop**: Core Ultra 9 185H, integrated Arc graphics; its numbers are from engines of 24 and 25 December 2026, before
  the first version published here. No version since has been tried on it.
- **Bridge**: the crowd in front of the barricade in "The Escape", the worst scene for the processor that we found. **City**: standing still in Archer
  Square or on a street. **Walking**: a fixed route with running, jumping and shooting.
- Frames per second are *drawn* frames; frames made by frame generation are given apart as *shown*.
- Runs differ by about 3 % on the desktop, and by 20 % or more on a hot laptop. Small differences were measured by switching the change on and off every
  few seconds **inside one run**. Numbers from different days do not compare: the same engine gave 8.3 to 9.2 ms in the morning and 9.1 to 10.0 ms in the
  afternoon. So the gains below do not multiply into a total.
- "Exact" means that the old and the new code ran side by side in the game and every result was equal.

| Whole engine | before | after |
|---|---|---|
| Laptop, bridge, 720p, no limit (rounds 7 to 12, not tried since) | 44.0 | 73.5 and 75.1 |
| Desktop, bridge, 1440p, engine of round 14 against round 17, two pairs | 80.7 and 79.1 | 106.5 and 97.6 |
| the same, slowest 1 % of frames | 45.5 and 43.7 | 55.9 and 49.2 |
| Desktop, bridge, 1440p, engine of round 22 against round 23, three runs each in turns, PC idle | 142 | 152 |
| **What `setup.ps1` builds**: version 0.1.0 (3 runs) against 0.2.0 (3 runs), desktop, bridge, 1440p, no upscaler | 76, 80, 82 | 130, 134, 139 |
| the same, slowest 1 % of frames | 51, 54, 56 | 83, 84, 82 |
| **What `setup.ps1` builds**: version 0.2.0 (2 runs) against 0.3.0 (2 runs), the same place, in turns | 133.9, 134.0 | 152.7, 148.2 |
| the same, slowest 1 % of frames | 100, 96 | 109, 107 |
| **What `setup.ps1` builds**: version 0.3.0 against 0.3.1, with our recordings, the same place, in turns, averages of two runs | 149 | 172 |
| the same, slowest 1 % of frames | 107 | 124 |

The last lines were measured on an idle PC and with another method than the ones above them: do not compare the two. An average of 120 at the bridge without
frame generation is reached now, the slowest moments are still below it. Three chains each need about 6.5 ms there: the thread that reads the game's
graphics commands, the seven lanes of the character jobs, and the game's main thread. Shortening only one of them does not raise the frame rate.

**0.3.0.** With the Remaster look and DLSS the graphics card had become the slower side; now card and processor take about the same time at the bridge, so the
next step has to shorten both.

| Our own engines (with a [profile](BUILDING.md#more-speed-a-profile-from-your-own-pc) of our own), desktop, bridge, 1440p, in turns, two runs each | before | after |
|---|---|---|
| the one we played with 0.2.0 against 0.3.0, DLSS Quality, HD textures, each with its own *Remaster* | 133.3 and 129.5 | 149.7 and 149.9 |
| engine of round 24 against round 27, held to 4 cores | 73.8 and 72.6 | 95.2 and 96.1 |

## Translated code (the game's own programs)

| Change | Result | Where |
|---|---|---|
| New compiler profile (PGO); the one supplied was out of date for about 740 functions | laptop city 77 to 86.5 fps; later profiles 101 to 108 on the bridge | `build_reborn.cmd`, [BUILDING](BUILDING.md#more-speed-a-profile-from-your-own-pc) |
| Vector registers of the PPU kept in local variables (`PORT_PPU_VR=ALL`), together with a new profile | laptop city 78.2 to 86.7 | build option |
| **Dead register writes** of the SPU code removed: each translated block stored every register it had changed; a whole-module liveness analysis drops 58,460 of 168,325 stores | laptop city 96.7 to 101.6; a checking build (`--check`) gave one harmless warning | `spu_deadregs.py` |
| **Hot SPU loops as one function** instead of one per block (2.8 million jumps a frame before) | desktop bridge 82.8 to 90.1; exact over 43 million entries. Needs a [recording](BUILDING.md#more-speed-a-profile-from-your-own-pc) of your own game | `spu_region.py`, `spu_rgn.h` |
| **Character meshes in AVX2**: triangle culling 72 to 17 cycles each, vertex transform 33 to 9 | desktop bridge 75.1 to 84.2. Culling is exact, the transform differs by less than 2e-7 | `ice_native.c`, `ICE_NATIVE` |
| The rest of the character jobs (skinning, clearing, command building) in AVX2 | bridge +4.2 %, exact byte for byte | `ice_skin.h`, `ice_more.h`, `ice_cmds.h` |
| **PPU registers that nobody reads are not saved** at each call; the analysis follows the whole program | about 2 % of frame time; the checking build found 0 errors | `ppu_abi.py`, `ppu_opd.py` |
| Reciprocal square root on four lanes at once | exact for all 2^32 inputs | `spu_helpers.h`, `frsqest_test.c` |
| Shorter memory access and jump tables in all PPU code; whole-vector SPU registers | 87.9 against 92.8 in a single run: **not proven** | `PORT_PPU_MEMLEAN_EVERY`, `PORT_PPU_SWTAB`, `spu_vregs.py` |
| **The SPU job manager as three functions** instead of 187 (main loop, interrupt, services), and the blocks of eight job modules put together the same way: calls and returns become jumps, registers stay in registers | desktop bridge, 12 cores: 134 to 141 fps; held to 6 cores 87 to 97, to 4 cores 65 to 72. Exact: 32 million stretches and 10 billion instructions against the SPU interpreter, 0 different | `spu_fuse.py`, `SPU_FUSE` |
| Condition register written back by fields, not as a whole, at every call; vector stores no longer pass through the stack | with a new profile -4 % frame time at the bridge; the program is 1.5 MB smaller | `PORT_PPU_CRF`, `patch_stvx.py` |
| **Twelve functions the translator had left out** of the small loadable SPU programs: they ran in the interpreter | passages through the interpreter 250,000 to 50,000 in 10 s; no gain in fps proven | `plug_entries.py` |
| **The game's memory at an address the compiler knows**, no checks for a function's own stack, direct jumps through pointers | the program is 10 MB smaller; part of the -19 % below | `PORT_FIXED_BASE`, `PORT_PPU_STACK_PLAIN`, `PORT_PPU_LEAN_CALLS` |
| **Registers that every function saved for its caller** stay in the function; tables of addresses and read-only constants are written into the code | all of these together: the main thread's own work 5.88 to 4.77 ms (-19 %). Checked with poisoned registers and every constant compared: 0 wrong | `PORT_PPU_NV_LOCAL`, `PORT_PPU_TOC`, `ppu_toc.py`, `nv\` |
| Four hot routines of the main thread by hand (draw lists, line against a tree of planes) | 2.2 million rays compared, 0 different | `main_native.cpp`, `MAIN_NATIVE` |
| **SPU jobs: constants and shuffle masks known beforehand**, "one word into 16 bytes" with two instructions instead of ten | 4 cores: 80.0 to about 77.6 ms of processor time a frame; 25.6 million cases, 0 different | `spu_lsk.py`, `spu_ins.py` |
| Jump tables inside the joined SPU functions | 13.4 billion instructions against the interpreter, 0 different; no gain proven | `spu_fuse.py` |
| **What is visible, as native code**: reads the scene's programs where they lie | square 106.4 to 119.3, bridge 121.4 to 124.2 fps; 75 million objects compared, 0 different | `vis_native.c`, `VIS_NATIVE` |

`ice_*` and `vis_native.c` (since 0.2.0) do the work of routines of the game. We wrote them by hand after studying what those do; they hold no code or data of the
game, and with `ICE_NATIVE=0` and `VIS_NATIVE=0` the translated routines run instead.

## Frames that overlap

| Change | Result | Switch |
|---|---|---|
| The next frame is simulated while the last mesh jobs finish. Checked: no simulation step touches a byte that those jobs still read (40 frames) | laptop bridge 20.11 to 16.25 ms | `OVERLAP` |
| The first simulation steps also run while the visibility jobs work | starts early in about 98 % of the frames; the gain was not measurable while walking | `VIEW_OVERLAP` |
| The characters' animation lists are built by two helper threads; the main thread still decides and hands over everything | -0.12 ms per frame with 12 cores, -0.27 with 6, -0.43 with 4; 53,000 lists compared, 0 different | `ANIM_PAR` |
| The drawing thread hands in frame N before the card has finished N-1 | laptop walking 50 to 58, bridge at 1200p 40 to 62; desktop with Remaster 71.9 to 88.6. Automatic: only when the card is the one behind | `RF_OVERLAP` |
| The far sun-shadow map (3,227 of 8,921 draws) is kept, shifted with the camera and renewed one third per frame | desktop city 84.2 to 91.6 with Remaster, 83.0 to 88.2 without | `SHADOW_FAR` |

The automatic `RF_OVERLAP` first caused a *device hung* error in 4 of 5 starts: its fence did not know about the frame before the first overlapped one. Fixed;
0 in 18 starts since.

## Less to do (options, off by default)

| Option | Result | Switch |
|---|---|---|
| **Far Detail**: distant things in the sun's shadow maps, and distant people and cars, take their plain form earlier; *Light* and *Lighter* do it for far buildings in the picture too. What is near keeps its detail | square 119.3 fps, 134.6 with *Lighter Shadows*, 151.9 with *Light*; bridge 124.2, 130.8 and 134.9 | `LOD_LIGHT` |
| **People and Traffic**: 60 % or 35 % of the game's own maximum | square 137.8 to 157.6 fps with *Fewer*. The crowd of a mission does not depend on it | `CROWD` |

## Threads and cores

| Change | Result | Switch |
|---|---|---|
| Idle job lanes sleep at once; Windows turned 15 µs in place first | 12 cores: 170.8 to 174.1 fps; 4 cores: nothing | `LANE_EVENT` |
| Short way for the small copies of the SPU jobs, 7.5 million a second | 4 cores: 95.7 to 97.0 fps; 12 cores: nothing. 1.77 billion compared: one block of data differed once, most likely written at that moment, not proven | `SPU_DMA_LEAN` |
| The mesh program is not copied into the SPU's memory before each job: only its constants are read there | 4 cores: 99.7 to 101.5 fps; 12 cores: 177.7 to 179.0 | `SPU_CODE_SKIP`, `spu_codelines.py` |
| Two lanes per job list pinned to efficiency cores, so Windows does not park them | runs stuck at 23 to 50 fps: 2 of 11 before, 0 of 20 after | `SPURS_ECORE_LANES` |
| Seven lanes instead of five for the character and animation lists | laptop bridge 44.0 to 48.3 | `SPURS_LANES` |
| The sound mixer on an efficiency core of its own | hot laptop 62.8 to 80.7, sound dropouts 173 to 25 | `AUDIO_ECORE` |
| Job lanes on efficiency cores on battery-powered PCs, leaving power for the graphics | laptop walking 47.5 to 51.3 | `POWER_SHARE` |
| Processors with two core complexes: main thread and SPU lanes prefer one, graphics and sound the other | nothing on the 5900X (75.4 and 75.2). Pinning them hard was worse (65.2) | `CCD_AWARE` |
| Variables written by different threads moved to cache lines of their own | -0.8 ms on the command thread | `rsx_d3d12_backend.c`, `cellGcmSys.c` |
| SPU reservations looked up in a table per 128-byte line instead of one contended list | -0.13 ms (±0.03), and it fixes lost reservations, about 1 in 400 under stress | `COH_BUCKET`, `coh_test.c` |

## Graphics command thread and Direct3D 12

| Change | Result | Switch |
|---|---|---|
| The viewport constants were **read back from write-combined memory**, 8 uncached reads per draw | an upscaler at the bridge no longer costs 16 fps: 59.8 to 85.8 | |
| Command walk: fragment program table, 16-bit index lists, earlier prefetch, fewer wake-ups, unhandled methods skipped | 10.74 to 9.59 ms, 89.6 to 93.7 fps; 212 million comparisons, 0 errors | `WALK_OPT` |
| **The packets a frame is made of in one short loop** (about 150,000 at the bridge: constants, textures, vertex arrays, programs, draws), and work repeated for every draw done once | -0.46 and -0.2 ms per frame; 485 million comparisons and 14 million commands, 0 different | `WALK_OPT` |
| Batches of 24 to 63 vertices go to the helper threads too | -0.17 ms on the drawing thread | `VTX_ASYNC_MIN` |
| **New vertices through the card's copy queue** while it still draws the frame before; the card used to stand still for them. Only while the card is the slower one | with Remaster and DLSS: 136 to 148 fps; otherwise nothing | `VC_COPYQ` |
| **Meshes, index lists and textures that nobody wrote to are not read again** (looked at whole every 16 to 31 frames) | command walk -0.36 ms at the bridge, -0.54 in the square; 9.1 to 1.4 MB read a frame | `VC_CLEAN`, `IDX_CLEAN`, `TEX_CLEAN` |
| Vertices converted 32 at a time, by one helper thread instead of three | 4 cores: 82.8 to 86.2 fps; 82.6 million blocks compared, 0 different | `VTX_SIMD` |
| *Ultra* sun shadows stop where all is in the shade, and take fewer samples while an upscaler adds up frames | 159 to 164 fps, no difference to be seen | `SHADOW_HD` |
| Shortcuts for common GCM packets | -0.27 ms | `GCM_INDEX_SETUP`, `GCM_STATE_PACKET`, `GCM_STATE_PACKET2` |
| Textures that have not changed for 8 frames are checked one eighth at a time | bridge 111.0 to 115.1 | `TEX_SUB` |
| Vertices that always change are not compared any more | -0.17 ms on the drawing thread, not visible in fps | `VC_CHG` |
| A shared 2560×2560 depth buffer was cleared for about 18 passes that never used it | 1.3 to 2 ms of graphics time per frame on the laptop | `SHZ_LAZY` |
| Integrated graphics: vertices are written straight to their final place | copies 0.83 to 0.26 ms | `VC_UMA` |
| Integrated graphics: the internal size drops to 0.9 or 0.8 only while the card is the one that is late | with `VC_UMA`: 50.2/50.1/51.9 to 54.3/52.2/55.3 | `RES_DYN` |
| Our own upscaler (bicubic with limited sharpening) from 1080p to the screen | laptop at 1440p: 58.0/52.7/51.6 native, 59.8 with it (limit 60) | `OUT_SCALE` |
| The detail distance back to the PS3's (it had been raised) | laptop walking 63.5 to 67.3 | `LOD_CLASS_SCALE` |

## Frames that reach the screen

The frame counter can mislead: at 59 fps only 91 to 94 % of the screen's refreshes carried a new picture.

- Four presentation buffers and a pace taken from the monitor (`VBLANK_HZ=auto`): walking with a limit of 60, 48 to 57 fps.
- VSync with at most two waiting frames (`PRESENT_LATENCY`): refreshes with a new picture 91 to 98 %. It costs about 10 ms of delay on the controls.
- `SCREEN_HZ=max` runs the monitor at its highest rate only while the game is open.
- Frame generation, desktop, DLSS Quality with XeSS 2x: about 83 drawn and **165 shown** at the bridge, 111 and **221 to 223** in the city.

## A mistake in our own measurements

Until round 22 we simulated processors with 6 and 4 cores by changing the affinity of the running game. Windows then drops the cores the game has reserved for
its main, graphics, render and sound threads, and giving all cores back does not restore them: the same scene goes from 7.7 to 9.8 ms. The game now *starts* with
the limit (`BENCH_AFF`), and the numbers above were taken again. And: an engine whose profile was recorded with the new code runs the **old** code badly,
so switching a change on and off inside one engine makes it look better than it is. The real gain is engine against engine.

One busy program on another core costs up to 11 %: Windows puts it on the twin of the main thread's core. Close what you do not need.

## Building

A full build took many minutes because half a gigabyte of warnings went through one pipe and the compilers waited for it. `/w` brought it to about two
minutes on a 5900X.

## Tried and dropped

| Idea | What happened |
|---|---|
| Link-time optimisation | 81 to 84 fps against 86 to 90 |
| Tuning for Zen 3, function order in the program, 64 KB pages | nothing measurable |
| Six SPUs instead of five (`SPURS_NSPU=6`), less spinning in the lanes | nothing, or worse |
| Five lanes instead of seven on the desktop | 73.8 fps against about 83 |
| SPU threads pinned to one core complex (`CCD_AWARE=2`, `3`) | 65.2 and 66.9 against 75.4 |
| Vertex cache lookups on another core (`VC_ASYNC`) | -0.37 ms on one thread, +0.44 ms per frame |
| Vertex batches checked by quarters (`VC_SUB`) | -0.14 ms on one thread, nothing per frame |
| Background SPU copies (`DMA_DEFER`) | correct, nothing gained at the bridge |
| Windows' efficiency mode (EcoQoS) | did not lower the clock or the power |
| Fewer distant animations (`LOW_CPU`) | -10 % processor time, no more fps |
| `TPAUSE` while waiting | 65.8 against 61.6 with a larger spread than that: not proven, left on |
| Two presentation buffers | 50 fps instead of 60 |
| Keeping an NVIDIA card at high clocks from inside the game (Reflex boost, an idle compute queue, a CUDA context) | no effect or slower; see [SETTINGS](SETTINGS.md#nvidia-the-card-runs-slowly) |
| Leaving out far shadows on the game's side | at most +3 %, and fragile; tried again in the visibility job: nothing measurable |
| A helper that checks vertices ahead on another core | 3,000 of 5,000 batches a frame came checked, the frame was 0.10 ms slower |
| Another core for the main thread, or a guard thread on its twin | nothing without other programs running, 0.6 to 0.8 ms worse with the guard |

## Corrections made on the way

- Ambient occlusion was skipped in the lighting, so the picture was too bright (average 126/119/112, now 91/82/73; RPCS3 shows 94/84/75).
- 13 shader corrections, each with a switch: [the audit](shader-audit.pt.md) (in Portuguese). Water ripples, shadow cascades and roofs among them.
- The count register of the PPU keeps its 64 bits in the 35 functions that read it back.
- The purple edge of films; 16:10 with a wider view instead of a stretched picture; renaming, creating and deleting files in the console's storage.
- Controllers through SDL3 from end to end, SIXAXIS from the real sensors, save questions in the game's own dialog, prompts for the controller in use.

## Next

The main thread's lists (`func_003E0400`), large memory pages, and the places where the SPU modules still fall back to the interpreter.
