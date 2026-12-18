#!/usr/bin/env python3
"""The version a build that is not a release gets: the patch after the latest release tag (0.7.9 -> 0.7.10).

RealityMod depends on rm-levelloader ^<major>.<minor>.<patch> (mod.release.json), so a build numbered
0.0.0-dev is refused next to it; this one is accepted, and still newer than the release it follows.
A checkout without tags (a shallow clone) gets 0.0.1.
"""
import re
import subprocess

tags = subprocess.run(['git', 'tag', '--list'], capture_output=True, text=True).stdout.split()
releases = [tuple(int(n) for n in t.split('.')) for t in tags if re.fullmatch(r'\d+\.\d+\.\d+', t)]
major, minor, patch = max(releases, default=(0, 0, 0))
print('%d.%d.%d' % (major, minor, patch + 1))
