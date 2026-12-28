# Building

`Project-Conduit-Setup.exe` and `setup.ps1` do the same: the installer is a window around the script.

## Your copy of the game

You need the PS3 disc version **BCES00220** or **BCUS98119**, without the game update, as a folder that holds `PS3_GAME`, and in
`PS3_GAME\USRDIR` a file `EBOOT.elf`: the decrypted `EBOOT.BIN`. Two ways to get it from your own disc:

- Install [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn) with its Setup. It opens your disc image and decrypts it. Then give its folder here.
- Dump the disc, and decrypt `EBOOT.BIN` with [RPCS3](https://rpcs3.net): *Utilities > Decrypt PS3 Binaries*.

`EBOOT.elf` must have this SHA-256; the script checks it:

```
095d851432f3b55179cd725b46838ffedb3e5eb9f73889e52b6f11f3d3f494fd
```

Nothing is ever written to the game's folder. We do not help with finding the game.

## Tools

| | |
|---|---|
| [Git](https://git-scm.com/download/win) | downloads inFAMOUSreborn |
| [Python](https://www.python.org/downloads/) 3.11 or newer, 64-bit | translates the game's code; packages go to a `.venv` folder here |
| [Visual Studio 2022 Build Tools](https://visualstudio.microsoft.com/downloads/) | *Desktop development with C++*, plus *C++ Clang Compiler for Windows* and *C++ CMake tools for Windows* |

`setup.ps1 -Check` says what is missing. The installer can open `winget` (Windows' package manager) for each of them; its questions and licences are yours
to answer in that window.

## setup.ps1

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous" -Components dlss,xess,fsr
```

| Step | What it does |
|---|---|
| `upstream` | clones inFAMOUSreborn at a fixed commit into `reborn\` and applies `scripts\reborn\reborn-local.patch` |
| `components` | downloads the SDK files of the chosen upscalers from their makers (list: `scripts\reborn\launcher\components.txt`), checked by SHA-256 |
| `python` | makes `.venv` with numpy, Pillow and capstone |
| `code` | translates the game's PPU and SPU code from your `EBOOT.elf` into C (1 to 10 minutes) |
| `patches` | optimises the translated code: [OPTIMIZATIONS](OPTIMIZATIONS.md) |
| `art` | draws the menu art and the button icons |
| `build` | compiles with clang-cl and a performance profile (3 to 40 minutes) |
| `launcher` | compiles the launcher and packs everything into `dist\ProjectConduit.exe` |

Each step remembers what it was made from and is skipped until that changes, so you can stop at any time and start again. `-Again <step>` repeats one.
`-Jobs 6` uses fewer programs at once if the PC runs out of memory. Everything it said is in `work\setup`.

**Components.** `-Components` takes `dlss`, `xess`, `fsr`, `mfg` (separated by commas) or `none`. Without it the script asks. The engine is compiled with
support for the chosen ones only: to add another later, run the installer or the script again with the new list. The launcher's *Components* page checks,
repairs and downloads the files that support needs while playing.

**Result.** `dist\` holds the game: `ProjectConduit.exe` and `game-folder.txt` (where your copy is). You can move the folder to another place or another PC of
yours. Saves are in `dist\saves`, or in the inFAMOUSreborn install if that is what you gave.

## Updating

![Updates in the launcher](img/updates.png)

**From the launcher** (since 0.2.0): once a day, when it opens, it asks the project's page on GitHub for the latest version, and shows *Update to ...* in the
main menu if there is one. *Extras > Updates* looks at once, turns the daily look off, and can go back to the version before. Nothing about your PC is sent.
An update downloads the new installer (7 MB), checks it against the SHA-256 that GitHub gives, and builds the new version in the folder of the old one with the
same game and components. What did not change is not built again. The old program stays in use until the new one is finished, and is then kept as
`ProjectConduit.before.exe`. While this project's page is private, the launcher asks through GitHub's own program (`gh`), if you are signed in there.

**By hand:** run the new installer on the same folder, or `git pull` and run `setup.ps1` again. Saves and settings stay. If you changed something in `reborn\`
yourself, it is saved to `work\reborn-before-update.patch` before the update puts the new version in place.

## More speed: a profile from your own PC

The compiler lays the code out by a *profile*, a record of what runs often. The one that comes with inFAMOUSreborn is used by default. It does not know this
project's changes, and a new one gave us 7 to 12 % in heavy scenes. To record your own:

```powershell
# 1. a build that counts (slow to play)
$env:RB_PGO = 'GEN'; $env:RB_EXTRA = '-DPORT_PPU_VR=ALL -DPORT_PPU_ABI=ON'
scripts\reborn\build_reborn.cmd build-gen
# 2. play the heavy places for some minutes each; the counts go to this file every 30 seconds and when the game closes
$env:LLVM_PROFILE_FILE = "$PWD\work\pgo\game-%p.profraw"
#    (scripts\reborn\run_reborn.ps1 -Build build-gen starts it on a copy of a save)
# 3. join them
llvm-profdata merge -o work\pgo\merged.profdata work\pgo\game-*.profraw
# 4. build again: setup.ps1 sees work\pgo\merged.profdata and uses it
powershell -ExecutionPolicy Bypass -File setup.ps1
```

`llvm-profdata.exe` comes with Visual Studio's Clang (`VC\Tools\Llvm\x64\bin`). A profile describes the game's code: do not publish it.

A second recording joins the inner loops of the game's character jobs into single functions (`spu_region.py`, 82.8 to 90.1 fps at the bridge here):

```powershell
python scripts\reborn\spu_hops.py on          # adds the recorder; then build into a separate folder and run the game
python scripts\reborn\spu_hops.py record build-hops work\hops.json
python scripts\reborn\spu_hops.py off
powershell -ExecutionPolicy Bypass -File setup.ps1
```

`python scripts\reborn\spu_hops.py --help` has the details, also for `work\consts.json`.

## The installer

```powershell
powershell -ExecutionPolicy Bypass -File scripts\reborn\launcher\make_setup.ps1
```

makes `dist-setup\Project-Conduit-Setup.exe`: the launcher program with this repository's files inside. It refuses to pack anything that is not text or one of the
launcher's own drawings. `Project-Conduit-Setup.exe --install <game> <folder> [components]` runs it without a window.

**A new version:** change `VERSION` and `CHANGELOG.md`, make the installer, and publish a GitHub release with the tag `v<version>` that has
`Project-Conduit-Setup.exe` attached. Every launcher finds it from there: it reads the tag, the text and the file's SHA-256 from the release. To try it first,
set `LAUNCHER_UPDATE_URL` to an address that answers like `releases/latest`.

## Problems

| | |
|---|---|
| "EBOOT.elf is missing" | see [Your copy of the game](#your-copy-of-the-game) |
| "not the one the port was made from" | another edition, or the game update is installed |
| The build stops with an error | read the end of `work\setup\build.log`; out of memory: `-Jobs 4` |
| A download "is not the expected file" | a proxy or antivirus changed it, or its maker replaced it; it is never used in that state |
| Windows blocks `setup.ps1` | start it with `-ExecutionPolicy Bypass` as above; for a downloaded zip: Properties > Unblock |
| The game closes with an error | `dist\logs`; report it with your graphics card and driver, without attaching saves or dumps |
| Folder names | no accents or other special characters in the path; spaces are fine |
