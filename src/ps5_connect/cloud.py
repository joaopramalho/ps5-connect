"""Cloud navigation protocol adapter; see docs/research.md for provenance."""
import re
import time

BASE = "https://web.np.playstation.com/api/cloudAssistedNavigation/v2/users/me/"


class CloudError(RuntimeError):
    pass


def title_id(value: str) -> str:
    normalized = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{4}[0-9]{5}(?:_00)?", normalized):
        raise ValueError("Invalid title ID")
    return normalized.removesuffix("_00")


class CloudClient:
    def __init__(self, transport, cache_ttl=0):
        self.transport = transport
        self.cache_ttl = cache_ttl
        self._cache = {}

    def request(self, method, path, **kwargs):
        response = getattr(self.transport, method)(
            url=BASE + path, headers={"Accept": "application/json",
            "User-Agent": "RpNetHttpUtilImpl"}, allow_redirects=False,
            timeout=kwargs.pop("timeout", 10), **kwargs)
        if not 200 <= response.status_code < 300:
            raise CloudError(f"Cloud request failed: HTTP {response.status_code}")
        try:
            data = response.json()
        except ValueError as exc:
            raise CloudError("Invalid cloud response") from exc
        if not isinstance(data, dict):
            raise CloudError("Expected a JSON object")
        return data

    def consoles(self, inventory=False):
        cached = self._cache.get(inventory)
        if cached and time.monotonic() < cached[0]:
            return cached[1]
        found = {}
        for offset in range(0, 100, 10):
            data = self.request("get", "clients", params={
                "platform": "PS5", "includeFields": "device,systemData" if inventory else "device",
                "limit": 10, "offset": offset})
            rows = data.get("clients")
            if not isinstance(rows, list):
                raise CloudError("Missing console list")
            for row in rows:
                if isinstance(row, dict) and isinstance(row.get("duid"), str):
                    if str(row.get("platform", "PS5")).upper() in {"PS5", "PROSPERO"}:
                        found[row["duid"]] = row
            if len(rows) < 10:
                break
        rows = list(found.values())
        if self.cache_ttl:
            self._cache[inventory] = (time.monotonic() + self.cache_ttl, rows)
        return rows

    def select(self, duid, inventory=False):
        matches = [c for c in self.consoles(inventory) if c["duid"] == duid]
        if len(matches) != 1:
            raise CloudError("Console not found; use an explicit console ID")
        return matches[0]

    def games(self, duid):
        console = self.select(duid, True)
        rows = ((console.get("systemData") or {}).get("installedTitles") or {}).get("titles")
        if not isinstance(rows, list):
            raise CloudError("Installed title inventory unavailable")
        titles = set()
        for row in rows:
            try:
                titles.add(title_id(row["npTitleId"]))
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
        return sorted(titles)

    def launch(self, duid, game, timeout=30, on_submitted=None):
        if not 0 < timeout <= 180:
            raise ValueError("Timeout must be between 0 and 180 seconds")
        started = time.monotonic()
        game = title_id(game)
        self.select(duid)
        selected = time.monotonic()
        result = self.request("post", "commands", json={"commandDetail": {
            "platform": "PS5", "duid": duid, "commandType": "launchTitle",
            "parameters": {"titleIds": [game]}}})
        command_id = result.get("commandId")
        if not isinstance(command_id, str) or not command_id:
            raise CloudError("No command ID returned; do not blindly retry")
        submitted = time.monotonic()
        if on_submitted:
            on_submitted(command_id)
        end = submitted + timeout
        while time.monotonic() < end:
            data = self.request("get", "commands", params={
                "platform": "PS5", "commandIds": command_id,
                "includeFields": "actions,commandDetail",
                "commandStatus": "executing,completed"},
                timeout=min(5, max(.1, end-time.monotonic())))
            rows = data.get("commands")
            if not isinstance(rows, list):
                rows = [data.get("command") or data]
            for row in rows:
                if not isinstance(row, dict) or row.get("commandId") != command_id:
                    continue
                status = str(row.get("commandStatus", "")).lower()
                result = str(row.get("commandResult", "")).lower()
                failures = {"failed", "failure", "error", "rejected", "cancelled", "canceled"}
                if status in failures or result in failures:
                    raise CloudError("Console rejected launch")
                if status == "completed":
                    return {"command_id": command_id, "status": "completed",
                            "selection_seconds": round(selected-started, 2),
                            "submission_seconds": round(submitted-selected, 2),
                            "confirmation_seconds": round(time.monotonic()-submitted, 2)}
            time.sleep(min(1, max(0, end-time.monotonic())))
        raise CloudError("Launch confirmation timed out; actual console state unknown")
