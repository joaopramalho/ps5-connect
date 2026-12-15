from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from ps5_connect.metadata import enrich
from ps5_connect.credentials import load_token, save_token, forget_token, token_path


def test_metadata():
    user = Mock()
    user.title_stats.return_value = [SimpleNamespace(title_id="PPSA12345_00", name="Example", image_url=None)]
    rows = enrich(["PPSA12345", "PPSA12346"], user)
    assert rows[0]["name"] == "Example"
    assert rows[1]["name"] is None


def test_metadata_failure():
    user = Mock()
    user.title_stats.side_effect = RuntimeError()
    assert enrich(["PPSA12345"], user)[0]["title_id"] == "PPSA12345"


def test_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert load_token() is None
    save_token("example")
    assert load_token() == "example"
    assert token_path().stat().st_mode & 0o777 == 0o600
    forget_token()
    assert load_token() is None


def test_insecure_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    save_token("example")
    token_path().chmod(0o644)
    with pytest.raises(PermissionError):
        load_token()
