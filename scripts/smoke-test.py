#!/usr/bin/env python3
"""Check identity and scan only ports owned by this test on loopback."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
from validation import require, validate_metadata

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--binary', type=Path, help='Native rehearsal only')
args = parser.parse_args()
try:
    import yaml
except ImportError:
    raise SystemExit('PyYAML is required in both modes to read the recipe; on Ubuntu install python3-yaml.')
recipe = yaml.safe_load(Path('snap/snapcraft.yaml').read_text())
expected = recipe['version']
command = [str(args.binary.resolve())] if args.binary else ['snap', 'run', 'rustscan']
artifacts = Path('test-results')
artifacts.mkdir(exist_ok=True)
report = {'passed': False, 'runner': 'native rehearsal' if args.binary else 'strict installed snap', 'checks': []}


def run(label, flags):
    p = subprocess.run(command + flags, text=True, capture_output=True, timeout=30,
                       env=dict(os.environ, NO_COLOR='1'))
    (artifacts / f'{label}.stdout').write_text(p.stdout)
    (artifacts / f'{label}.stderr').write_text(p.stderr)
    report['checks'].append({'name': label, 'exit': p.returncode})
    require(p.returncode == 0, (label, p.returncode, p.stderr))
    return p.stdout


try:
    if not args.binary:
        root = Path('/snap/rustscan/current')
        meta = yaml.safe_load((root / 'meta/snap.yaml').read_text())
        validate_metadata(meta, recipe)
        source = (root / 'usr/share/rustscan/source-commit').read_text().strip()
        require(source == recipe['parts']['rustscan']['source-commit'], "Validation failed: source == recipe['parts']['rustscan']['source-commit']")
        report.update(source_commit=source, binary_sha256=hashlib.sha256((root / 'bin/rustscan').read_bytes()).hexdigest())
    version = run('version', ['--version']).strip()
    require(version.lower() == 'rustscan ' + expected, version)
    report['version'] = expected
    help_text = run('help', ['--help'])
    require(all(flag in help_text for flag in ('--no-config', '--scripts', '--greppable')), "Validation failed: all(flag in help_text for flag in ('--no-config', '--scripts', '--greppable'))")
    # Keep both sockets bound so another process cannot claim the closed port.
    # Each repeat gets its own pair; no scan target comes from user config.
    for attempt in range(2):
        with socket.socket() as opened, socket.socket() as closed:
            opened.bind(('127.0.0.1', 0))
            opened.listen(8)
            closed.bind(('127.0.0.1', 0))
            open_port, closed_port = opened.getsockname()[1], closed.getsockname()[1]
            flags = ['--no-config', '--greppable', '--scripts', 'none',
                     '--batch-size', '2', '--timeout', '1000',
                     '--addresses', '127.0.0.1', '--ports', f'{open_port},{closed_port}']
            output = run(f'loopback-{attempt}', flags)
            matches = re.findall(r'127\.0\.0\.1\s*->\s*\[([0-9,\s]*)\]', output)
            require(len(matches) == 1, output)
            detected = {int(port.strip()) for port in matches[0].split(',') if port.strip()}
            require(detected == {open_port}, (detected, open_port, closed_port, output))
            report['checks'][-1].update(open_port=open_port, closed_port=closed_port, detected=sorted(detected))
    report['passed'] = True
finally:
    (artifacts / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('Native version and repeated open/closed loopback port checks passed' if args.binary
      else 'Installed identity and repeated open/closed loopback port checks passed')
