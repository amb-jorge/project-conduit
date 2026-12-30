@echo off
rem Configure + build the inFAMOUSreborn tree (reborn\, git-ignored) with clang-cl + Ninja.
rem   src\build_reborn.cmd [folder]     (default folder: build-pgo; more -D options in RB_EXTRA,
rem   RB_PGO=GEN|USE|OFF, RB_PROFILE=<file.profdata>)
rem Same settings as its installer (installer/infamous.toml [build]), minus PORT_SCRUB_PRIVATE,
rem which deletes files. Run src\prepare_reborn.py first.
setlocal
rem RB_LOG=<file>: everything goes there instead of the screen
if defined RB_LOG if not defined RB_LOGGING goto logged
set ROOT=%~dp0..
set BD=%~1
if "%BD%"=="" set BD=build-pgo
rem RB_TOOLS: the C++ tools that setup.ps1 has downloaded (tools\cpp, laid out as in Visual Studio); RB_VS: the Visual Studio it has found
set VSBT=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools
if defined RB_VS set "VSBT=%RB_VS%"
for %%E in (BuildTools Community Professional Enterprise) do (
  if not exist "%VSBT%\VC\Auxiliary\Build\vcvars64.bat" if exist "%ProgramFiles%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat" call set "VSBT=%ProgramFiles%\Microsoft Visual Studio\2022\%%E"
)
rem RB_PYTHON: the Python of the build scripts (they use nothing outside the standard library)
if "%RB_PYTHON%"=="" set RB_PYTHON=%ROOT%\.venv\Scripts\python.exe
if "%RB_PGO%"=="" set RB_PGO=USE
if "%RB_PROFILE%"=="" set RB_PROFILE=%ROOT%\reborn\installer\pgo\infamous.profdata

if defined RB_TOOLS goto own
call "%VSBT%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
goto ready
:own
set "VSBT=%RB_TOOLS%"
set "SDK=%RB_TOOLS%\sdk"
for /d %%D in ("%VSBT%\VC\Tools\MSVC\*") do set "MSVC=%%D"
for /d %%D in ("%SDK%\Include\*") do set "INC=%%D"
for /d %%D in ("%SDK%\bin\*") do set "PATH=%%D\x64;%PATH%"
set "INCLUDE=%MSVC%\include;%INC%\ucrt;%INC%\um;%INC%\shared;%INC%\winrt"
set "LIB=%MSVC%\lib\x64;%SDK%\ucrt\x64;%SDK%\um\x64"
rem Clang asks cl.exe which version it stands in for; there is none here
set "CL=-fms-compatibility-version=19.44 %CL%"
:ready
set PATH=%VSBT%\VC\Tools\Llvm\x64\bin;%VSBT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VSBT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%

rem /w: no warnings. A full build prints half a gigabyte of them through one pipe and the compilers stand waiting for it.
set CL=/w %CL%

cmake -S "%ROOT%\reborn\infamous-recomp" -B "%ROOT%\reborn\infamous-recomp\%BD%" -G Ninja ^
  -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DPORT_PPU_REGCACHE=ON -DPORT_PPU_MEMLEAN=ALL ^
  -DPORT_PGO=%RB_PGO% -DPORT_PGO_PROFILE="%RB_PROFILE%" ^
  -DPORT_REQUIRE_SDL3=ON -DPORT_SCRUB_PRIVATE=OFF ^
  -DPS3RECOMP_DIR="%ROOT%\reborn\ps3recomp" ^
  -DPython3_EXECUTABLE="%RB_PYTHON%" %RB_EXTRA% || exit /b 1

cmake --build "%ROOT%\reborn\infamous-recomp\%BD%" %BUILD_ARGS% || exit /b 1
exit /b 0

:logged
set RB_LOGGING=1
call "%~f0" %* > "%RB_LOG%" 2>&1 || exit /b 1
exit /b 0
