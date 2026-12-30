@echo off
rem builds build\lab\look_lab.exe (see look_lab.c)
call "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set "CL_=%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\clang-cl.exe"
if not exist "%~dp0..\..\build\lab" mkdir "%~dp0..\..\build\lab"
"%CL_%" /nologo /O2 /MD -w /I"%~dp0..\..\reborn\ps3recomp\libs\video" "%~dp0look_lab.c" /Fe"%~dp0..\..\build\lab\look_lab.exe" /Fo"%~dp0..\..\build\lab\\" /link d3d12.lib dxgi.lib d3dcompiler.lib dxguid.lib
