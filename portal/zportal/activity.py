"""The "recent activity" feed: joins, leaves, backups, restarts, changes."""
from . import config, store

FILE = config.DATA / "activity.json"
COLORS = {"join": "green", "leave": "grey", "backup": "blue", "restart": "amber", "option": "amber",
          "mod": "amber", "kick": "amber", "ban": "red", "message": "green", "server": "blue", "error": "red"}


def add(category: str, text_key: str, **params) -> None:
    item = {"ts": store.now().isoformat(timespec="seconds"), "kind": category, "key": text_key, "params": params}

    def push(data):
        data.insert(0, item)
        del data[200:]
    store.update_json(FILE, [], push)


def recent(n: int = 8) -> list:
    return store.read_json(FILE, [])[:n]
