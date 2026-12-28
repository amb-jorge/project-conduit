# Tools

The scripts used to measure, profile and test. They are in `scripts\reborn`; each says at its top how it is used. Some names, comments and messages are in Portuguese.

They were written for our own PCs. They run on a **copy** of a save (`work\savedata`), never on the real one. `paths.ps1` says where the game is; `INF_GAME`,
`INF_HDD0` and `INF_FLASH` change that.

| Measure | |
|---|---|
| `run_reborn.ps1` | one timed run on a copy of a save |
| `BENCH_AFF=0xFFF` | for `drive.ps1`: starts the game with only these processors, to try fewer cores |
| `ponte.py` | takes Cole to the crowd at the bridge by himself and measures there. Give it 9 minutes |
| `pair.sh`, `pairb.sh`, `pairw.sh`, `pairp.sh` | alternating runs of switches, of builds, while walking, and of power use |
| `bench\abmem.py`, `bench\abmed.py`, `affab.py` | alternate a switch, or the placement of threads, inside one run: the only method that survives heat and background work |
| `bench\turnos_w.py` | the values of a switch in turns in an open game: frame, command walk and main thread, each with its error. The one we trust most |
| `fpct.py` | frame times from the logs |
| `clocks.ps1`, `watts.ps1`, `gpufreq.py` | clocks and power of the processor and of Intel graphics |

| Profile | |
|---|---|
| `profsym.py`, `profmod.py`, `profrip.py` | functions, SPU job modules, and hottest addresses of a `PS3_PROF_MAIN=1` run |
| `proft.py`, `threads.py`, `stacks.py`, `burst.py` | one thread by sampling, processor time per thread, stacks of a game that hangs, rare long moments |
| `linha.py` | what each frame waited for |
| `bench\quentes.py`, `bench\lanes_raw.py`, `bench\quem_chama.py` | one thread by line of code (needs a build with `-DPORT_LINES=ON`), the mesh lanes, who calls a function |
| `bench\fifo_quadro.py` | which graphics commands a frame is made of |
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
| `ice_test.c`, `ice_fn_test.c`, `ICE_NATIVE=check`, `VIS_NATIVE=check` | the native mesh and visibility routines against recorded calls, and against the translated ones in the game |
| `spu_deadregs.py --check`, `PORT_PPU_ABI=CHECK`, `WALK_CHECK=1`, `ANIM_PAR=check` | old and new code side by side in the game |
| `spu_fuse_check_on.h` (an empty file in `reborn\ps3recomp\runtime\spu`), `SPU_FUSE_CHECK=31` | a build whose fused SPU code is compared with the interpreter, one stretch in 31 |

Recordings, dumps, profiles and screenshots hold parts of the game: `.gitignore` keeps them out, and so should you.
