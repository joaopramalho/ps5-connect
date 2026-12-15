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

- Cloud discovery, inventory and launch from rest: verified by project owner on a PS5 Pro from an offsite VPS.
- Real authentication and GTA V launch: owner reported success.
- Wake from rest via launch: owner verified once; independent wake remains unverified.
- Independent wake, standby and controller input: research only; see docs/research.md.
- Home Assistant HTTP service and Docker deployment: next milestone after live CLI validation.

No credentials are included in this repository.

## v0.2 CLI

```sh
python -m ps5_connect login
python -m ps5_connect games --console YOUR_DUID --details
python -m ps5_connect launch --console YOUR_DUID --title YOUR_TITLE_ID
python -m ps5_connect logout
```
Login validates the token then saves it locally in a mode-0600 file under ~/.config/ps5-connect (or XDG_CONFIG_HOME). This is plaintext protected by OS permissions, not encryption. Logout removes the local file, not the Sony session. Titles never played may have missing metadata. Launch reports selection, submission and confirmation durations separately; these do not measure when video actually appears on the TV.
