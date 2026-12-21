import configparser
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cf-uploader'))
import errors
import seeder


class SeederTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dump = Path(directory.name) / 'dnsseed.dump'
        self.template = (ROOT / 'settings.conf.template').read_text()
        config = configparser.RawConfigParser()
        config.read_string('[general]\n' + self.template)
        self.settings = dict(config['general'], cf_seed_dump=str(self.dump))

    def row(self, n=1, version='23.1.1', protocol=70243, height=191240, age=0,
            good=1, port=8192, services=1):
        return (f'192.0.2.{n}:{port} {good} {int(time.time()) - age} 98% 98% 98% 98% 98% '
                f'{height} {services:08x} {protocol} "/DeFCoN:{version}/"\n')

    def write(self, *rows, reference=191240):
        header = '# address good ... version'
        if reference is not None:
            header += f' reference_height={reference}'
        self.dump.write_text(header + '\n' + ''.join(rows))

    def candidates(self):
        return seeder.seed_candidates_from_config(self.settings)

    def test_numeric_version_and_comments(self):
        self.write(self.row(1, '23.1.0'), self.row(2, '23.0.99'), self.row(3),
                   self.row(4, '23.1.1(my node; mainnet)'), self.row(5, '23.1.10'),
                   self.row(6, '23.2.0'), self.row(7, '24.0.0', protocol=70244))
        self.assertEqual(self.candidates(), [f'192.0.2.{n}' for n in range(3, 8)])

    def test_missing_and_malformed_versions(self):
        self.write(self.row().replace('DeFCoN', 'Other'), self.row(2, '23.1.0(23.1.1)'),
                   self.row(3, '23.1'), self.row(4, '23.1.1-rc1'), self.row(5, '23.1.2147483648'),
                   self.row(6).split('"')[0] + '\n', self.row(7), 'bad row\n')
        self.assertEqual(self.candidates(), ['192.0.2.7'])

    def test_stale_dump_cannot_bypass_protocol_or_service_checks(self):
        self.settings['publish_min_proto_version'] = '70242'
        self.write(self.row(protocol=70242), self.row(2, good=0), self.row(3, port=8193),
                   self.row(4, services=0), self.row(5, age=10801), self.row(6))
        self.assertEqual(self.candidates(), ['192.0.2.6'])
        self.settings['publish_min_proto_version'] = '70244'
        with self.assertRaises(errors.SeedsNotFound):
            self.candidates()

    def test_reference_wins_over_highest_peer_and_respects_activation(self):
        self.write(self.row(height=191231), self.row(2, height=191232), self.row(3, height=191242),
                   self.row(4, height=191243), self.row(5, height=300000), reference=191236)
        self.assertEqual(self.candidates(), ['192.0.2.2', '192.0.2.3'])
        self.write(self.row(height=191233), self.row(2, height=191234))
        self.assertEqual(self.candidates(), ['192.0.2.2'])

    def test_cloudflare_replaces_only_the_withdrawn_client(self):
        self.write(self.row(1, '23.1.0'), self.row(2), self.row(3, '23.1.2'))
        with patch.object(seeder.config, 'read_local_config', return_value=self.settings), \
                patch.object(seeder.cf.CloudflareSeeder, 'from_configuration') as connect:
            cloudflare = connect.return_value
            cloudflare.get_seeds.return_value = ['192.0.2.1', '192.0.2.2']
            seeder.main()
            cloudflare.delete_seeds.assert_called_once_with(['192.0.2.1'])
            cloudflare.set_seeds.assert_called_once_with(['192.0.2.3'])

    def test_no_cloudflare_calls_without_usable_data(self):
        with patch.object(seeder.config, 'read_local_config', return_value=self.settings), \
                patch.object(seeder.cf.CloudflareSeeder, 'from_configuration') as connect, \
                self.assertLogs('seeder', level='ERROR'):
            for reference in (None, -1, 191231, 'invalid', 191240):
                self.write(self.row(version='23.1.0' if reference == 191240 else '23.1.1'),
                           reference=reference)
                with self.assertRaises(SystemExit) as result:
                    seeder.main()
                self.assertEqual(result.exception.code, 1)
            connect.assert_not_called()

    def test_no_explorer_uses_relative_window(self):
        self.settings['explorer_url'] = '""'
        self.write(self.row(height=191232), self.row(2, height=191240), reference=None)
        self.assertEqual(self.candidates(), ['192.0.2.2'])

    def test_template_and_invalid_settings(self):
        def launch(text):
            (self.dump.parent / 'settings.conf').write_text(text)
            return subprocess.run([str(ROOT / 'dnsseed'), '--help'], cwd=str(self.dump.parent),
                                  capture_output=True, timeout=5)

        self.assertEqual(launch(self.template).returncode, 0)
        for key, value in [('min_client_version', '"23.1"'), ('min_block_height', '"-1"'),
                           ('max_blocks_behind', '-1')]:
            original = self.settings[key]
            result = launch(self.template.replace(f'{key}={original}', f'{key}={value}'))
            self.assertEqual(result.returncode, 1)
            self.assertIn(key, result.stderr.decode())
            with patch.dict(self.settings, {key: value}), self.assertRaises(ValueError):
                self.candidates()
