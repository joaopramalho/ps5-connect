# Protocol research and validation plan

## Cloud path
[uc-intg-psn cloud.py](https://github.com/JackJPowell/uc-intg-psn/blob/main/intg-psn/cloud.py) documents the cloud-assisted navigation v2 clients and commands endpoints. It uses a refresh-aware PSNAWP authenticator, explicitly selects a DUID, submits launchTitle and polls the returned command ID. It distinguishes unavailable inventory from an empty list. This prototype independently implements the request shapes; upstream is credited (MPL-2.0). Verify dependency API compatibility before deploying. No assumption that completed implies the physical game is visible.

## Power and connection
[PS5 Control UC daemon](https://github.com/sbr-labs/ps5-control-uc/blob/main/daemon/daemon.py) uses pyremoteplay RPDevice with a local console IP and registered profile. Wake sends a local wake request then waits for startup; standby needs an established Remote Play session. This is not directly reachable from an offsite VPS.
[Chiaki-ng](https://github.com/chiaki-ng/chiaki-ng) implements internet Remote Play in native code, including remote session negotiation. Evaluate Python bindings and licensing before adoption. Do not expose console ports or assume NAT traversal works.

## Hardware acceptance
1. Enable Remote Play and network wake in PS5 settings.
2. Test PlayStation App launch from cellular while console rests.
3. Run CLI consoles and games from VPS; verify target and title.
4. Run launch while console is on, then separately in rest mode. Observe actual TV/console and record command status and latency.
5. If rest launch fails, investigate remote wake independently; do not repeatedly submit commands.
6. Only after success build a private authenticated HA bridge, with bounded timeouts and no credentials in logs.

No live tests have been performed.
