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
- Private HTTP service implemented in v0.3; Docker and HA integration remain planned.

No credentials are included in this repository.

## v0.2 CLI

```sh
python -m ps5_connect login
python -m ps5_connect games --console YOUR_DUID --details
python -m ps5_connect launch --console YOUR_DUID --title YOUR_TITLE_ID
python -m ps5_connect logout
```
Login validates the token then saves it locally in a mode-0600 file under ~/.config/ps5-connect (or XDG_CONFIG_HOME). This is plaintext protected by OS permissions, not encryption. Logout removes the local file, not the Sony session. Titles never played may have missing metadata. Launch reports selection, submission and confirmation durations separately; these do not measure when video actually appears on the TV.

## v0.3 persistent HTTP service

Install with `pip install -e '.[test,server]'` and run `pytest`. Start locally:

```sh
export PS5_CONNECT_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn ps5_connect.api:create_app --factory --host 127.0.0.1 --port 8765
```
Use a separate terminal with the same API key. Never publish the key or expose this HTTP service to the internet. Loopback only by default in the example. One worker only. The server uses the saved NPSSO and reuses one PSN session; the console and inventory caches expire after 300 seconds. Health checks only process health, not console connectivity. Commands are queued in memory, lost on restart, and never automatically retried. HTTP 202 means queued, not accepted by Sony. Poll GET /operations/{operation_id} for submitted/completed/unknown. A completed cloud command does not measure when the game appears on screen. Reads and launches share a bounded serialized worker; reads can wait behind launches. Independent wake and standby remain unimplemented.

Endpoints (all require Authorization: Bearer API_KEY): GET /health, GET /consoles, GET /consoles/{duid}/games, POST /launch with JSON duid and title_id, GET /operations/{operation_id}.

## v0.4 presence and experimental power

`python -m ps5_connect presence` or authenticated GET /presence reports account-level online status and reported games; physical power state remains unknown. Cache TTL 15 seconds. It is not a per-console sensor.

The optional Remote Play experiment is separate from the server. See [power research](docs/power.md). No production power endpoints until hardware validation.
