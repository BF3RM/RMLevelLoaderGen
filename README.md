# RMLevelLoaderGen

Contains all files required by [LevelLoaderGen](https://github.com/BF3RM/LevelLoaderGen) to generate our custom level loader mod.

## Pre-requisites

- [Python](https://www.python.org/downloads/) 3.9 or newer
- git and the [.NET SDK](https://dotnet.microsoft.com/download) (currently .NET 10), which builds Rime the first time

## Installation

Clone this repo **outside** your mods folder, with its submodule, as this repository should not be confused
with a Venice Unleashed mod. It generates a Venice Unleashed mod! Clone it in e.g. `Documents/Projects`:

```bash
git clone --recurse-submodules https://github.com/BF3RM/RMLevelLoaderGen.git
```

## Changing a level: from MapEditor to a tester's server

1. In game, edit the level in MapEditor and save the project (Project Settings > Save).
2. Export it to a file on the server's machine (no copy-paste):
   `python <MapEditor>/tools/level.py export "<project>" --db <Server>/Admin/Mods/MapEditor/mod.db`
3. Put the file in `in/map_saves/`, replacing that map's save, and open a pull request.
4. CI (`build.yml`) builds `rm-levelloader` on Linux with Rime from its pinned source, fails on anything the
   save holds that the level cannot carry, checks the build is reproducible, and attaches the mod to the run
   as the **`rm-levelloader-ci`** artifact (the pull request's Checks tab > the run > Artifacts).
5. A tester unzips the artifact into a folder named `rm-levelloader` and installs it over their loader, keeping
   the other levels:
   `python LevelLoaderGen/install.py rm-levelloader "<Server>/Admin/Mods"`

To try it before opening the pull request, MapEditor's `tools/level.py build <file> --base <this checkout>`
runs the same build locally. MapEditor's `docs/bake-pipeline.md` ("The pipeline in one page") explains each
step, and vu-devenv's `contrib/devenv/MapEditor/level-e2e` runs the whole chain in the game, recorded.

## Usage

Save files generated with [MapEditor](https://github.com/BF3RM/MapEditor) can be placed in the `in/map_saves`
folder. The files should have a `.json` extension, the file names themselves don't matter.

Once done with map modifications, run

```bash
./generate.sh [version]        # Linux / macOS
generate.bat [version]         # Windows
```

The first run builds Rime from the source pinned in `LevelLoaderGen/RIME_VERSION` (about 20 seconds). The mod
is written to `mods/rm-levelloader`, and a report lists every save's content per category. The build fails
rather than ship a level that is missing something the save holds; the report says what and why.

### Installing the mod

```bash
python LevelLoaderGen/install.py mods/rm-levelloader "<path_to_documents_bf3>/Server/Admin/Mods"
```

then enable `rm-levelloader` in `ModList.txt`.

Don't copy the folder over an existing install. `mod.json` lists the superbundles the server mounts, and a
copied `mod.json` from a build holding fewer levels silently switches the other levels off. `install.py`
merges the files and rewrites `mod.json` from the superbundles actually installed.

### Terrain edits

Terrain strokes painted in MapEditor are applied when the level loads, but the engine honours them only on
the **first level a server (or game client) loads after it starts**. Restart the server on a map whose
terrain was edited. See LevelLoaderGen's README for the details.

## Game modes

A map only loads in the game modes that `in/gamemode_map.json` lists for it. When RealityMod gets a new map or
mode, add it there and release. This finds what is missing:

```bash
python check-modes.py --realitymod ../RealityMod                             # this checkout
python check-modes.py --realitymod ../RealityMod --mod <rm-levelloader>      # a built or released mod
```

## Releasing

```bash
git switch main && git pull
python release.py 0.7.10 --realitymod ../RealityMod
```

This checks the version and the game modes, then starts the release workflow on GitHub, which builds all maps
and publishes them to VUMM and GitHub. It needs [`gh`](https://cli.github.com/) with write access here. No game
files are needed or uploaded: a bundle holds what is in the saves and refers to the game's objects by id.
RealityMod asks for `^0.7.9`, so servers get 0.7.x by themselves and 0.8.0 only after a change there.

## CI

`.github/workflows/build.yml` builds the mod on every push and pull request, fails on any dropped object and
checks that two builds are byte-identical. The release workflow (manual) does the same build and publishes it.
