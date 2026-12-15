import argparse
import getpass
import json
import os
import sys

from .cloud import CloudClient, CloudError


def main():
    parser = argparse.ArgumentParser(description="PS5 cloud control prototype")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("consoles")
    games = sub.add_parser("games")
    games.add_argument("--console", required=True)
    launch = sub.add_parser("launch")
    launch.add_argument("--console", required=True)
    launch.add_argument("--title", required=True)
    args = parser.parse_args()
    token = os.environ.get("PSN_NPSSO") or getpass.getpass("PSN NPSSO: ")
    if not token.strip():
        parser.error("NPSSO required")
    try:
        from psnawp_api import PSNAWP
        account = PSNAWP(token)
        client = CloudClient(account.authenticator)
        if args.command == "consoles":
            result = [{"duid": row["duid"], "name": (row.get("device") or {}).get("name")}
                      for row in client.consoles()]
        elif args.command == "games":
            result = client.games(args.console)
        else:
            result = client.launch(args.console, args.title)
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
