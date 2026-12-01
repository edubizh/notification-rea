# workspace/ (private, never committed)

This folder holds raw artifacts:
- APK split sets and the jadx output tree (`android/<version>/`)
- rea evidence bundles (`rea-bundles/`)
- HAR captures (`traffic/`; use only the `.sanitized.har` files with agents)
- notification dumps (`notif-dumps/`)
- screenshots
- clock-run dumps (`longitudinal/clock-runs/`)
- test-account details (`accounts/`)
- downloaded public datasets (`datasets/`)

Everything here except this README is gitignored. `nrea guard` blocks it even if someone forces it into the index.
