"""Opt-in Remote Play experiment, isolated from the production cloud service.

Requires the optional native chiaki-lib package. Run from a terminal, with an
external timeout. A session may interrupt local play and will wake the console.
No credentials are saved or printed by this script.
"""
import argparse
import getpass
import sys
import time


def run(action):
    from chiaki_lib import Backend, ChiakiPySession, ChiakiPySessionConnectInfo, Settings, Target
    from chiaki_py.psn.auth import login_url, account_from_redirect, fresh_access_token, missing_scopes
    print("Open this URL in your browser and sign in to your own account:", flush=True)
    print(login_url(), flush=True)
    account = account_from_redirect(getpass.getpass("Paste the final redirect URL (hidden): "))
    if missing_scopes(account):
        raise RuntimeError("Remote Play scopes missing")
    token = fresh_access_token(account)
    devices = [d for d in Backend.list_psn_devices(token) if d.remoteplay_enabled]
    if not devices:
        raise RuntimeError("No Remote Play enabled PS5 found")
    for index, device in enumerate(devices):
        print(f"{index}: {device.name}")
    index = int(input("Select console number: "))
    if not 0 <= index < len(devices):
        raise ValueError("Invalid console selection")
    device = devices[index]
    if input(f"Type {action} to confirm action on {device.name}: ") != action:
        raise ValueError("Cancelled")
    settings = Settings()
    settings.set_psn_auth_token(token)
    settings.set_psn_account_id(account.user_rpid)
    info = ChiakiPySessionConnectInfo(settings=settings, target=Target.PS5_1,
        host="", nickname="", regist_key="", morning="", initial_login_pin="",
        duid=device.duid, auto_regist=False, fullscreen=False, zoom=False, stretch=False)
    session = ChiakiPySession(info)
    try:
        session.connect_psn_connection(device.duid, True)
        session.start()
        deadline = time.monotonic() + 60
        while not session.is_connected():
            if time.monotonic() >= deadline:
                raise TimeoutError("Remote Play connection not confirmed")
            time.sleep(.25)
        print("Remote Play connected; console awake", flush=True)
        if action == "standby":
            session.go_to_bed()
            time.sleep(3)
            print("Rest mode requested; verify the console physically", flush=True)
    finally:
        session.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["wake", "standby"])
    args = parser.parse_args()
    try:
        run(args.action)
    except Exception as exc:
        print(f"Remote Play experiment failed ({type(exc).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
