"""Account-level PSN activity, never a definitive hardware power state."""
import time


def parse_presence(data):
    basic = data.get("basicPresence") or {}
    primary = basic.get("primaryPlatformInfo") or {}
    platform = primary.get("platform")
    online = primary.get("onlineStatus")
    games = []
    for row in basic.get("gameTitleInfoList") or []:
        if isinstance(row, dict):
            games.append({"title_id": row.get("npTitleId"), "name": row.get("titleName"),
                          "platform": row.get("launchPlatform"), "image": row.get("npTitleIconUrl")})
    return {"source": "psn_account_presence", "online_status": online,
            "platform": platform, "availability": basic.get("availability"),
            "ps5_activity_reported": online == "online" and platform == "PS5",
            "power_state": "unknown", "games": games}


class PresenceReader:
    def __init__(self, account, ttl=15):
        self.account = account
        self.ttl = ttl
        self.user = None
        self.cached = None

    def get(self):
        if self.cached and time.monotonic() < self.cached[0]:
            return self.cached[1]
        if self.user is None:
            self.user = self.account.user(online_id="me")
        result = parse_presence(self.user.get_presence())
        self.cached = (time.monotonic() + self.ttl, result)
        return result
