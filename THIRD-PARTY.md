# Work by others

## In this repository

| What | Whose | Terms |
|---|---|---|
| Context lines and changed files in `src/reborn-local.patch` | [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn) by whompay, and [ps3recomp](https://github.com/sp00nznet/ps3recomp) by Ned Heller / sp00nznet inside it | ps3recomp: MIT. inFAMOUSreborn's own part has no licence file, so it is not copied here: `setup.ps1` downloads it from its author. Please do not report problems of this project there |
| Controller drawings (`src/launcher/art/pad_*.txt`, button icons) | [Gamepad Asset Pack](https://github.com/AL2009man/Gamepad-Asset-Pack) by AL2009man | MIT, full text in [THIRD-PARTY.txt](src/launcher/THIRD-PARTY.txt). Controller names, shapes and logos belong to their makers |
| `src/texhd/kandinsky.dgl` | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), with changed paths and values | MIT |

## Downloaded on your PC, when you choose it

| What | Whose | Terms |
|---|---|---|
| inFAMOUSreborn, with ps3recomp and [SDL3](https://libsdl.org) | as above | as above; SDL3: zlib licence |
| DLSS | [NVIDIA](https://github.com/NVIDIA/DLSS) | NVIDIA RTX SDKs licence |
| XeSS, XeSS-FG, XeLL | [Intel](https://github.com/intel/xess) | Intel Simplified Software License |
| FSR (FidelityFX SDK) | [AMD](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK) | its `docs/license.md` |
| MFG-Unlocker, with parts of NVIDIA Streamline | [dashdogy](https://github.com/dashdogy/MFG-Unlocker) | MIT, and the notices that come with it. A third-party mod, not signed and not made by NVIDIA |
| [RPCS3](https://github.com/RPCS3/rpcs3), only if your `EBOOT.BIN` is still encrypted: runs once by itself and is deleted | the RPCS3 team | GPL-2.0 |
| [Visual C++ runtime](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist), only if Windows lacks it: RPCS3 needs it | Microsoft | its licence is in its installer |
| `7zr.exe` of [7-Zip](https://github.com/ip7z/7zip), to unpack RPCS3; deleted too | Igor Pavlov | LGPL-2.1 and BSD |
| Git (MinGit), only if this PC has none | [git-for-windows](https://github.com/git-for-windows/git) | GPL-2.0 |
| Python, only if this PC has none | [Python Software Foundation](https://www.python.org) | PSF licence |
| Clang, C++ library, CMake, Ninja, C# compiler and Windows SDK, only if this PC lacks them | Microsoft, with LLVM, Kitware and the Ninja authors | [Microsoft's licence for the Build Tools](https://go.microsoft.com/fwlink/?LinkId=2179911) and the notices of each |
| numpy, Pillow, capstone | PyPI | BSD, MIT-CMU, BSD |
| [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) (ncnn Vulkan program), for *HD Textures* in the launcher | Xintao Wang | BSD-3-Clause |
| [4xNomos8kSC](https://github.com/Phhofm/models/releases/tag/4xNomos8kSC), the model it uses there, in the form of [upscayl/custom-models](https://github.com/upscayl/custom-models) | Philip Hofmann | CC BY 4.0 |
| Models and programs for the [long way to the HD textures](docs/TEXTURES.md#the-long-way) | their pages are listed there | see each page |

The launcher's *Components* page opens the licence of each component before the download.

## Never here

inFamous, its code, art, sound and name belong to Sony Interactive Entertainment. The PS3 system software belongs to Sony. Nothing taken from either is in
this repository. Two things come close, and you should know about them: the scripts that patch the translated code quote short pieces of it to find their
place; and `ice_*` and `vis_native.c` (in `src/reborn-local.patch`) do the same work as some routines of the game. We wrote those by hand after studying
what the translated routines do; no code or data was copied. The one rare operation that is still the translated code (`vis_op10.inc`) is made on your PC.

The launcher's paper-and-ink background is drawn by `make_art.py` from noise and simple shapes, and the banner by `make_banner.py` from those pictures.
