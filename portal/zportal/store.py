"""Small JSON files on disk, safe to use from several processes at once."""
import contextlib
import fcntl
import json
import os
from datetime import datetime
from pathlib import Path

from . import config


def now() -> datetime:
    return datetime.now(config.TZ)


def parse_dt(text: str) -> datetime:
    """ISO time written by now(); naive values are taken as the portal's time zone."""
    d = datetime.fromisoformat(text)
    return d if d.tzinfo else d.replace(tzinfo=config.TZ)


def read_json(path: Path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path: Path, data) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


@contextlib.contextmanager
def locked(name: str):
    """An exclusive lock shared by every gunicorn worker."""
    with open(config.DATA / f".{name}.lock", "a") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)


def update_json(path: Path, default, fn):
    """Read, change with fn(data) and write back, under a lock. Returns fn's result."""
    with locked(Path(path).stem):
        data = read_json(path, default)
        result = fn(data)
        write_json(path, data)
        return result
