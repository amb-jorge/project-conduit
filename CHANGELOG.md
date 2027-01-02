# Changes

## 0.3.7 (2 January 2027)

Bug fixes and small improvements, and a frame rate counter: *Settings > Display*, or F1 while playing.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. The engine is compiled again, 5 to 45 minutes.

## 0.3.6 (2 January 2027)

**Much better performance**, with many cores or with few.

**Smoother.** The slowest moments, the ones you feel while playing, improved the most. Fewer hitches when new parts of the city come into view and in scenes full of smoke and fire.

**Weaker PCs.** It runs well with few processor cores too. With only two, earlier versions could freeze.

**AVX2 is no longer needed**, and neither is AVX or AVX-512. A 64-bit processor with SSE4.1 is enough (Intel since 2008, AMD since 2011). Setup sees which one you have and builds the right version by
itself. With AVX2 it is still faster. We could only try this by hiding AVX2 from our own processor: if yours does not have it, tell us how it goes.

**More stable**, above all with few cores, and saved games are written more safely.

**New options**, all in the launcher and most of them in the game: lower latency, a sharp HUD with upscaling, shadow distance, more of the city in full detail, frame limits up to 240, dead zones and
camera acceleration, button icons for seven controllers, and starting without the logo films. Loading and saving show which save it is and let you choose another.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. The engine is compiled again, 5 to 45 minutes.

## 0.3.5 (30 December 2026)

**New: the launcher makes the HD textures.** *Extras > HD Textures > Start* takes the textures out of your own game and enlarges them four times on each side with your
graphics card. *Pause* stops at once; close the launcher or turn the PC off, and *Continue* goes on where it was. It stops by itself while you play. About 1 h 40 min on an RTX 3070 for
everything. Until now this needed Python, several downloads and commands. [docs/TEXTURES.md](docs/TEXTURES.md).

**Upscaling and frame generation: first whose, then how.** In the launcher and in the game one chooses NVIDIA, Intel or AMD, and then the quality or the number of pictures.
*DLSS Model* only shows with DLSS.

**Only what the graphics card can do.** DLSS is offered on NVIDIA RTX cards only (a GTX used to show it), XeSS and FSR where the card's shaders are new enough, and
NVIDIA's frame generation where the driver is. The page says what is missing and why. Before, a choice that could not work was replaced in silence.

**Corrected: too much work on screens smaller than 1440p.** The launcher had every picture enlarged to 1440p, on a 1080p screen too, where Windows then shrank it again. With
DLSS, XeSS or FSR on it was worse: they rebuilt a 1440p picture. Now it is the size of the screen and no more. The window's title says the size the game is drawn at
and, if there is one, the size it is enlarged to. Found with the first result from another PC: a Radeon R7 360 with a 1080p screen.

At 1080p an RTX 3070 now spends 2.1 ms on a frame with FSR Quality instead of 3.0, and 2.4 with XeSS Quality instead of 3.9. On old cards both may still cost more than they
give; the page says so.

**The settings page in the game has four pages**: Display, Graphics, Upscaling and Game. L1 and R1 turn them, or Q and E.

**Checked**: 75 textures made in one go and again with the program killed six times in between: the same, byte for byte. Of the whole job only the first sixth was made; those
536 textures are sharper than the game's, with less invented detail than the packs of the long way, and the game loads them. Pausing, going on, and giving way to the game.
The pages of the settings, in the launcher as an RTX 3070, a GTX 1070, an R9 360, an R7 360 and an Arc A770 see them; in the game on the RTX 3070 only.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. The engine is compiled again, 5 to 45 minutes.

## 0.3.4 (30 December 2026)

**Corrected: the language with a European disc.** From an `.iso` or a folder of the European disc (BCES00220) the game came out in French when English, Portuguese or
Russian, for example, was chosen. The game looks up the languages of its own release, and the choice was written into the list of the American one only. Now it counts for every release.

**New: a performance test that plays by itself**, like the ones of other games: five scenes of the city, two and a half minutes, nothing to press. The scenes, the hour
and the camera are the same on every PC and need no saved game, so results can be compared. It shows the average and the slowest 1 % of each scene, and whether the
processor or the graphics card is the limit. Before, one had to play for three minutes, and the result depended on where. *Extras > Performance Test*.

**New: send the result of a performance test**, if you want to. *Extras > Performance Test > Send the Result* shows every value first and asks; *Do Not Send* is the one
marked. It tells us how the game runs on PCs we do not have. Nothing is ever sent by itself. What goes, and what does not:
[docs/SETTINGS.md](docs/SETTINGS.md#performance-test).

**Corrected: the performance test was held to the screen's rate.** The launcher turns VSync on by default and the test did not turn it off, so a 75 Hz screen gave at
most 75 fps. Results of the old test are no longer shown.

**Checked**: the European disc in English, British English, Portuguese, French and German: texts, subtitles and voices are the chosen ones. A whole performance test,
from the launcher to the result: three in a row gave averages less than 1 % apart. The sending: what arrives is what the page shows. With a closed form or no internet it says so and keeps the result.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. The engine is compiled again, 5 to 45 minutes.

## 0.3.3 (30 December 2026)

**The installer gets the tools by itself.** If this PC lacks Git, Python or the C++ tools, it downloads them from their makers' pages (200 MB instead of the 3 GB of
Visual Studio: only the parts that are needed) and asks:

