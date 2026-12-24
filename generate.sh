#!/usr/bin/env bash
# Build rm-levelloader from in/: Rime from the pinned source the first time (needs git and the .NET SDK),
# then the mod in mods/rm-levelloader, then the drop report (fails on anything the saves asked for that the
# build does not contain).
#
#   ./generate.sh [version]            default: the patch after the latest release tag (next-version.py)
#
# Install with  python3 LevelLoaderGen/install.py mods/rm-levelloader "<Server>/Admin/Mods"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
[[ -f rime/src/bin/Release/RimeREPL.dll ]] || python3 LevelLoaderGen/rime.py build
python3 LevelLoaderGen/generate.py -i in rm-levelloader "${1:-$(python3 next-version.py)}"
python3 LevelLoaderGen/report.py -i in -m mods/rm-levelloader --intermediate intermediate
