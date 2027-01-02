@echo off
rem Builds out\ProjectConduit.exe: one file, WPF on the .NET Framework 4.8 that Windows 10/11 already has.
rem Needs only a Roslyn compiler (Visual Studio 2022 Build Tools, or the .NET SDK); no reference assemblies, no packages:
rem it compiles against the framework installed in Windows.   build.cmd art = draw art\ again first (Python, numpy, scipy, Pillow)
setlocal
cd /d "%~dp0"
if /i "%~1"=="art" ( python make_art.py || exit /b 1 & python make_icon.py || exit /b 1 )

set "FW=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319"
if not exist "%FW%\WPF\PresentationFramework.dll" ( echo .NET Framework 4.8 with WPF not found in "%FW%". & exit /b 1 )

set "CSC="
rem RB_TOOLS: the C++ tools that setup.ps1 has downloaded; they have the compiler too
if defined RB_TOOLS if exist "%RB_TOOLS%\MSBuild\Current\Bin\Roslyn\csc.exe" set CSC="%RB_TOOLS%\MSBuild\Current\Bin\Roslyn\csc.exe"
if not defined CSC if defined RB_VS if exist "%RB_VS%\MSBuild\Current\Bin\Roslyn\csc.exe" set CSC="%RB_VS%\MSBuild\Current\Bin\Roslyn\csc.exe"
for %%E in (BuildTools Community Professional Enterprise) do (
  if not defined CSC if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\MSBuild\Current\Bin\Roslyn\csc.exe" set CSC="%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\MSBuild\Current\Bin\Roslyn\csc.exe"
  if not defined CSC if exist "%ProgramFiles%\Microsoft Visual Studio\2022\%%E\MSBuild\Current\Bin\Roslyn\csc.exe" set CSC="%ProgramFiles%\Microsoft Visual Studio\2022\%%E\MSBuild\Current\Bin\Roslyn\csc.exe"
)
if not defined CSC for /d %%D in ("%ProgramFiles%\dotnet\sdk\*") do if exist "%%D\Roslyn\bincore\csc.dll" set CSC=dotnet "%%D\Roslyn\bincore\csc.dll"
if not defined CSC ( echo No C# compiler: install Visual Studio 2022 Build Tools or the .NET SDK. & exit /b 1 )

if not exist out mkdir out
if exist out\ProjectConduit.old del /q out\ProjectConduit.old >nul 2>&1
rem a running launcher cannot be overwritten, but it can be renamed
if exist out\ProjectConduit.exe ( del /q out\ProjectConduit.exe >nul 2>&1 & if exist out\ProjectConduit.exe ren out\ProjectConduit.exe ProjectConduit.old )

setlocal enabledelayedexpansion
set "RES="
for %%F in (art\*.png art\pad_*.txt components.txt) do set RES=!RES! /resource:%%F,%%~nxF
%CSC% /nologo /noconfig /nostdlib+ /target:winexe /platform:x64 /optimize+ /debug- /deterministic+ /langversion:latest /codepage:65001 /warn:4 /nowarn:1701,1702 ^
  /out:out\ProjectConduit.exe /win32icon:art\icon.ico /win32manifest:app.manifest %RES% ^
  /r:"%FW%\mscorlib.dll" /r:"%FW%\System.dll" /r:"%FW%\System.Core.dll" /r:"%FW%\System.Xml.dll" /r:"%FW%\System.Xaml.dll" /r:"%FW%\System.Management.dll" /r:"%FW%\System.IO.Compression.dll" /r:"%FW%\System.Web.Extensions.dll" ^
  /r:"%FW%\WPF\WindowsBase.dll" /r:"%FW%\WPF\PresentationCore.dll" /r:"%FW%\WPF\PresentationFramework.dll" src\*.cs
if errorlevel 1 ( echo Build failed. & exit /b 1 )
copy /y THIRD-PARTY.txt out\ >nul
echo out\ProjectConduit.exe
