import argparse
import getpass
import json
import os
import sys
import time

from .credentials import load_token, save_token, forget_token
from .metadata import enrich
from .presence import PresenceReader

from .cloud import CloudClient, CloudError


def main():
    parser = argparse.ArgumentParser(description="PS5 cloud control prototype")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("consoles")
    sub.add_parser("login")
    sub.add_parser("logout")
    sub.add_parser("presence")
    games = sub.add_parser("games")
    games.add_argument("--console", required=True)
    games.add_argument("--details", action="store_true")
    launch = sub.add_parser("launch")
    launch.add_argument("--console", required=True)
    launch.add_argument("--title", required=True)
    launch.add_argument("--timeout", type=float, default=60)
    args = parser.parse_args()
    if args.command == "logout":
        forget_token()
        return 0
    started = time.monotonic()
    token = (getpass.getpass("PSN NPSSO: ") if args.command == "login" else
             os.environ.get("PSN_NPSSO") or load_token() or getpass.getpass("PSN NPSSO: "))
    if not token.strip():
        parser.error("NPSSO required")
    try:
        from psnawp_api import PSNAWP
        account = PSNAWP(token)
        client = CloudClient(account.authenticator)
        if args.command == "login":
            client.consoles()
            save_token(token)
            result = {"authenticated": True, "saved": True}
        elif args.command == "presence":
            result = PresenceReader(account).get()
        elif args.command == "consoles":
            result = [{"duid": row["duid"], "name": (row.get("device") or {}).get("name")}
                      for row in client.consoles()]
        elif args.command == "games":
            result = client.games(args.console)
            if args.details:
                result = enrich(result, account.me())
        else:
            result = client.launch(args.console, args.title, timeout=args.timeout)
            result["total_seconds"] = round(time.monotonic() - started, 2)
        print(json.dumps(result, indent=2))
        return 0
    except (CloudError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Request failed ({type(exc).__name__}); check credentials and dependency compatibility.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