- *Only for Now*: they are deleted when the game is ready. The next update has to download them again.
- *Keep Them*: they stay in the project's folder (0.8 GB), and updates do not download them again.

None of these is installed in Windows, and no administrator is asked for. What this PC has already is used as before.

Also: if Windows lacks Microsoft's C++ runtime, which RPCS3 needs to decrypt the game's program, setup offers to install it. Before, RPCS3 would not have started.

**Checked**: the whole game built with nothing but these tools, on a PC made to look as if it had none: the same engine as with Visual Studio, and it opens and loads a
save. An update with tools that had been deleted: 55 seconds. Not checked on a PC that really has none.

The engine is the one of 0.3.1. **To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder.

## 0.3.2 (30 December 2026)

**Choose your `.iso` and that is all.** The installer now gets your copy of the game ready by itself:

- it takes the files out of the disc image, also out of an encrypted one if its `.dkey` is beside it;
- it decrypts the game's program with RPCS3, which it downloads from its makers, uses once and deletes;
- a folder without `EBOOT.elf` gets that file too;
- it says at once if the image is of another game, encrypted without its key, damaged or not complete.

**Corrected: saved games with a European disc folder.** The launcher gave the saves the code of the American disc at every start. Who chose a folder with the European disc
(BCES00220) did not see their saved game at the next start; it was never deleted. Now they go by the code of your own
disc, and a save that was hidden this way comes back by itself. The American disc was not affected.

**The folder you choose is the one that is used**

- A disc folder is used even if there is another install of the game in `C:\Games\inFamous PC`; that one used to win.
- A `game` folder beside `ProjectConduit.exe` works without anything else.

