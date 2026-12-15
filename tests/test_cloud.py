from unittest.mock import Mock
import pytest

from ps5_connect.cloud import CloudClient, CloudError, title_id


def response(data, status=200):
    r = Mock(status_code=status)
    r.json.return_value = data
    return r


def test_title_validation():
    assert title_id(" ppsa12345_00 ") == "PPSA12345"
    with pytest.raises(ValueError):
        title_id("not a title")


def test_inventory():
    transport = Mock()
    transport.get.return_value = response({"clients": [{"duid": "console", "systemData": {
        "installedTitles": {"titles": [{"npTitleId": "PPSA12345"}, {"npTitleId": "bad"}]}}}]})
    assert CloudClient(transport).games("console") == ["PPSA12345"]


def test_launch():
    transport = Mock()
    transport.get.side_effect = [
        response({"clients": [{"duid": "console"}]}),
        response({"commands": [{"commandId": "cmd", "commandStatus": "completed"}]})]
    transport.post.return_value = response({"commandId": "cmd"})
    assert CloudClient(transport).launch("console", "PPSA12345")["status"] == "completed"
    assert transport.post.call_count == 1


def test_no_wrong_console():
    transport = Mock()
    transport.get.return_value = response({"clients": [{"duid": "other"}]})
    with pytest.raises(CloudError):
        CloudClient(transport).launch("console", "PPSA12345")
    transport.post.assert_not_called()


def test_auth_failure():
    transport = Mock()
    transport.get.return_value = response({}, 401)
    with pytest.raises(CloudError, match="401"):
        CloudClient(transport).consoles()
