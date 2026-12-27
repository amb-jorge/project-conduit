@echo off
rem texhd.exe -> build\ia\bin
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
clang-cl /nologo /O2 /EHsc /std:c++17 /arch:AVX2 /fp:fast /MT -Wno-everything "%~dp0texhd.cpp" /Fo"%~dp0..\..\..\build\ia\bin\\" /Fe"%~dp0..\..\..\build\ia\bin\texhd.exe" ole32.lib windowscodecs.lib uuid.lib
