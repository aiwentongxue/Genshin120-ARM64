#!/usr/bin/env python3
"""Synthetic renderer, per-edition Wine data and reporting regression checks."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import measure
import snapshot
import summarize


class RendererTests(unittest.TestCase):
    def renderer(self, executable, opened, region=None):
        ps = Mock(stdout='Fri Dec 18 12:00:00 2026 D:\\Test Game\\'+executable+'\n')
        files = Mock(stdout='n/Test Game/'+opened+'\n')
        with patch.object(measure.sp, 'run', side_effect=[ps,files]):
            return measure.confirm_renderer('1000', region)[1]

    def test_cn(self):
        self.assertEqual(self.renderer('YuanShen.exe','YuanShen.EXE'),'cn')

    def test_global(self):
        self.assertEqual(self.renderer('GenshinImpact.exe','GenshinImpact.exe'),'global')

    def test_other_region(self):
        with self.assertRaises(SystemExit):
            self.renderer('YuanShen.exe','YuanShen.exe','global')

    def test_wrong_file(self):
        with self.assertRaises(SystemExit):
            self.renderer('GenshinImpact.exe','YuanShen.exe')

    def test_unrelated_process(self):
        with self.assertRaises(SystemExit):
            self.renderer('OtherYuanShen.exe','YuanShen.exe')


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.data = r'''[Software\\miHoYo\\\x539f\x795e] 0
"Screenmanager Resolution Width_h1"=dword:00000a00
[Software\\miHoYo\\Genshin Impact] 0
"Screenmanager Resolution Width_h1"=dword:00000f00
[Software\\Unknown\\Genshin Impact] 0
"Screenmanager Resolution Width_h1"=dword:00000001
'''

    def test_scoped_settings(self):
        self.assertIn('00000a00',snapshot.game_section(self.data,'cn'))
        self.assertNotIn('00000f00',snapshot.game_section(self.data,'cn'))
        self.assertIn('00000f00',snapshot.game_section(self.data,'global'))
        self.assertNotIn('00000001',snapshot.game_section(self.data,'global'))

    def test_ambiguous_settings_unavailable(self):
        duplicate=self.data+self.data
        self.assertFalse(snapshot.game_section(duplicate,'global'))
        self.assertEqual(snapshot.graphics('')['graphics'],'unavailable')

    def test_unknown_graphics_not_treated_as_equal(self):
        self.assertEqual(snapshot.graphics('"GENERAL_DATA_h2389025596"=hex:00')['graphics'],'unavailable')

    def test_both_versions_require_explicit_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            (base/'user.reg').write_text(self.data)
            (base/'cxbottle.conf').write_text('test')
            for file in ['YuanShen.exe','GenshinImpact.exe']:
                (base/file).write_bytes(b'fixture')
            with self.assertRaises(ValueError):
                snapshot.snapshot(base,base)
            cn=snapshot.snapshot(base,base,'cn')
            global_=snapshot.snapshot(base,base,'global')
            self.assertNotEqual(cn['Screenmanager'],global_['Screenmanager'])
            self.assertNotIn('游戏/GenshinImpact.exe',cn)
            self.assertNotIn('游戏/YuanShen.exe',global_)


class ReportTests(unittest.TestCase):
    def test_unidentified_windows_excluded(self):
        row = dict(ts=100, layer=summarize.LAYER, layers=1, width=5120, height=2880,
                   frames=60, mean_ms=1000/60)
        self.assertTrue(summarize.valid_window(row))
        for change in (dict(layer=''), dict(layers=2), dict(width=None), dict(frames=0),
                       dict(mean_ms=float('nan')), dict(ts=None)):
            self.assertFalse(summarize.valid_window(dict(row, **change)))

    def test_csv_legacy_and_global(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'data.ndjson'
            out=Path(tmp)/'data.csv'
            row=dict(ts=100, pid=12, layer=summarize.LAYER, layers=1, width=100, height=50,
                     frames=60, mean_ms=1000/60)
            path.write_text('\n'.join(json.dumps(data) for data in [
                row, dict(row, ts=101, region='global'),dict(row, ts=102, layers=2)]))
            summarize.convert(path,out)
            samples=summarize.read(out)
            self.assertEqual([s['region'] for s in samples],['cn','global'])
            case=dict(pid='12',width='100',height='50',label='test',
                      begin='1970-01-01T00:01:39+00:00',end='1970-01-01T00:01:43+00:00')
            with self.assertRaisesRegex(ValueError,'mixed'):
                summarize.select(samples,case)
            self.assertEqual(summarize.stats(samples[:1])['weighted'],60.0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
