# PS5 Connect

Experimental cloud-first PS5 controller for Home Assistant installations hosted outside the home network. Python 3.12+. No jailbreak or VPN required for the cloud discovery and launch path, subject to live verification.

## Quick start

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
pytest
python -m ps5_connect consoles
python -m ps5_connect games --console YOUR_DUID
python -m ps5_connect launch --console YOUR_DUID --title YOUR_TITLE_ID
```

The CLI prompts privately for your own PSN NPSSO token if PSN_NPSSO is not set. Obtain it through the authenticated Sony session as described in the [PSNAWP documentation](https://github.com/isFakeAccount/psnawp). Never share or commit it. Console identifiers should also be kept private. Launch is an explicit action; discovery and inventory are read-only. The API is unofficial and may change.

## Status

- Cloud console discovery, inventory and launch command polling: implemented; mocked tests provided.
- Real PSN authentication and launch: not yet validated on hardware.
- Wake from rest via launch: hypothesis to test, not a guaranteed feature.
- Independent wake, standby and controller input: research only; see docs/research.md.
- Home Assistant HTTP service and Docker deployment: next milestone after live CLI validation.

No credentials are included in this repository.
