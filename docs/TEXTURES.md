# HD textures

The game's textures are small, and no filter changes that. These scripts take them out of **your own copy**, enlarge them four times on each side with
image models that run on your graphics card, and write two packs:

| File | Setting | Content |
|---|---|---|
| `texturas.pak` | Textures: *HD* | the game's own colours |
| `remaster.pak` | Textures: *Remaster* | grain, relief, gloss and colour for each material (brick, concrete, metal, wood, cloth and more) |

> The packs are the game's art. They are for you: never publish them, nor the pictures in between. That is why there are none here.

Each pack is about 4.4 GB and holds 5,022 textures. Making them took about 8 hours on an RTX 3070; it can be stopped and started again.

## Making them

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
