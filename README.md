![Project Conduit](docs/img/banner.png)

# Project Conduit

**[Download](https://github.com/amb-jorge/project-conduit/releases/latest)** · [Which copy of the game works](#which-copy-of-the-game-works) · [Install](#install) ·
[What is new](CHANGELOG.md) · [Português](README.pt.md)

A faster and better-looking native PC version of **inFamous** (PS3, 2009), built on your own computer from **your own copy of the game**: the game's program
translated into a Windows one, with a large set of optimisations, a modern picture that you can switch on or off, a launcher and an installer.

![The launcher](docs/img/launcher.png)

> **There is nothing of the game here.** No code, texture, sound, save or picture of inFamous is in this repository or in its installer. You
> need your own copy of the PS3 game: [see which ones work](#which-copy-of-the-game-works). What gets built holds code made from your copy: it is for you, do not share it.
>
> This is an unofficial fan project, not connected with Sony Interactive Entertainment or Sucker Punch Productions.

## Which copy of the game works

The first **inFamous**, from the PS3 **disc**, without its game update. The disc's code is on its spine, on the disc and in `PS3_GAME\PARAM.SFO`.

| Your copy | Works? | |
|---|---|---|
| European disc, **BCES00220** | **Yes** | the one we play and test with |
| American disc, **BCUS98119** | **Yes** | its program file is the same, byte for byte. This project began on it; the current version has not been played with its other files |
| A disc of another region, the download from the PlayStation Store, *inFamous Collection* | Not known | nobody has tried them. Setup compares the program file and stops, before building anything, if it is another one |
| *inFamous 2*, *Festival of Blood*, *Second Son*, *First Light* | No | other games |

Choose it in the installer in the form you have it. What is still encrypted is decrypted there, by itself:

| What you have | |
|---|---|
| An **`.iso`** of the disc | choose it. The installer takes the files out (7 GB more on the disk) and does not change the `.iso` |
| An encrypted `.iso` (a 1:1 or "Redump" one) | the same, with the key of the disc beside it: `inFamous.iso` and `inFamous.dkey` |
| A **folder** with `PS3_GAME`, copied from the disc | choose it. If `EBOOT.elf` is not there yet, it is made and added; nothing else in the folder changes |
| A `.pkg`, or `dev_hdd0\game\...` from RPCS3 or a console | not these: that is a download, an update or data that the game copied there. The disc is needed |

To decrypt the game's program, the installer downloads [RPCS3](https://rpcs3.net) (36 MB) from its makers' page, lets it do this one thing and deletes it again. More, and
how to copy your disc: [Your copy of the game](docs/BUILDING.md#your-copy-of-the-game). We do not help with finding the game.

## What it adds

- **Speed.** 172 frames per second in the heaviest scene we know, the crowd at the bridge in "The Escape": Ryzen 9 5900X and RTX 3070, 1440p, *Original* look,
  without an upscaler or generated frames. Other places and other PCs will differ. [docs/OPTIMIZATIONS.md](docs/OPTIMIZATIONS.md) lists what was done, what it
  gave and what did not work.
- **DLSS, XeSS and FSR**, with frame generation (2x to 4x), on NVIDIA, Intel and AMD cards. They are downloaded from their makers, never included.
- **Two Remaster looks**, one switch away from *Original*: *Remaster* with clean light and lively colours, and *Remaster Classic*, warmer and with wet
  streets. Relief and gloss on materials, soft and finer sun shadows, no PS3 haze, and optional HD textures that the launcher makes on your PC from your own game. See
  [docs/VISUALS.md](docs/VISUALS.md).
- **Skip scenes**: hold Circle (B on Xbox, Esc on the keyboard).
- **Controllers without extra programs**: DualShock 4, DualSense, Xbox and Switch Pro by USB or Bluetooth, with vibration, motion sensors, light
  bar and the right button icons. Keyboard and mouse work too.
- **Lighter options** for weaker processors: less detail far away, fewer people and cars. Off by default, they change at once.
- **Screens**: 720p to 4K, real 16:10 (more picture, no bars), high refresh rates, handhelds.
- **Every language on your disc**, chosen in the launcher or in the game.
- **Updates from the launcher**: it says when there is a new version and installs it with one choice. Saved games and settings stay, and you can go back.
- **A launcher in the game's own style** with graphics, controller test, save backups, trophies, a performance test that plays by itself and a page that downloads and
  checks the components.
- **Nothing is sent about you or your PC.** Only if you choose it, after a performance test, the result goes to us without names, and you see every value first:
  [what is sent](docs/SETTINGS.md#performance-test).

![Components](docs/img/components.png)

## Install

You need Windows 10 or 11 (64-bit), a graphics card with Direct3D 12, a processor with AVX2, 6 GB of disk space (14 GB if the game
comes from an `.iso`), and [your copy of the game](#which-copy-of-the-game-works).

1. Download `Project-Conduit-Setup.exe` from the [Releases page](https://github.com/amb-jorge/project-conduit/releases/latest) and open it. Windows may warn about
   an unknown publisher: the program is not signed. Its SHA-256 is on that page, and you can [build it yourself](docs/BUILDING.md#the-installer).
2. Choose your game, an `.iso` or a folder, and where to install. If it cannot be used, the installer says so here.
3. Press **Install**. If this PC lacks Git, Python or the C++ tools, the installer gets them by itself (200 MB, from their makers' pages) and asks whether they are
   only for now or stay. Only for now: they are deleted at the end, and the next update downloads them again. Nothing is installed in Windows.
4. After 5 to 45 minutes, open the game from the shortcut.

![The installer](docs/img/setup.png)

Or without the installer, from a copy of this repository:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous.iso"
```

It can be stopped and started again. Later versions come through the launcher: *Extras > Updates*. [docs/BUILDING.md](docs/BUILDING.md) explains each step, updates and problems.

## First start

- The game starts in **English** with the **Original** look. Game language: *Settings > Language*. Look: *Settings > Graphics > Look*, or in the
  game under *Pause > Settings*, where it changes at once.
- The launcher is in English or Portuguese (*Settings > Language*).
- Low frame rate with an NVIDIA card that is hardly busy? See [docs/SETTINGS.md](docs/SETTINGS.md#nvidia-the-card-runs-slowly).

## Documents

| | |
|---|---|
| [BUILDING](docs/BUILDING.md) | your copy of the game, tools, steps, updates, your own profile, problems |
| [SETTINGS](docs/SETTINGS.md) | every option and switch, and where they are kept |
| [OPTIMIZATIONS](docs/OPTIMIZATIONS.md) | what made it fast, with numbers, and what failed |
| [VISUALS](docs/VISUALS.md) | the Remaster look: what each part does |
| [TEXTURES](docs/TEXTURES.md) | making the HD textures from your own game |
| [TOOLS](docs/TOOLS.md) | the scripts used to measure, profile and test |
| [CHANGELOG](CHANGELOG.md) | what is new |
| [THIRD-PARTY](THIRD-PARTY.md) | whose work this uses, and under which terms |

## State

It was tested in the open city, at the bridge and in a few missions of the first island, not through the whole game. Known limits:

- Tested on two PCs: a Ryzen 9 5900X with a GeForce RTX 3070, and, less and with 0.3.4, a Xeon E5-2630 v4 with a Radeon R7 360: 60 fps on average at 1080p in the performance
  test. Laptops, integrated graphics and handhelds have not been tried with this version.
- The speed was measured at the bridge only. Our own engine ran 18 minutes of fights in the city without an error. The missions after the
  bridge and interiors have not been checked yet.
- The Remaster looks have not been checked in interiors or at night. Skipping was tried on the opening film and on the scene at the bridge, not on every scene.
- NVIDIA's frame generation through MFG-Unlocker has not been measured here.
- DualSense and Switch Pro controllers are supported by the same code as the others, but nobody has tried them here.

## Licence and credits

Our own files are under the [MIT licence](LICENSE). The base code that setup downloads is [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn), made with
[ps3recomp](https://github.com/sp00nznet/ps3recomp); this is a project of its own, not connected with either, so please report problems here and not there. Everything has its own
terms: see [THIRD-PARTY.md](THIRD-PARTY.md). inFamous is a
trademark of Sony Interactive Entertainment.
