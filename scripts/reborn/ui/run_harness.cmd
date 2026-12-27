@echo off
rem Builds ui_harness.exe in build\ui_harness (git-ignored) with the flags the game uses for rsx_ui_overlay.c, and runs it:
rem   run_harness.cmd <out dir> <width> <height> <scene> ...    (scenes: top of ui_harness.c;  UIH_BUILD=0 skips the build)
setlocal
set REPO=%~dp0..\..\..
set OUT=%REPO%\build\ui_harness
set SDK=%REPO%\reborn\ps3recomp
if not exist "%OUT%\assets" mkdir "%OUT%\assets"
if not "%UIH_BUILD%"=="0" (
  call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
  "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\clang-cl.exe" /nologo /std:c17 -MD /O2 /W4 -Wno-unused-parameter -msse4.1 -mavx2 ^
    /clang:-fms-compatibility-version=19.24 /GS- -DPS3RECOMP_SDL3=1 -I"%SDK%\include" -I"%REPO%\reborn\sdl3\include" -I"%SDK%\libs\input" -I"%SDK%\libs\video" ^
    "%~dp0ui_harness.c" /Fo"%OUT%\ui_harness.obj" /Fe"%OUT%\ui_harness.exe" /link d3d12.lib dxgi.lib d3dcompiler.lib dxguid.lib user32.lib || exit /b 1
)
copy /y "%REPO%\reborn\infamous-recomp\assets\ui_font.bin" "%OUT%\assets\" >nul
copy /y "%REPO%\reborn\infamous-recomp\assets\menu_art.bin" "%OUT%\assets\" >nul
copy /y "%REPO%\reborn\infamous-recomp\assets\pad_icons_ui.bin" "%OUT%\assets\" >nul
if "%~4"=="" exit /b 0
pushd "%OUT%"
ui_harness.exe %*
popd
