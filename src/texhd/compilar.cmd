@echo off
rem Builds texhd.exe; it runs with the C++ runtime that lies beside the engine (/MD: the small set of tools of setup.ps1 has no other).   compilar.cmd [out.exe]     default: build\ia\bin\texhd.exe
rem RB_TOOLS, RB_VS: as in ..\build_reborn.cmd
setlocal
set "OUT=%~f1"
if "%~1"=="" set "OUT=%~dp0..\..\build\ia\bin\texhd.exe"
for %%F in ("%OUT%") do set "DIR=%%~dpF"
if not exist "%DIR%" mkdir "%DIR%"
if defined RB_TOOLS goto own
set "VSBT=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools"
if defined RB_VS set "VSBT=%RB_VS%"
for %%E in (BuildTools Community Professional Enterprise) do (
  if not exist "%VSBT%\VC\Auxiliary\Build\vcvars64.bat" if exist "%ProgramFiles%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat" call set "VSBT=%ProgramFiles%\Microsoft Visual Studio\2022\%%E"
)
call "%VSBT%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1 || exit /b 1
goto ready
:own
set "VSBT=%RB_TOOLS%"
set "SDK=%RB_TOOLS%\sdk"
for /d %%D in ("%VSBT%\VC\Tools\MSVC\*") do set "MSVC=%%D"
for /d %%D in ("%SDK%\Include\*") do set "INC=%%D"
for /d %%D in ("%SDK%\bin\*") do set "PATH=%%D\x64;%PATH%"
set "INCLUDE=%MSVC%\include;%INC%\ucrt;%INC%\um;%INC%\shared;%INC%\winrt"
set "LIB=%MSVC%\lib\x64;%SDK%\ucrt\x64;%SDK%\um\x64"
set "CL=-fms-compatibility-version=19.44 %CL%"
:ready
set "PATH=%VSBT%\VC\Tools\Llvm\x64\bin;%PATH%"
rem TEXHD_ARCH: setup.ps1 leaves it blank on a processor without AVX2
if not defined TEXHD_ARCH set "TEXHD_ARCH=/arch:AVX2"
clang-cl /nologo /O2 /EHsc /std:c++17 %TEXHD_ARCH% /fp:fast /MD -Wno-everything "%~dp0texhd.cpp" /Fo"%DIR%\" /Fe"%OUT%" ole32.lib windowscodecs.lib uuid.lib || exit /b 1
del "%DIR%texhd.obj" >nul 2>&1
exit /b 0
