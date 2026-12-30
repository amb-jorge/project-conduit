"""Writes components.txt, the list the launcher (Parts.cs) and components.ps1 download from: what, from which official address, how large, which SHA-256.
usage: python make_components.py <folder with dlss-sdk, xess-sdk, fsr-sdk and mfg-unlocker as they came from their makers> <XeSS_SDK zip> <MFGUnlocker zip> [LICENSE and NOTICE.md of the mod]
A new version = new numbers below, the new files in that folder, and this run again. Look at the result before trusting it."""
import hashlib, os, sys
R, XZ, MZ = sys.argv[1:4]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "components.txt")
D = "https://raw.githubusercontent.com/NVIDIA/DLSS/v310.9.16/"; A = "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/v2.4.0/"; M = "https://raw.githubusercontent.com/dashdogy/MFG-Unlocker/v1.8.1/"
def h(p): return "%d|%s" % (os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest())
L = ["# Components from their makers' own pages. Made by make_components.py; read by src\\Parts.cs and by ..\\components.ps1.",
     "# part|id|name|version|for (nvidia, amd, intel, all)|page|licence page[|parts it needs]",
     "# file|id|in the engine's folder (- = only to compile)|in reborn\\ (- = only to play)|bytes|sha256|address",
     "# zip|id|bytes|sha256|address",
     "# item|id|in the engine's folder|in reborn\\|bytes|sha256|path inside the zip",
     "# a zip whose sha256 is - : its files are checked one by one. \"textures\": what src\\TexMaker.cs makes the HD textures with, asked for on that page only"]
def part(*a): L.append("part|" + "|".join(a))
def file(i, motor, sdk, url, src=None): L.append("file|%s|%s|%s|%s|%s" % (i, motor, sdk, h(os.path.join(R, src or sdk)), url))
def item(i, motor, sdk, inside): L.append("item|%s|%s|%s|%s|%s" % (i, motor, sdk, h(os.path.join(R, sdk)), inside))
part("dlss", "NVIDIA DLSS", "310.9.16", "nvidia", "https://github.com/NVIDIA/DLSS", "https://github.com/NVIDIA/DLSS/blob/v310.9.16/LICENSE.txt")
file("dlss", "nvngx_dlss.dll", r"dlss-sdk\lib\Windows_x86_64\rel\nvngx_dlss.dll", D + "lib/Windows_x86_64/rel/nvngx_dlss.dll")
file("dlss", "DLSS-LICENSE.txt", r"dlss-sdk\LICENSE.txt", D + "LICENSE.txt")
file("dlss", "-", r"dlss-sdk\lib\Windows_x86_64\x64\nvsdk_ngx_d.lib", D + "lib/Windows_x86_64/x64/nvsdk_ngx_d.lib")
for f in ("nvsdk_ngx.h", "nvsdk_ngx_defs.h", "nvsdk_ngx_helpers_d3d.h", "nvsdk_ngx_loader.h", "nvsdk_ngx_params.h", "nvsdk_ngx_standalone_common.h", "nvsdk_ngx_standalone_cuda.h"): file("dlss", "-", "dlss-sdk\\include\\" + f, D + "include/" + f)
part("xess", "Intel XeSS", "3.0.2", "all", "https://github.com/intel/xess", "https://github.com/intel/xess/blob/v3.0.2/LICENSE.txt")
L.append("zip|xess|%s|https://github.com/intel/xess/releases/download/v3.0.2/XeSS_SDK_3.0.2.zip" % h(XZ))
for f in ("libxess.dll", "libxess_fg.dll", "libxell.dll"): item("xess", f, "xess-sdk\\bin\\" + f, "bin/" + f)
X = "https://raw.githubusercontent.com/intel/xess/v3.0.2/"
item("xess", "XeSS-LICENSE.txt", r"xess-sdk\LICENSE.txt", "LICENSE.txt"); item("xess", "XeSS-third-party-programs.txt", r"xess-sdk\third-party-programs.txt", "third-party-programs.txt")
for f in ("xell/xell.h", "xell/xell_d3d12.h", "xess/xess.h", "xess/xess_d3d12.h", "xess_fg/xefg_swapchain.h", "xess_fg/xefg_swapchain_d3d12.h"): file("xess", "-", "xess-sdk\\inc\\" + f.replace("/", "\\"), X + "inc/" + f)
part("fsr", "AMD FSR", "2.4.0", "all", "https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK", "https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/blob/v2.4.0/docs/license.md")
K = "fsr-sdk\\Kits\\FidelityFX\\"
for f in ("loader", "upscaler", "framegeneration"): f = "amd_fidelityfx_%s_dx12.dll" % f; file("fsr", f, K + "signedbin\\" + f, A + "Kits/FidelityFX/signedbin/" + f)
file("fsr", "FSR-LICENSE.txt", r"fsr-sdk\license.md", A + "docs/license.md")
for f in ("api/include/ffx_api.h", "api/include/ffx_api_types.h", "api/include/dx12/ffx_api_dx12.h", "upscalers/include/ffx_upscale.h", "framegeneration/include/ffx_framegeneration.h",
          "framegeneration/include/ffx_framegeneration_api_types.h", "framegeneration/include/dx12/ffx_api_framegeneration_dx12.h"): file("fsr", "-", K + f.replace("/", "\\"), A + "Kits/FidelityFX/" + f)
