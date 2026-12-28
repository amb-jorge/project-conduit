# Changes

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

**To update** from 0.1.0: run the new installer on the same folder, or `git pull` and `setup.ps1` again. From now on the launcher does it. Saves and settings stay. The game's code is translated and compiled
again, 5 to 45 minutes.

## 0.1.0 (27 December 2026)

First version.
