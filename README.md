# rustscan-snap

[![rustscan](https://snapcraft.io/rustscan/badge.svg)](https://snapcraft.io/rustscan)
[![rustscan](https://snapcraft.io/rustscan/trending.svg?name=0)](https://snapcraft.io/rustscan)

## RustScan

The Modern Port Scanner. Fast, smart, effective.

This snap is a community-maintained unofficial build of [RustScan](https://github.com/RustScan/RustScan).

[![Get it from the Snap Store](https://snapcraft.io/static/images/badges/en/snap-store-black.svg)](https://snapcraft.io/rustscan)

## Install

Install on any [supported Linux](https://snapcraft.io/docs/installing-snapd) distribution:

```
snap install rustscan
```

## Development edge source

This recipe builds core24 from commit
`937903340aa6266abb26e93ea3241026b3fd8150`, the development source already on
edge, with version `2.4.1-217-g9379033`. Both snap metadata and the embedded CLI
version retain that identity. The full upstream commit is recorded inside the
snap at `usr/share/rustscan/source-commit`.

The older release recipe at packaging commit
`b2456808a57ea9b8e767311be72f3625c5bee86c` builds upstream tag `2.4.1`.
It must not replace the newer development edge artifact. Future development or
release source changes require explicit review of the source pin and version.
This change adds no channel routing; stable promotion remains manual.

## Validation

CI builds with LXD, runs the official snap review, installs the strict snap,
and runs `python3 scripts/smoke-test.py`. The test checks metadata, source receipt,
exact CLI version and help, then scans one listening and one bound but closed
port twice. Every target is test-owned and on `127.0.0.1`; `--no-config` and
`--scripts none` prevent user configuration or external scan scripts from
changing the target. Evidence is retained alongside the snap.

Both installed validation and native rehearsal require Python 3 and PyYAML:
on Ubuntu, install `python3-yaml` with `sudo apt-get install python3-yaml`.
Both modes read the recipe's expected CLI version; installed mode additionally
checks the installed snap metadata and source receipt.

`python3 scripts/smoke-test.py --binary /path/to/rustscan` is a native rehearsal
only. Installed runtime CI covers amd64.