part("mfg", "MFG-Unlocker", "1.8.1", "nvidia-optional", "https://github.com/dashdogy/MFG-Unlocker", "https://github.com/dashdogy/MFG-Unlocker/blob/v1.8.1/LICENSE", "dlss,xess")
L.append("zip|mfg|%s|https://github.com/dashdogy/MFG-Unlocker/releases/download/v1.8.1/MFGUnlocker-v1.8.1.zip" % h(MZ))
item("mfg", r"mfg\MFGUnlocker.dll", r"mfg-unlocker\MFGUnlocker.dll", "MFGUnlocker.dll"); S = "Only for games without DLSS/RTXMFG-Streamline/"
for f in ("sl.interposer.dll", "LICENSE-Streamline.txt", "Streamline-3rd-party-licenses.md"): item("mfg", "mfg\\RTXMFG-Streamline\\" + f, "mfg-unlocker\\RTXMFG-Streamline\\" + f, S + f)
for a, b in (("LICENSE", "MFG-Unlocker-LICENSE.txt"), ("NOTICE.md", "MFG-Unlocker-NOTICE.md")):
    if len(sys.argv) > 4: L.append("file|mfg|mfg\\%s|mfg-unlocker\\%s|%s|%s" % (b, b, h(os.path.join(sys.argv[4], a)), M + a))
# for the page of the HD textures (src\TexMaker.cs): the program and the model that enlarge the pictures, each file with its own sum
L += [r"part|texhd|Real-ESRGAN, 4xNomos8kSC|0.2.5.0|textures|https://github.com/xinntao/Real-ESRGAN|https://github.com/xinntao/Real-ESRGAN/blob/master/LICENSE",
      r"zip|texhd|45474481|-|https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip",
      r"item|texhd|texhd-models\realesrgan-ncnn-vulkan.exe|-|6161408|07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c|realesrgan-ncnn-vulkan.exe",
      r"item|texhd|texhd-models\vcomp140.dll|-|182704|8f72ef2e483465444b2059fc6744d6cb22cd8d8a27f6fa56befd2a42dcd0f78b|vcomp140.dll",
      r"file|texhd|texhd-models\4xNomos8kSC.bin|-|33424520|da16e3880d87b177b7c6b659bbd880f8a101b868eb9ebc08d69eaa6d3edc4517|https://raw.githubusercontent.com/upscayl/custom-models/4b6d2cfa59c7442af115dfc6e50fd8d7d40b96ef/models/4xNomos8kSC.bin",
      r"file|texhd|texhd-models\4xNomos8kSC.param|-|108039|4576ed5c2fc5fa250d3c3d585ef02248f26abdfc1867088078f501fe71e5d61e|https://raw.githubusercontent.com/upscayl/custom-models/4b6d2cfa59c7442af115dfc6e50fd8d7d40b96ef/models/4xNomos8kSC.param"]
open(OUT, "w", encoding="ascii", newline="\r\n").write("\n".join(L) + "\n"); print(OUT, len(L), "lines")
