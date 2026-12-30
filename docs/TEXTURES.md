# HD textures

The game's textures are small, and no filter changes that. They can be taken out of **your own copy** and enlarged four times on each side by an image model
that runs on your graphics card. The result is one or two packs:

| File | Setting | Content |
|---|---|---|
| `texturas.pak` | Textures: *HD* | the game's own colours |
| `remaster.pak` | Textures: *Remaster* | grain, relief, gloss and colour for each material (brick, concrete, metal, wood, cloth and more) |

> The packs are the game's art. They are for you: never publish them, nor the pictures in between. That is why there are none here.

## From the launcher

*Extras > HD Textures > Start*. That is all: the page downloads what it needs (79 MB, once), takes the textures out of your game, enlarges them and puts the packs
in place.

- **Stop and go on whenever you like**: *Pause* stops at once. You can also close the launcher or turn the PC off; *Continue* goes on where it was. When you open the
  game it stops by itself, and goes on when you close it.
- **Time**: about 1 h 40 min on an RTX 3070 for both kinds of colours with the far buildings (worked out from the first sixth of the work). One kind takes a
  little less; without the far buildings, less than half. Slower cards take longer.
- **Space**: 4.4 GB for each kind of colours, 9 GB with the far buildings, and 1.5 GB while it works.
- *Colours*: the game's own, *Remaster*, or both. *Far Buildings*: the pictures of distant blocks too.
- A pack that you have already is never touched.

Without a window: `ProjectConduit.exe --textures game|remaster|both` (add `,nofar` to leave the far buildings out). `logs\textures.txt` says how far it is.

It works in lots of half a minute. The pictures are enlarged by [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) with the model
[4xNomos8kSC](https://github.com/Phhofm/models/releases/tag/4xNomos8kSC) by Philip Hofmann; `texhd.exe`, made from [src/texhd](../src/texhd), puts back the colours of the original,
adds grain and relief, makes all the smaller sizes and compresses them. The code is [TexMaker.cs](../src/launcher/src/TexMaker.cs).

## The long way

The scripts in `src\texhd` do the same with a heavier model for the 1,774 colour textures: a diffusion model that also invents fine detail. About 8 hours on an RTX 3070,
and an 8 GB card.

1. Put these in `build\ia` in this repository. `src\texhd\fazer.ps1` has the exact versions and SHA-256 sums; read each model's licence on its page.

   | Folder | From |
   |---|---|
   | `modelos\sd` | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), Windows Vulkan build |
   | `modelos\gd\kandinsky.safetensors` | [Kandinsky ImageSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-ImageSR-2.0-INT8-ConvRot) |
   | `modelos\gd\ae.safetensors` | [the VAE it uses](https://huggingface.co/Comfy-Org/Z-Image) |
   | `realesrgan` | [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN) |
   | `models-extra` | [4xNomos8kSC](https://github.com/upscayl/custom-models) |

2. Have [ffmpeg](https://ffmpeg.org) in the `PATH`.
3. Run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File src\texhd\fazer.ps1 -Usrdir "D:\Dumps\inFamous\PS3_GAME\USRDIR" -Out "dist\texturas-hd" -Python .venv\Scripts\python.exe
   ```

4. Start the launcher and choose *Settings > Graphics > Look > Remaster*.

An empty file `build\ia\parar` stops the long step after the current picture; delete it and run the same command to go on.

## The steps

| Script | |
|---|---|
| `extrair.py`, `psarc.py` | take the compressed 2D textures out of the game's archives |
| `escolher.py` | leave out masks, ramps, noise and other data, and anything tiny |
| `texhd preparar` | decode, and mirror the edges so that repeating textures still join |
| `juntar.py`, `aumentar.py` | the 1,774 colour textures through the diffusion model, in tiles, a new process every 9 tiles (it slows down otherwise) |
| Real-ESRGAN with 4xNomos8kSC | normal maps, gloss and alpha |
| `texhd remaster` (`remaster.h`) | grain, relief, gloss and palette for each material, all sizes made from the new picture, compressed for the graphics card |
| `verificar.py` | checks a finished pack without the game |
| `trocar.py` | puts the pictures of a second pack into a finished one, the rest byte for byte. For the far houses: 1,747 pictures (`imposter-*`) enlarged with 4xNomos8kSC, 45 minutes, 4.9 GB more; the frame rate stayed the same |

Two lessons: a pack that improves only the largest two sizes looks as soft as before, because from two or three metres on you see the third; and most of the
game's walls are light beige, so each material has a target brightness to keep it from burning out in the evening sun.
