![Project Conduit: inFamous PC port](docs/img/banner.png)

# Project Conduit: inFamous PC port

**[Download](https://github.com/amb-jorge/project-conduit/releases/latest)** · [Which copy of the game works](#which-copy-of-the-game-works) · [Install](#install) ·
[Questions](#questions) · [What is new](CHANGELOG.md) · [Português](README.pt.md)

**Play inFamous on PC.** An unofficial PC port of the first **inFamous** (PS3, 2009) for Windows 10 and 11: native, not an emulator, faster and better-looking than on the console, up to 4K and
high frame rates. It is built on your own computer from **your own copy of the game**: the game's program translated into a Windows one, with a large set of optimisations, a modern picture that
you can switch on or off, a launcher and an installer.

![inFamous on PC: the launcher](docs/img/launcher.png)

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

- **Speed.** 341 frames per second on average in the city at 1440p, and 200 in its slowest moments, on a Ryzen 9 5900X with an RTX 3070. Held to 4 cores it is 231 and 143. [More numbers](#performance).
  [docs/OPTIMIZATIONS.md](docs/OPTIMIZATIONS.md) tells how the earlier versions got there, and what did not work.
- **DLSS, XeSS and FSR**, with frame generation (2x to 4x), on NVIDIA, Intel and AMD cards. They are downloaded from their makers, never included.
- **Two Remaster looks**, one switch away from *Original*: *Remaster* with clean light and lively colours, and *Remaster Classic*, warmer and with wet
  streets. Relief and gloss on materials, soft and finer sun shadows, no PS3 haze, and optional HD textures that the launcher makes on your PC from your own game. See
  [docs/VISUALS.md](docs/VISUALS.md).
- **Skip scenes**: hold Circle (B on Xbox, Esc on the keyboard).
- **Controllers without extra programs**: DualShock 4, DualSense, Xbox and Switch Pro by USB or Bluetooth, with vibration, motion sensors, light
  bar and the right button icons. Keyboard and mouse work too.
- **Weaker PCs too**: it uses what the processor has, from two cores up, with or without AVX2.
- **Lighter options** for weaker processors: less detail far away, fewer people and cars. Off by default, they change at once.
- **Screens**: 720p to 4K, real 16:10 (more picture, no bars), high refresh rates, handhelds.
- **Every language on your disc**, chosen in the launcher or in the game.
- **Updates from the launcher**: it says when there is a new version and installs it with one choice. Saved games and settings stay, and you can go back.
- **A launcher in the game's own style** with graphics, controller test, save backups, trophies, a performance test that plays by itself and a page that downloads and
  checks the components.
- **Nothing is sent about you or your PC.** Only if you choose it, after a performance test, the result goes to us without names, and you see every value first:
  [what is sent](docs/SETTINGS.md#performance-test).

![Components](docs/img/components.png)

## Performance

Version 0.3.6, *Extras > Performance Test*: five scenes of the city, *Original* look, no upscaler and no generated frames, on a Ryzen 9 5900X with a GeForce RTX 3070. Frames per second, average and
slowest 1 %:

| | 0.3.6 | 0.3.4 |
|---|---|---|
| 1440p, all 12 cores | **341** / 200 | 198 / 99 |
| 4K, all 12 cores | **304** / 186 | |
| 1440p, held to 6 cores | **261** / 160 | |
| 1440p, held to 4 cores | **231** / 143 | 134 / 74 |
| 1440p, held to 2 cores (4 threads) | **130** / 74 | did not finish |
| 1440p, all 12 cores, without AVX2 | **291** / 163 | needed AVX2 |

The test has no fights. In fights in the city, with the *Remaster* look, HD textures, twice the detail distance, fewer people and XeSS Quality at 1440p, the same PC draws about 200, and 131 in the
slowest moments. A real 4-core or 2-core processor is usually slower than ours held to that many, so other PCs will differ: the test tells you how fast yours is.

## Install

You need Windows 10 or 11 (64-bit), a graphics card with Direct3D 12, a 64-bit processor with SSE4.1 (Intel since 2008, AMD since 2011; AVX2 is faster, but not needed), 6 GB of disk space (14 GB if the game
comes from an `.iso`), and [your copy of the game](#which-copy-of-the-game-works).

1. Download `Project-Conduit-Setup.exe` from the [Releases page](https://github.com/amb-jorge/project-conduit/releases/latest) and open it. Windows may warn about
   an unknown publisher: the program is not signed. Its SHA-256 is on that page, and you can [build it yourself](docs/BUILDING.md#the-installer).
2. Choose your game, an `.iso` or a folder, and where to install. If it cannot be used, the installer says so here.
3. Press **Install**. If this PC lacks Git, Python or the C++ tools, the installer gets them by itself (200 MB, from their makers' pages) and asks whether they are
   only for now or stay. Only for now: they are deleted at the end, and the next update downloads them again. Nothing is installed in Windows.
4. After 5 to 45 minutes, open the game from the shortcut.

![Installing inFamous on PC](docs/img/setup.png)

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

## Questions

**Is inFamous on PC?** Not officially: as far as we know it was only released for the PlayStation 3. This project makes a Windows version out of the PS3 game that you own.

**Is this an emulator?** No. An emulator such as RPCS3 plays the PS3 game as it is, by imitating the console. Here the game's program is translated once, on your PC, into a Windows program that runs by
itself with Direct3D 12.

**Can I download inFamous for PC here?** You can download the installer, which is free. The game is not in it: you need your own copy from the PS3 disc.

**Will it run on my PC?** You need Windows 10 or 11, a graphics card with Direct3D 12 and a 64-bit processor with SSE4.1. AVX2 is not needed. The performance test in the launcher tells you how fast it is.

**Does it work with inFamous 2, Festival of Blood, Second Son or First Light?** No, only with the first inFamous.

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
- PCs with 2, 4 and 6 cores, and processors without AVX2, were only simulated on the first of those two.
- It ran half an hour of fights and crowds without an error. The missions after the bridge and interiors have not been checked yet.
- The Remaster looks have not been checked in interiors or at night. Skipping was tried on the opening film and on the scene at the bridge, not on every scene.
- NVIDIA's frame generation through MFG-Unlocker has not been measured here.
- DualSense and Switch Pro controllers are supported by the same code as the others, but nobody has tried them here.

## Licence and credits

Our own files are under the [MIT licence](LICENSE). The base code that setup downloads is [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn), made with
[ps3recomp](https://github.com/sp00nznet/ps3recomp); this is a project of its own, not connected with either, so please report problems here and not there. Everything has its own
terms: see [THIRD-PARTY.md](THIRD-PARTY.md). inFamous is a
trademark of Sony Interactive Entertainment.
