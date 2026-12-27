# Tools

The scripts used to measure, profile and test. They are in `scripts\reborn`; each says at its top how it is used. Some names, comments and messages are in Portuguese.

They were written for our own PCs. They run on a **copy** of a save (`work\savedata`), never on the real one. `paths.ps1` says where the game is; `INF_GAME`,
`INF_HDD0` and `INF_FLASH` change that.

| Measure | |
|---|---|
| `run_reborn.ps1` | one timed run on a copy of a save |
| `ponte.py` | takes Cole to the crowd at the bridge by himself and measures there. Give it 9 minutes |
| `pair.sh`, `pairb.sh`, `pairw.sh`, `pairp.sh` | alternating runs of switches, of builds, while walking, and of power use |
| `bench\abmem.py`, `bench\abmed.py`, `affab.py` | alternate a switch, or the placement of threads, inside one run: the only method that survives heat and background work |
| `fpct.py` | frame times from the logs |
| `clocks.ps1`, `watts.ps1`, `gpufreq.py` | clocks and power of the processor and of Intel graphics |

| Profile | |
|---|---|
| `profsym.py`, `profmod.py`, `profrip.py` | functions, SPU job modules, and hottest addresses of a `PS3_PROF_MAIN=1` run |
| `proft.py`, `threads.py`, `stacks.py`, `burst.py` | one thread by sampling, processor time per thread, stacks of a game that hangs, rare long moments |
| `linha.py` | what each frame waited for |
| `profkeep.py` | keeps the last complete dump of a profile recording |

| Drive and look | |
|---|---|
| `drive.ps1`, `route.py`, `pathmine.py`, `gmem.py` | buttons, walking along points, finding a path in logs, reading the game's memory |
| `padtest.py`, `vpad.py` | made-up controllers from end to end (needs the ViGEmBus driver) |
| `bench\arranque.py` | many starts in a row, to find hangs of the graphics card |
| `bench\hlsl.py`, `ui\run_harness.cmd` | shaders and the in-game menu without the game |

| Check | |
|---|---|
| `frsqest_test.c`, `coh_test.c` | all 2^32 inputs; reservations under stress |
| `spu_deadregs.py --check`, `PORT_PPU_ABI=CHECK`, `WALK_CHECK=1` | old and new code side by side in the game |

Recordings, dumps, profiles and screenshots hold parts of the game: `.gitignore` keeps them out, and so should you.
