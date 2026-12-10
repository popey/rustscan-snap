"""Ensure Python optimization cannot turn incorrect scan results into acceptance."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validation import validate_metadata


class ValidationTests(unittest.TestCase):
    def test_missing_yaml_has_actionable_error_and_help_still_works(self):
        harness = Path(__file__).with_name('smoke-test.py').resolve()
        # -S removes site packages without changing the host installation.
        p = subprocess.run([sys.executable, '-S', str(harness), '--binary', '/unused'],
                           text=True, capture_output=True, timeout=10)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('PyYAML is required in both modes', p.stderr)
        self.assertIn('python3-yaml', p.stderr)
        help_result = subprocess.run([sys.executable, '-S', str(harness), '--help'],
                                     text=True, capture_output=True, timeout=10)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn('--binary', help_result.stdout)

    def test_grade_mismatch_is_rejected(self):
        recipe = dict(name='rustscan', version='2.4.1-217-g9379033',
                      base='core24', confinement='strict', grade='stable')
        with self.assertRaisesRegex(RuntimeError, 'grade'):
            validate_metadata(dict(recipe, grade='devel'), recipe)

    def test_optimized_harness_rejects_closed_port_reported_as_open(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'snap').mkdir()
            (root / 'snap/snapcraft.yaml').write_bytes((repo / 'snap/snapcraft.yaml').read_bytes())
            binary = root / 'fake-rustscan'
            binary.write_text('''#!/usr/bin/env python3
import sys
if '--version' in sys.argv:
    print('rustscan 2.4.1-217-g9379033')
elif '--help' in sys.argv:
    print('--no-config --scripts --greppable')
else:
    closed = sys.argv[sys.argv.index('--ports') + 1].split(',')[1]
    print('127.0.0.1 -> [' + closed + ']')
''')
            binary.chmod(0o755)
            p = subprocess.run([sys.executable, '-O', str(repo / 'scripts/smoke-test.py'), '--binary', str(binary)],
                               cwd=root, env=dict(os.environ, HOME=tmp, PYTHONOPTIMIZE='1'),
                               text=True, capture_output=True, timeout=30)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('RuntimeError', p.stderr)
            report = json.loads((root / 'test-results/result.json').read_text())
            self.assertFalse(report['passed'])
            self.assertEqual([check['name'] for check in report['checks']], ['version', 'help', 'loopback-0'])


if __name__ == '__main__':
    unittest.main()
