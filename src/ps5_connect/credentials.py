"""Explicit opt-in local credential persistence for Linux."""
import os
import stat
import tempfile
from pathlib import Path


def token_path():
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "ps5-connect" / "npsso"


def load_token():
    path = token_path()
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd) as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("Credential file must be owned by you and private")
        return file.read(4096).strip() or None


def save_token(token):
    path = token_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as file:
            file.write(token.strip())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def forget_token():
    token_path().unlink(missing_ok=True)
