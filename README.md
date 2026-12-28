![Project Conduit](docs/img/banner.png)

# Project Conduit

[Português](README.pt.md)

A faster and better-looking native PC version of **inFamous** (PS3, 2009), built on your own computer from **your own copy of the game**.
It takes [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn), a static recompilation of the game, and adds a large set of
optimisations, a modern picture that you can switch on or off, a launcher and an installer.

![The launcher](docs/img/launcher.png)

> **There is nothing of the game here.** No code, texture, sound, save or picture of inFamous is in this repository or in its installer. You
> need a legal copy of the PS3 game (BCES00220 or BCUS98119). What gets built holds code made from your copy: it is for you, do not share it.
>
> This is an unofficial fan project, not connected with Sony Interactive Entertainment or Sucker Punch Productions.

## What it adds

- **Speed.** In the heaviest scene we know (the crowd at the bridge in "The Escape"), a laptop with integrated Arc graphics went from 44 to about
  74 frames per second at 720p, and a Ryzen 9 5900X with an RTX 3070 from about 75 to about 100 at 1440p, without generated frames.
  Those engines used recordings of our own games, which cannot be shared, so what you build was slower than that. **Version 0.2.0 made up for it:
  what `setup.ps1` builds went from 79 to 134 on that desktop, in the same scene.** A little more comes from [your own recording](docs/BUILDING.md#more-speed-a-profile-from-your-own-pc).
  [docs/OPTIMIZATIONS.md](docs/OPTIMIZATIONS.md) lists every change, what it gave and what did not work.
- **DLSS, XeSS and FSR**, with frame generation (2x to 4x), on NVIDIA, Intel and AMD cards. They are downloaded from their makers, never included.
- **A Remaster look**, one switch from *Original* to *Remaster*: new light and colours, wet streets, relief and gloss on materials, soft and
  finer sun shadows, no PS3 haze, and optional HD textures made on your PC from your own game. See [docs/VISUALS.md](docs/VISUALS.md).
- **Controllers without extra programs**: DualShock 4, DualSense, Xbox and Switch Pro by USB or Bluetooth, with vibration, motion sensors, light
  bar and the right button icons. Keyboard and mouse work too.
- **Lighter options** for weaker processors: less detail far away, fewer people and cars. Off by default, they change at once.
- **Screens**: 720p to 4K, real 16:10 (more picture, no bars), high refresh rates, handhelds.
- **Every language on your disc**, chosen in the launcher or in the game.
- **Updates from the launcher**: it says when there is a new version and installs it with one choice. Saved games and settings stay, and you can go back.
- **A launcher in the game's own style** with graphics, controller test, save backups, trophies, a performance test and a page that downloads and
  checks the components.

![Components](docs/img/components.png)

## Install

You need Windows 10 or 11 (64-bit), a graphics card with Direct3D 12, a processor with AVX2, 5 GB of disk space and your
copy of the game with a decrypted `EBOOT.elf` ([how to get it](docs/BUILDING.md#your-copy-of-the-game)).

1. Download `Project-Conduit-Setup.exe` from the Releases page and open it. Windows may warn about an unknown publisher: the program is not signed. Its
   SHA-256 is on the Releases page, and you can [build it yourself](docs/BUILDING.md#the-installer).
2. Choose the folder of your game and where to install.
3. Press **Install**. If this PC lacks Git, Python or the C++ tools, the installer shows how to get them.
4. After 5 to 45 minutes, open the game from the shortcut.

![The installer](docs/img/setup.png)

Or without the installer, from a copy of this repository:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous"
```

It can be stopped and started again. Later versions come through the launcher: *Extras > Updates*. [docs/BUILDING.md](docs/BUILDING.md) explains each step, updates and problems.

## First start

- The game starts in **English** with the **Original** look. Game language: *Graphics > Game Language*. Look: *Graphics > Detail > Look*, or in the
  game under *Pause > Settings*, where it changes at once.
- The launcher is in English or Portuguese (*Graphics > Language of these menus*).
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

- Version 0.2.0 was measured at the bridge on the desktop only. Its long run, fights, missions and interiors have not been checked yet.
- Tested on two PCs: Ryzen 9 5900X + GeForce RTX 3070, and Core Ultra 9 185H + its integrated Arc graphics. AMD cards have not been tried.
- The Remaster look has not been checked in interiors, at night or in cutscenes.
- NVIDIA's frame generation through MFG-Unlocker has not been measured here.
- DualSense and Switch Pro controllers are supported by the same code as the others, but nobody has tried them here.

## Licence

Our own files are under the [MIT licence](LICENSE). Everything they build on has its own terms: see [THIRD-PARTY.md](THIRD-PARTY.md). inFamous is a
trademark of Sony Interactive Entertainment.
