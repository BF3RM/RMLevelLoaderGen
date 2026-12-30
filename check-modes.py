#!/usr/bin/env python3
"""Check that every map and game mode has a level bundle. A mode without one loads forever.

    python check-modes.py [--realitymod <RealityMod checkout>] [--mod <built or released rm-levelloader>]

Without --realitymod it checks in/ against itself: every entry of gamemode_map.json belongs to a save, and
no mode is listed twice. With it, every game mode in RealityMod's map definitions needs an entry too.
--mod reads the list of a built mod instead of in/, for example of an unzipped release.
RealityMod is a private repository, so the workflows here cannot read it: RealityMod's own workflow runs this
script, and so does release.py.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read(*path):
	with open(os.path.join(*path), encoding='utf-8') as f:
		return f.read()


def strip_comments(lua):
	"""Lua without comments. Strings are kept, so a -- in a text is not a comment."""
	token = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|--\[(=*)\[.*?\]\1\]|--[^\n]*'
	return re.sub(token, lambda m: '' if m[0].startswith('--') else m[0], lua, flags=re.S)


def table(lua, start, what):
	"""The table whose { is the first one after `start`, without its braces."""
	begin = lua.index('{', start)
	depth = 0
	# strings first, so a brace in a text does not count
	for m in re.finditer(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]', lua[begin:]):
		depth += {'{': 1, '}': -1}.get(m[0], 0)
		if depth == 0:
			return lua[begin + 1:begin + m.start()]
	raise ValueError('%s: no end of the table' % what)


def keys(body):
	"""The text left of the = of every entry of a table, nested tables left out."""
	flat, depth = '', 0
	for m in re.finditer(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|.', body, flags=re.S):
		depth -= m[0] in ('}', ')')
		if depth == 0:
			flat += m[0]
		depth += m[0] in ('{', '(')
	return [entry.split('=', 1)[0].strip() for entry in re.split(r'[,;]', flat) if '=' in entry]


def assigned_table(lua, name, what):
	m = re.search(r'(?<![\w.])%s\s*=\s*(?=\{)' % re.escape(name), lua)
	if not m:
		raise ValueError('%s: no table %s' % (what, name))
	return table(lua, m.end(), what)


def realitymod_modes(repo):
	"""{'XP1_001/SkirmishStd', ...} for every map RealityMod registers in MapManager.lua."""
	shared = os.path.join(repo, 'ext', 'Shared')
	names = {}
	enum = assigned_table(strip_comments(read(shared, 'Enums', 'Enums.lua')), 'GameModeNames', 'Enums.lua')
	for key, value in re.findall(r'(\w+)\s*=\s*["\'](\w+)["\']', enum):
		names['[GameModeNames.%s]' % key] = value
	config = assigned_table(strip_comments(read(shared, 'Config', 'Maps', 'GameModeConfig.lua')), 'RM_GAMEMODE_NAMES',
							'GameModeConfig.lua')
	for kind, layouts in re.findall(r'\[(GameModeType\.\w+)\]\s*=\s*\{(.*?)\}', config, flags=re.S):
		for layout, value in re.findall(r'\[(LayoutType\.\w+)\]\s*=\s*["\'](\w+)["\']', layouts):
			names['[RM_GAMEMODE_NAMES[%s][%s]]' % (kind, layout)] = value

	manager = assigned_table(strip_comments(read(shared, 'Maps', 'MapManager.lua')), 'm_Maps', 'MapManager.lua')
	maps = re.findall(r'(\w+)\s*=\s*require\s*\(?\s*["\']__shared/([^"\']+)["\']', manager)
	if not maps or len(maps) != len(keys(manager)):
		raise ValueError('MapManager.lua: cannot read every map in m_Maps')

	modes = set()
	for name, path in maps:
		body = assigned_table(strip_comments(read(shared, *(path + '.lua').split('/'))), 'gameModes', path)
		for key in keys(body):
			mode = names.get(re.sub(r'\s', '', key)) or (re.fullmatch(r'\[\s*["\'](\w+)["\']\s*\]|(\w+)', key) or [None])[0]
			if mode is None:
				raise ValueError('%s: cannot read the game mode %s' % (path, key))
			modes.add(name + '/' + mode.strip('[]"\' '))
	return modes


def list_problems(gamemode_map, saves):
	problems, owner = [], {}
	for bundle, modes in gamemode_map.items():
		if bundle not in saves:
			problems.append('%s has entries in gamemode_map.json, but there is no such save in map_saves' % bundle)
		for mode in modes:
			if mode in owner:
				problems.append('%s is listed twice, under %s and %s' % (mode, owner[mode], bundle))
			if mode.split('/')[0] != bundle.split('/')[0]:
				problems.append('%s is listed under another map, %s' % (mode, bundle))
			owner[mode] = bundle
	return problems


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument('-i', '--input', default=os.path.join(HERE, 'in'))
	parser.add_argument('--realitymod', help='RealityMod checkout to compare with')
	parser.add_argument('--mod', help='rm-levelloader folder to check instead of --input')
	args = parser.parse_args()

	problems = []
	if args.mod:
		# {mode: bundle}, wrapped in a Lua string
		text = read(args.mod, 'ext', 'Shared', 'Levels', 'BundlesMap.lua')
		listed = set(json.loads(text[text.index('{'):text.rindex('}') + 1]))
		where = 'the list of ' + args.mod
	else:
		gamemode_map = json.loads(read(args.input, 'gamemode_map.json'))
		saves = set()
		for name in sorted(os.listdir(os.path.join(args.input, 'map_saves'))):
			if name.endswith('.json'):
				header = json.loads(read(args.input, 'map_saves', name))['header']
				saves.add(header['mapName'] + '/' + header['gameModeName'])
		problems = list_problems(gamemode_map, saves)
		# a mode with a save of its own needs no entry
		listed = saves.union(*gamemode_map.values())
		where = 'gamemode_map.json'

	wanted = realitymod_modes(args.realitymod) if args.realitymod else set()
	problems += ['%s is a game mode in RealityMod, but it is not in %s: the map would load forever' % (mode, where)
				 for mode in sorted(wanted - listed)]

	for problem in problems:
		print('ERROR: ' + problem, file=sys.stderr)
	if not problems:
		print('%d modes listed%s' % (len(listed), ', all %d of RealityMod among them' % len(wanted) if wanted else ''))
	return 1 if problems else 0


if __name__ == '__main__':
	sys.exit(main())
