@echo off
rem Builds Rime from the pinned source the first time (needs git and the .NET SDK), then the mod.
rem The mod is written to mods\rm-levelloader. Install it with
rem   python LevelLoaderGen\install.py mods\rm-levelloader "<Server>\Admin\Mods"
rem rather than copying it over an install: see README.md.
cd /d "%~dp0"
set VERSION=%1
if "%VERSION%"=="" for /f %%v in ('python next-version.py') do set VERSION=%%v
if not exist rime\src\bin\Release\RimeREPL.dll python LevelLoaderGen\rime.py build || goto :error
python LevelLoaderGen\generate.py -i in rm-levelloader %VERSION% || goto :error
python LevelLoaderGen\report.py -i in -m mods\rm-levelloader --intermediate intermediate || goto :error
goto :end
:error
echo Build failed.
:end
pause
