"""Run the actual recipe transformation under -O with valid and invalid inputs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import yaml

VERSION = '2.4.1-217-g9379033'
MANIFEST = '[package]\nname = "rustscan"\nversion = "2.4.1"\n\n[dependencies]\nother = "2.4.1"\n'
LOCK = '[[package]]\nname = "other"\nversion = "2.4.1"\n\n[[package]]\nname = "rustscan"\nversion = "2.4.1"\n'


class RecipeVersionTests(unittest.TestCase):
    def run_recipe(self, version, manifest, lock):
        repo = Path(__file__).resolve().parents[1]
        recipe = yaml.safe_load((repo / 'snap/snapcraft.yaml').read_text())
        script = recipe['parts']['rustscan']['override-pull'].split("python3 - <<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'Cargo.toml').write_text(manifest)
            (root / 'Cargo.lock').write_text(lock)
            craftctl = root / 'craftctl'
            craftctl.write_text('#!/bin/sh\nprintf "%s\\n" "$TEST_RECIPE_VERSION"\n')
            craftctl.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ['PATH'],
                       TEST_RECIPE_VERSION=version, PYTHONOPTIMIZE='1')
            p = subprocess.run([sys.executable, '-O', '-c', script], cwd=root,
                               env=env, text=True, capture_output=True, timeout=10)
            return p, (root / 'Cargo.toml').read_text(), (root / 'Cargo.lock').read_text()

    def test_valid_development_version_changes_only_root_package(self):
        p, manifest, lock = self.run_recipe(VERSION, MANIFEST, LOCK)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(manifest, MANIFEST.replace('version = "2.4.1"', f'version = "{VERSION}"'))
        self.assertEqual(lock, LOCK.replace('name = "rustscan"\nversion = "2.4.1"', f'name = "rustscan"\nversion = "{VERSION}"'))

    def test_invalid_input_never_rewrites_either_file_under_optimization(self):
        for version, manifest, lock, error in (
            ('2.4.1', MANIFEST, LOCK, 'unexpected development version'),
            (VERSION, MANIFEST.replace('[package]', '[other]'), LOCK, 'missing Cargo package section'),
            (VERSION, MANIFEST.replace('version = "2.4.1"', 'version = "2.4.1"\nversion = "2.4.1"'), LOCK, 'ambiguous Cargo package version'),
            (VERSION, MANIFEST, LOCK.replace('name = "rustscan"', 'name = "wrong"'), 'ambiguous Cargo lock package version'),
            (VERSION, MANIFEST, LOCK + '\n[[package]]\nname = "rustscan"\nversion = "2.4.1"\n', 'ambiguous Cargo lock package version'),
        ):
            with self.subTest(error=error, version=version, lock=lock):
                p, after_manifest, after_lock = self.run_recipe(version, manifest, lock)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn(error, p.stderr)
                self.assertEqual(after_manifest, manifest)
                self.assertEqual(after_lock, lock)


if __name__ == '__main__':
    unittest.main()
