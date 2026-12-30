#!/usr/bin/env python3
"""Release rm-levelloader with one command. Run it on an up to date main:

    python release.py 0.7.10 --realitymod ../RealityMod

It checks the version, checks that every game mode of RealityMod has a level bundle, and starts the "Create
Release" workflow, which builds the maps on GitHub and publishes them to VUMM and GitHub. The build needs no
game files: the bundles hold only what is in in/map_saves, and refer to the game's objects by their id.
Needs git, and the GitHub command line (gh) logged in with write access. --dry-run stops before the release.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'https://github.com/BF3RM/RMLevelLoaderGen/actions/workflows/release.yml'


def git(*args):
	return subprocess.run(['git', '-C', HERE] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def numbers(version):
	return tuple(int(n) for n in version.split('.'))


def caret_accepts(wanted, version):
	"""Whether a dependency on `wanted` (^0.7.9) installs `version`. Below 1.0 a ^ keeps the second number."""
	low, new = numbers(wanted.lstrip('^')), numbers(version)
	fixed = 1 if low[0] else 2
	return new >= low and new[:fixed] == low[:fixed]


def version_problem(version, tags, wanted=None):
	if not re.fullmatch(r'\d+\.\d+\.\d+', version):
		return '%r is not a version like 0.7.10' % version
	released = [t for t in tags if re.fullmatch(r'\d+\.\d+\.\d+', t)]
	latest = max(released, key=numbers, default=None)
	if latest and numbers(version) <= numbers(latest):
		return '%s is not newer than the latest release, %s' % (version, latest)
	if wanted and not caret_accepts(wanted, version):
		return 'RealityMod asks for rm-levelloader %s, so servers would not get %s' % (wanted, version)
	return None


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument('version')
	parser.add_argument('--realitymod', help='RealityMod checkout with the maps this release is for')
	parser.add_argument('--dry-run', action='store_true', help='only check')
	parser.add_argument('--check-version', action='store_true', help='only check the version (used by the workflow)')
	args = parser.parse_args()

	if args.check_version:
		problem = version_problem(args.version, git('tag', '--list').split())
		if problem:
			sys.exit('ERROR: ' + problem)
		return

	if not args.realitymod:
		sys.exit('ERROR: --realitymod <RealityMod checkout> is needed, to check that every game mode has a bundle')

	# The workflow builds main as it is on GitHub, so that is what has to be checked.
	git('fetch', '-q', '--tags', 'origin', 'main')
	if git('rev-parse', 'HEAD') != git('rev-parse', 'FETCH_HEAD') or git('status', '--porcelain', '--', 'in'):
		sys.exit('ERROR: this checkout is not the main on GitHub. Run: git switch main && git pull, and keep in/ unchanged')

	with open(os.path.join(args.realitymod, 'mod.release.json'), encoding='utf-8') as f:
		wanted = json.load(f)['Dependencies']['rm-levelloader']
	problem = version_problem(args.version, git('tag', '--list').split(), wanted)
	if problem:
		sys.exit('ERROR: ' + problem)
	if subprocess.run([sys.executable, os.path.join(HERE, 'check-modes.py'), '--realitymod', args.realitymod]).returncode:
		sys.exit(1)

	print('Ready to release %s from %s' % (args.version, git('log', '-1', '--format=%h %s')))
	if args.dry_run:
		return
	if input('This publishes to VUMM and GitHub, and servers get it. Type the version to go on: ').strip() != args.version:
		sys.exit('Stopped, nothing was released.')
	try:
		subprocess.run(['gh', 'workflow', 'run', 'release.yml', '-R', 'BF3RM/RMLevelLoaderGen', '--ref', 'main',
						'-f', 'version=' + args.version], check=True)
	except (OSError, subprocess.CalledProcessError):
		sys.exit('ERROR: gh could not start the release. You can start it by hand: ' + PAGE)
	print('Started. Follow it here: ' + PAGE)


if __name__ == '__main__':
	main()
