# Building

`Project-Conduit-Setup.exe` and `setup.ps1` do the same: the installer is a window around the script.

## Your copy of the game

You need the first inFamous from the PS3 disc: the European **BCES00220** or the American **BCUS98119**, without the game update. Their program files are identical.
[The README](../README.md#which-copy-of-the-game-works) says which other copies are known to work or not. We do not help with finding the game.

The installer and `setup.ps1 -Game` take it as an `.iso` or as a folder with `PS3_GAME`, and get it ready (`src\dump.ps1`):

| | |
|---|---|
| `.iso` | `src\disc.cs` takes `PS3_GAME` out of it, into `disc\` of the folder you install to: 1008 files, 6.9 GB in the European one. The console's system update on the disc stays out. The `.iso` is only read, and the game does not need it afterwards |
| encrypted `.iso` | the same, with the disc key beside it under the same name, ending in `.dkey` (32 hexadecimal digits). The programs that copy a disc 1:1 give that key too; there are none in here |
| `EBOOT.BIN` | the game's program, encrypted on every disc. [RPCS3](https://rpcs3.net) decrypts it to `EBOOT.elf`. It is downloaded from [its makers' releases](https://github.com/RPCS3/rpcs3-binaries-win/releases) (a fixed version, checked by SHA-256, unpacked with [7-Zip](https://github.com/ip7z/7zip)'s `7zr.exe`), used once and deleted. It needs Microsoft's C++ runtime in Windows, which PCs with other games have; if it is missing, Windows asks you to allow [its installation](https://aka.ms/vs/17/release/vc_redist.x64.exe) |
| folder | it stays where it is and is read there; only `EBOOT.elf` is added, if it is missing |

**To copy your own disc**: [PS3 Disc Dumper](https://github.com/13xforever/ps3-disc-dumper) makes such a folder on a PC with a Blu-ray drive that can read PS3 discs. RPCS3's
wiki has the [other ways](https://wiki.rpcs3.net/index.php?title=Help:Dumping_PlayStation_3_games).

An installed game under `dev_hdd0\game`, from RPCS3 or a console, is not enough: it holds only data that the game copied there, or its update.

**Without a download**, you can make `EBOOT.elf` yourself: in RPCS3, *Utilities > Decrypt PS3 Binaries*, and choose `PS3_GAME\USRDIR\EBOOT.BIN` of the disc, not the one of a game
update. The new file appears next to it.

### The right program

```powershell
Get-FileHash "D:\Dumps\inFamous\PS3_GAME\USRDIR\EBOOT.elf"
```

must say

```
095D851432F3B55179CD725B46838FFEDB3E5EB9F73889E52B6F11F3D3F494FD
```

Setup compares it too, and stops before building anything if it is another one. It looks at this file only: if a film, a sound or a texture of your copy is damaged, that
shows in the game.

## Tools

Building needs Git, Python 3.11 or newer (64-bit) and Microsoft's C++ tools with Clang. What this PC has is used; what it lacks, setup gets by itself (`src\tools.ps1`,
`-Tools temp` or `-Tools keep`):

| | Download | From |
|---|---|---|
| Git (MinGit) | 51 MB | [git-for-windows](https://github.com/git-for-windows/git/releases) |
| Python | 14 MB | [the Python project's package on nuget.org](https://www.nuget.org/packages/python) |
| C++: Clang 19.1.5, the C++ library, CMake, Ninja, the C# compiler, the Windows SDK | 131 MB | Microsoft: [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) and [the SDK's packages on nuget.org](https://www.nuget.org/packages/Microsoft.Windows.SDK.CPP) |

- They are plain files in `tools\` of the project's folder (0.8 GB). Nothing is installed in Windows and no administrator is asked for.
- **temp**: `tools\` is deleted when the game is ready; the next update downloads them again. **keep**: they stay for the next one. The choice is remembered.
- Only the files that are needed are read out of Microsoft's packages, and compared with the check sums in `src\tools.txt` (`make_tools.py` writes that list). Using them means
  accepting [their](https://go.microsoft.com/fwlink/?LinkId=2179911) [makers'](https://github.com/git-for-windows/git/blob/main/COPYING) [licences](https://docs.python.org/3/license.html).
- Visual Studio 2022, if you have it, needs *Desktop development with C++*, *C++ Clang Compiler for Windows* and *C++ CMake tools for Windows*; else it counts as missing.
- The HD textures ([TEXTURES](TEXTURES.md)) use Visual Studio and the `.venv` made with Python: keep the tools, or install your own, if you want to make them.

`setup.ps1 -Check` says what this PC lacks.

## setup.ps1

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous.iso" -Components dlss,xess,fsr
```

| Step | What it does |
|---|---|
| `tools` | gets Git, Python and the C++ tools if they are missing: [above](#tools) (200 MB, about a minute) |
| `game` | gets your copy ready: [above](#your-copy-of-the-game) (seconds, or some minutes for an `.iso` on a slow disk) |
| `upstream` | downloads the base code ([whose it is](../THIRD-PARTY.md)) at a fixed version into `reborn\` and applies `src\reborn-local.patch` |
| `components` | downloads the SDK files of the chosen upscalers from their makers (list: `src\launcher\components.txt`), checked by SHA-256 |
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
yours. Saves are in `dist\saves`. The game copies 1.3 GB of its data to
`dist\hdd0` at the first start, as it did on the console. If it came from an `.iso`, it is in `disc\`: keep that folder.

## Updating

![Updates in the launcher](img/updates.png)

**From the launcher**: once a day, when it opens, it asks the project's page on GitHub for the latest version, and shows *Update to ...* in the
main menu if there is one. *Extras > Updates* looks at once, turns the daily look off, and can go back to the version before. Looking for updates sends nothing about your PC.
An update downloads the new installer (11 MB), checks it against the SHA-256 that GitHub gives, and builds the new version in the folder of the old one with the
same game and components. What did not change is not built again. The old program stays in use until the new one is finished, and is then kept as
`ProjectConduit.before.exe`.

**By hand:** run the new installer on the same folder, or `git pull` and run `setup.ps1` again. (A clone made before
version 0.3.3 has to be made again: this repository's history starts there.) Saves and settings stay. If you changed something in `reborn\`
yourself, it is saved to `work\reborn-before-update.patch` before the update puts the new version in place.

## The recordings that come with the project

The compiler lays the code out by a *profile*, a record of what runs often, and the character jobs are joined by a record of which piece follows which. Since 0.3.1
ours are included, made in the crowd at the bridge and in the city. What runs often depends on the game much more than on the PC.

| File in `src\pgo` | What is in it |
|---|---|
| `conduit.proftext.xz` | for the compiler: names, checksums and counts of 155,000 functions. `pgo_pack.py` unpacks it for your folder |
| `spu_hot.json` | how often each part of four SPU job modules was seen running: only the busy ones are joined |
| `spu_hops.json` | how often one piece of SPU code followed another: the inner loops become single functions |

They hold names made from addresses, and numbers. There is no code, data, picture or sound of the game in them. A fourth recording, of values that SPU registers
always hold, does contain numbers from the game's memory and stays out; you can make it yourself (below).

## More speed: a profile from your own PC

If you play other places than we did, or change the code, your own recording fits better. `setup.ps1` prefers it to ours:

```powershell
# 1. a build that counts (slow to play)
$env:RB_PGO = 'GEN'; $env:RB_EXTRA = '-DPORT_PPU_VR=ALL -DPORT_PPU_ABI=ON'
src\build_reborn.cmd build-gen
# 2. play the heavy places for some minutes each; the counts go to this file every 30 seconds and when the game closes
$env:LLVM_PROFILE_FILE = "$PWD\work\pgo\game-%p.profraw"
#    (src\run_reborn.ps1 -Build build-gen starts it on a copy of a save)
# 3. join them
llvm-profdata merge -o work\pgo\merged.profdata work\pgo\game-*.profraw
# 4. build again: setup.ps1 sees work\pgo\merged.profdata and uses it
powershell -ExecutionPolicy Bypass -File setup.ps1
```

`llvm-profdata.exe` comes with Visual Studio's Clang (`VC\Tools\Llvm\x64\bin`). `pgo_pack.py make` packs one the way ours is.

The second recording, for the inner loops of the game's character jobs (`spu_region.py`; the loops gave 82.8 to 90.1 fps at the bridge here):

```powershell
python src\spu_hops.py on          # adds the recorder; then build into a separate folder and run the game
python src\spu_hops.py record build-hops work\hops.json
python src\spu_hops.py off
powershell -ExecutionPolicy Bypass -File setup.ps1
```

`python src\spu_hops.py --help` has the details, also for `work\consts.json`.

## The installer

```powershell
powershell -ExecutionPolicy Bypass -File src\launcher\make_setup.ps1
```

makes `dist-setup\Project-Conduit-Setup.exe`: the launcher program with this repository's files inside. It refuses to pack anything that is not text or one of the
launcher's own drawings. `Project-Conduit-Setup.exe --install <game> <folder> [components] [temp|keep]` runs it without a window.

**A new version:** change `VERSION` and `CHANGELOG.md`, make the installer, and publish a GitHub release with the tag `v<version>` that has
`Project-Conduit-Setup.exe` attached. Every launcher finds it from there: it reads the tag, the text and the file's SHA-256 from the release. To try it first,
set `LAUNCHER_UPDATE_URL` to an address that answers like `releases/latest`.

## Problems

| | |
|---|---|
| "No PS3_GAME\USRDIR" | a folder further in or out, or RPCS3's `dev_hdd0`: [Your copy of the game](#your-copy-of-the-game) |
| "This .iso is encrypted" | its `.dkey` has to be beside it, with the same name |
| "The end of this .iso is missing" | the copy was interrupted: copy it again |
| "not the one the port was made from" | another edition, or the program file of the game update: [The right program](#the-right-program) |
| The launcher shows no saved game that was there before | until 0.3.1 that happened with a European disc folder; 0.3.2 finds it again |
| The build stops with an error | read the end of `work\setup\build.log`; out of memory: `-Jobs 4` |
| A download "is not the expected file" | a proxy or antivirus changed it, or its maker replaced it; it is never used in that state |
| Windows blocks `setup.ps1` | start it with `-ExecutionPolicy Bypass` as above; for a downloaded zip: Properties > Unblock |
| The game closes with an error | `dist\logs`; report it with your graphics card and driver, without attaching saves or dumps |
| Folder names | no accents or other special characters in the path; spaces are fine |
