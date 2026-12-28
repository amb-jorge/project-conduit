# Work by others

## In this repository

| What | Whose | Terms |
|---|---|---|
| Context lines and changed files in `scripts/reborn/reborn-local.patch` | [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn) by whompay, and [ps3recomp](https://github.com/sp00nznet/ps3recomp) by Ned Heller / sp00nznet inside it | ps3recomp: MIT. inFAMOUSreborn's own part has no licence file, so it is not copied here: `setup.ps1` downloads it from its author. Please do not report problems of this project there |
| Controller drawings (`scripts/reborn/launcher/art/pad_*.txt`, button icons) | [Gamepad Asset Pack](https://github.com/AL2009man/Gamepad-Asset-Pack) by AL2009man | MIT, full text in [THIRD-PARTY.txt](scripts/reborn/launcher/THIRD-PARTY.txt). Controller names, shapes and logos belong to their makers |
| `scripts/reborn/texhd/kandinsky.dgl` | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), with changed paths and values | MIT |

## Downloaded on your PC, when you choose it

| What | Whose | Terms |
|---|---|---|
| inFAMOUSreborn, with ps3recomp and [SDL3](https://libsdl.org) | as above | as above; SDL3: zlib licence |
| DLSS | [NVIDIA](https://github.com/NVIDIA/DLSS) | NVIDIA RTX SDKs licence |
| XeSS, XeSS-FG, XeLL | [Intel](https://github.com/intel/xess) | Intel Simplified Software License |
| FSR (FidelityFX SDK) | [AMD](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK) | its `docs/license.md` |
| MFG-Unlocker, with parts of NVIDIA Streamline | [dashdogy](https://github.com/dashdogy/MFG-Unlocker) | MIT, and the notices that come with it. A third-party mod, not signed and not made by NVIDIA |
| numpy, Pillow, capstone | PyPI | BSD, MIT-CMU, BSD |
| Models and programs for the [HD textures](docs/TEXTURES.md) | their pages are listed there | see each page |

The launcher's *Components* page opens the licence of each component before the download.

## Never here

inFamous, its code, art, sound and name belong to Sony Interactive Entertainment. The PS3 system software belongs to Sony. Nothing taken from either is in
this repository. Two things come close, and you should know about them: the scripts that patch the translated code quote short pieces of it to find their
place; and `ice_*` and `vis_native.c` (in `scripts/reborn/reborn-local.patch`) do the same work as some routines of the game. We wrote those by hand after studying
what the translated routines do; no code or data was copied. The one rare operation that is still the translated code (`vis_op10.inc`) is made on your PC.

The launcher's paper-and-ink background is drawn by `make_art.py` from noise and simple shapes, and the banner by `make_banner.py` from those pictures.