**Which copies of the game work** is written down at last: [README](README.md#which-copy-of-the-game-works), and with the details in
[BUILDING](docs/BUILDING.md#your-copy-of-the-game).

**Checked**: our European `.iso`, as it is and encrypted by us with a made-up key: all 1008 files the same as in the folder, 20 to 30 seconds. An encrypted image straight from
a disc has not been tried. 11 kinds of folders; and the game opened with the European disc folder and with one that carries the American disc's code (its other files
were the European ones): it installs its data, and loads a copied save. The engine is the one of 0.3.1.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. Only the launcher is built again.

## 0.3.1 (29 December 2026)

| Crowd at the bridge, 1440p, RTX 3070 and Ryzen 9 5900X | 0.3.0 | 0.3.1 | |
|---|---|---|---|
| frames per second | 149 | **172** | +16 % |
| slowest 1 % of frames | 107 | **124** | |

What `setup.ps1` builds, *Original* look, no upscaler; averages of two runs each, in turns (150.9 and 146.8 against 175.5 and 169.4). Measured only there: other
places and other PCs will gain differently.

**The recordings our own engine is tuned with now come with the project** (`src\pgo`, 3 MB). They tell the compiler which parts of the game run often. Until now
everyone built with an older one, which does not know this project's changes. They hold names and counts, no code or data of the game:
[what is in them](docs/BUILDING.md#the-recordings-that-come-with-the-project). Your own recording, if you made one, is still preferred.

Nothing else has changed since 0.3.0. **To update**: the launcher does it, or run the new installer on the same folder. Saves and settings stay.

## 0.3.0 (29 December 2026)

| Crowd at the bridge, 1440p, RTX 3070 and Ryzen 9 5900X | before | 0.3.0 | |
|---|---|---|---|
| what `setup.ps1` builds, *Original* look, no upscaler (0.2.0 before) | 134 | **150** | +12 % |
| the same, slowest 1 % of frames | 98 | **108** | +10 % |
| our own engine, *Remaster*, DLSS Quality, HD textures | 131 | **150** | +14 % |
| our own engine, held to 4 processor cores (that of 27 December before; measured in the morning of the 29th) | 73 | **96** | +31 % |

Frames per second, averages of two runs each, in turns. "Our own engine" has a compiler profile of our own games (included since
0.3.1). Other places and other PCs will gain differently; they have not been measured.

**Two Remaster looks** (*Settings > Graphics > Look*, or *Pause > Settings* in the game)

- **Remaster** is made anew: clean light, livelier colours without oversaturation, a clear distance instead of the brown veil, a sky with depth, wet ground in
  moderation. It also costs less: 160 fps where the old one gives 151.
- **Remaster Classic** is the one you had: warmer, more glow, streets that mirror lamps and houses.
- Who had *Remaster* or *Remaster Light* gets the new one with this update, once. Choose *Remaster Classic* to have the old one back; it stays.

**Skip scenes**: hold Circle (B on Xbox, Esc on the keyboard). Films end at once. Scenes made with the game's engine are run through in about a second behind a dark
picture, so that everything they set up for the mission still happens. `CUTSCENE_SKIP=0` turns it off.

**New option**: *DLSS Model* (*Settings > Upscaling*, NVIDIA cards): *Best Picture*, as before, or *Faster* (171 instead of 160 fps at the bridge).

**Settings in the launcher, with a page for each thing**: Display, Graphics, Upscaling, World Detail, Controller, Keyboard & Mouse and Language. The options, their
values and the files they are kept in are the same.

**Faster**

- New vertices reach the graphics card through its copy queue while it still draws the frame before (`VC_COPYQ`): 136 to 148 fps with Remaster and DLSS.
- *Ultra* sun shadows stop early where all is in the shade: 159 to 164 fps, the same picture.
- Meshes, index lists and textures that nobody wrote to are not read again (`VC_CLEAN`, `IDX_CLEAN`, `TEX_CLEAN`).
- The main thread has 19 % less work: registers saved for nothing, tables of addresses, checks and jumps through pointers.
- Fewer cores gain most: shorter copies and fewer shuffles in the SPU jobs, vertices converted 32 at a time, idle threads that sleep at once.

[OPTIMIZATIONS](docs/OPTIMIZATIONS.md) has every change with its number.

**HD textures**: `trocar.py` puts single textures into a finished pack, and the far houses can be made larger too ([TEXTURES](docs/TEXTURES.md)).

**Checked**: old and new code side by side in the game (1.77 billion copies, 13.4 billion SPU instructions, 82.6 million vertex blocks, 16.6 million textures).
One block of data differed once, most likely because the game wrote it at that moment; that is not proven. Our own engine ran 18 minutes of fights in the city: 156 fps
on average, no errors, the longest frame 57 ms. In an earlier run the game once stood still for 1.4 seconds. It did not come back after our test tools stopped
opening files on the game's thread, which is the likely cause, but not a proven one.

**Not checked**: missions after the bridge, interiors, skipping of the story films in the middle of the game, sound after a skipped scene, *DLSS Model: Faster* in
motion, processors and cards other than ours.

**To update**: the launcher does it (*Extras > Updates*), or run the new installer on the same folder. Saves and settings stay, and the version before can be put back.
The game's code is translated and compiled again, 5 to 45 minutes.

## 0.2.0 (28 December 2026)

| Crowd at the bridge | 0.1.0 | 0.2.0 | |
|---|---|---|---|
| frames per second | 79 | **134** | +70 % |
| slowest 1 % of frames | 54 | **83** | +54 % |

Average of three runs each, on a Ryzen 9 5900X with an RTX 3070 at 1440p, no upscaler and no generated frames, both built by `setup.ps1`. It is the
heaviest scene for the processor that we know. Other places and other PCs will gain differently; they have not been measured.

**Faster**

- The character meshes and the choice of what is drawn run as native code (`ice_native.c`, `vis_native.c`). Until now these were left out of this repository.
- The SPU job manager, which hands out nearly all of the game's parallel work, is now three functions instead of 187 small ones, and eight job modules
  were put together the same way (`spu_fuse.py`). This helps most on processors with few cores.
- The graphics commands go through one short loop, and work that was repeated for every draw is done once (`WALK_OPT`).
- Two helper threads build the characters' animation lists (`ANIM_PAR`).
- Smaller translated code: condition registers are written back only where somebody reads them, and vector stores stay in registers (`patch_stvx.py`).
- Small batches of vertices go to the helper threads too (`VTX_ASYNC_MIN`).
- Twelve functions the translator had left out no longer run in the interpreter (`plug_entries.py`).

**Updates from the launcher**: it says when there is a new version and installs it by itself (*Extras > Updates*). Saved games and settings stay, and the version
before can be put back.

**New options**, off by default, in the launcher (*Graphics > Detail*) and in the game (*Pause > Settings*); both change at once:

- *Far Detail*: distant shadows, people, cars and buildings take their plain form earlier.
- *People and Traffic*: fewer people and cars around you.

**Corrected**

- `setup.ps1` stopped with an error when it updated a copy that was already installed.
- Last-bit differences in one SPU module: the compiler worked out constants with another rounding than the SPU has.
- Our measurements with 6 and 4 cores: see [OPTIMIZATIONS](docs/OPTIMIZATIONS.md#a-mistake-in-our-own-measurements).

**Checked**: old and new code side by side in the game, without a difference (32 million SPU stretches, 485 million command comparisons, 75 million objects,
53,000 animation lists). Not checked: the whole story, interiors, long fights, other processors than ours.

**Moved**: this project's own files are in `src\` now. The old `scripts\` folder of a copy that was installed with 0.1.0 is not used any more; it can be deleted.

**To update** from 0.1.0: run the new installer on the same folder. From now on the launcher does it. Saves and settings stay. The game's code is translated and
compiled again, 5 to 45 minutes. This repository's history starts again with 0.2.0: `git pull` does not work in a clone of 0.1.0, clone it again.

## 0.1.0 (27 December 2026)

First version.
