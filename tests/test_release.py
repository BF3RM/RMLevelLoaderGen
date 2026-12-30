"""python -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import release

CHECK = os.path.join(ROOT, 'check-modes.py')

REALITYMOD = {
	'Enums/Enums.lua': '''
GameModeNames = {
	AAS_STANDARD = "AdvanceAndSecureStd", -- the first one
	SKR_STANDARD = "SkirmishStd"
}
''',
	'Config/Maps/GameModeConfig.lua': '''
RM_GAMEMODE_NAMES = {
	[GameModeType.TRN] = {
		[LayoutType.Standard] = "TrainingStd",
	}
}
''',
	'Maps/MapManager.lua': '''
local m_Maps = {
	--MP_OFF = require "__shared/Maps/MP_OFF", --TODO does not work
	---@module "MP_ONE"
	MP_ONE = require "__shared/Maps/MP_ONE",
}
''',
	'Maps/MP_ONE.lua': '''
return {
	name = 'MP_ONE',
	gameModes = {
		[GameModeNames.AAS_STANDARD] = m_AAS,
		-- [GameModeNames.SKR_STANDARD] = m_SKR,
		[RM_GAMEMODE_NAMES[GameModeType.TRN][LayoutType.Standard]] = GameModeTraining {
			fullName = 'Training } -- {',
			version = "v2",
			flags = { [1] = { id = 1, name = "A" } }
		}
	}
}
''',
}


def write(root, files):
	for name, text in files.items():
		path = os.path.join(root, name)
		os.makedirs(os.path.dirname(path), exist_ok=True)
		with open(path, 'w', encoding='utf-8') as f:
			f.write(text)


class CheckModes(unittest.TestCase):
	def check(self, gamemode_map, realitymod=None, header=('MP_ONE', 'ConquestLarge0')):
		with tempfile.TemporaryDirectory() as tmp:
			save = {'header': {'mapName': header[0], 'gameModeName': header[1]}, 'data': []}
			write(tmp, {'in/gamemode_map.json': json.dumps(gamemode_map), 'in/map_saves/a.json': json.dumps(save)})
			write(os.path.join(tmp, 'rm', 'ext', 'Shared'), {**REALITYMOD, **(realitymod or {})})
			run = subprocess.run([sys.executable, CHECK, '-i', os.path.join(tmp, 'in'),
								  '--realitymod', os.path.join(tmp, 'rm')], capture_output=True, text=True)
			return run.returncode, run.stdout + run.stderr

	def test_every_mode_listed(self):
		code, out = self.check({'MP_ONE/ConquestLarge0': ['MP_ONE/AdvanceAndSecureStd', 'MP_ONE/TrainingStd']})
		self.assertEqual(code, 0, out)
		self.assertIn('all 2 of RealityMod', out)

	def test_missing_mode_is_named(self):
		code, out = self.check({'MP_ONE/ConquestLarge0': ['MP_ONE/AdvanceAndSecureStd']})
		self.assertEqual(code, 1)
		self.assertIn('MP_ONE/TrainingStd', out)
		self.assertNotIn('MP_ONE/SkirmishStd', out)

	def test_entry_without_a_save(self):
		code, out = self.check({'MP_ONE/ConquestSmall0': ['MP_ONE/AdvanceAndSecureStd', 'MP_ONE/TrainingStd']})
		self.assertEqual(code, 1)
		self.assertIn('no such save', out)

	def test_unreadable_definition_is_not_skipped(self):
		strange = {'Maps/MP_ONE.lua': 'return { gameModes = { [GetMode()] = m_AAS } }'}
		code, _ = self.check({'MP_ONE/ConquestLarge0': []}, strange)
		self.assertNotEqual(code, 0)
		strange = {'Maps/MapManager.lua': 'local m_Maps = { MP_ONE = LoadMap("MP_ONE") }'}
		code, _ = self.check({'MP_ONE/ConquestLarge0': []}, strange)
		self.assertNotEqual(code, 0)


class Version(unittest.TestCase):
	def test_version(self):
		tags = ['0.7.8', '0.7.9', 'e2e-recordings']
		self.assertIsNone(release.version_problem('0.7.10', tags, '^0.7.9'))
		for bad in ('0.7.9', '0.7.1', '0.8.0', 'v0.7.10', '0.7', '0.7.10; rm -r .'):
			self.assertIsNotNone(release.version_problem(bad, tags, '^0.7.9'), bad)
		self.assertTrue(release.caret_accepts('^1.1.0', '1.9.0'))
		self.assertFalse(release.caret_accepts('^1.1.0', '2.0.0'))


if __name__ == '__main__':
	unittest.main()
