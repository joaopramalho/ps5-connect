from unittest.mock import Mock
from ps5_connect.presence import parse_presence, PresenceReader


def test_ps5_activity():
    result = parse_presence({"basicPresence": {"primaryPlatformInfo": {"platform": "PS5", "onlineStatus": "online"},
        "gameTitleInfoList": [{"npTitleId": "PPSA12345_00", "titleName": "Example"}]}})
    assert result["ps5_activity_reported"]
    assert result["games"][0]["name"] == "Example"
    assert result["power_state"] == "unknown"


def test_offline_is_not_power_off():
    assert parse_presence({"basicPresence": {"primaryPlatformInfo": {"onlineStatus": "offline"}}})["power_state"] == "unknown"


def test_cache():
    account = Mock()
    account.user.return_value.get_presence.return_value = {}
    reader = PresenceReader(account)
    assert reader.get() == reader.get()
    account.user.return_value.get_presence.assert_called_once()
