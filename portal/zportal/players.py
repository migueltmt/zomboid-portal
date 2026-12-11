"""Who is online and for how long.

The game only tells us *who* is connected, so the portal checks the list every
PLAYERS_POLL_SECONDS and writes down when each player joins and leaves.
"""
import sqlite3
from datetime import datetime

from . import activity, config, server, store

FILE = config.DATA / "players.json"
EMPTY = {"players": {}, "online": [], "updated": None}


def _now_iso():
    return store.now().isoformat(timespec="seconds")


def _secs(a: str, b: str) -> int:
    try:
        return max(0, int((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds()))
    except (TypeError, ValueError):
        return 0


def _close(p: dict, end: str) -> int:
    start = p.get("online_since")
    if not start:
        return 0
    dur = _secs(start, end)
    p["total"] = p.get("total", 0) + dur
    p.setdefault("sessions", []).insert(0, [start, end])
    del p["sessions"][25:]
    p["sessions_count"] = p.get("sessions_count", 0) + 1
    p["online_since"] = None
    p["last"] = end
    return dur


def poll() -> None:
    """Called in the background. Records joins and leaves."""
    try:
        names = server.players()
        ok = True
    except server.RconError:
        names, ok = [], False
    now = _now_iso()
    events = []

    def change(data):
        players = data.setdefault("players", {})
        before = set(data.get("online", []))
        current = set(names)
        if not ok and before:
            # The server stopped answering: everyone left at the last time we saw them.
            current = set()
            now_ = data.get("updated") or now
        else:
            now_ = now
        for name in current - before:
            p = players.setdefault(name, {"first": now_, "total": 0, "sessions": [], "sessions_count": 0})
            p["online_since"] = now_
            p["last"] = now_
            events.append(("join", name, 0))
        for name in before - current:
            p = players.get(name)
            if p:
                events.append(("leave", name, _close(p, now_)))
        for name in current:
            players[name]["last"] = now_
        data["online"] = sorted(current)
        data["updated"] = now_ if ok else data.get("updated")
        data["server_ok"] = ok
    store.update_json(FILE, EMPTY, change)
    for kind, name, dur in events:
        activity.add(kind, "act_join" if kind == "join" else "act_leave", name=name, secs=dur)


def accounts() -> dict:
    """Accounts known by the game (from its database): role and banned flag."""
    out = {}
    db = server.info()["db"]
    if not db.exists():
        return out
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        con.row_factory = sqlite3.Row
        cols = [r[1] for r in con.execute("PRAGMA table_info(whitelist)")]
        roles = {}
        if "role" in cols:
            try:
                for r in con.execute("SELECT * FROM role"):
                    keys = r.keys()
                    roles[r["id"] if "id" in keys else r[0]] = r["name"] if "name" in keys else str(r[1])
            except sqlite3.Error:
                pass
        for r in con.execute("SELECT * FROM whitelist"):
            keys = r.keys()
            name = r["username"] if "username" in keys else None
            if not name:
                continue
            role = ""
            if "accesslevel" in keys and r["accesslevel"]:
                role = str(r["accesslevel"])
            elif "role" in keys and r["role"] is not None:
                role = str(roles.get(r["role"], r["role"]))
            banned = bool(r["banned"]) if "banned" in keys and r["banned"] not in (None, "", "false", "0") else False
            out[name] = {"role": role.lower(), "banned": banned}
        con.close()
    except sqlite3.Error:
        pass
    return out


def normalize_role(role: str) -> str:
    role = (role or "").lower()
    if role in ("admin",):
        return "admin"
    if role in ("moderator", "overseer", "gm"):
        return "moderator"
    return "player"


def snapshot() -> dict:
    """Everything the pages need: online players with their session time, and all known players."""
    data = store.read_json(FILE, EMPTY)
    acc = accounts()
    now = _now_iso()
    online = set(data.get("online", []))
    names = set(data.get("players", {})) | set(acc)
    rows = []
    for name in names:
        p = data.get("players", {}).get(name, {})
        a = acc.get(name, {})
        is_on = name in online
        sess = _secs(p.get("online_since"), now) if is_on else 0
        total = p.get("total", 0) + sess
        count = p.get("sessions_count", 0) + (1 if is_on else 0)
        rows.append({"name": name, "online": is_on, "since": p.get("online_since"), "session": sess, "total": total,
                     "sessions": count, "last": now if is_on else p.get("last"), "first": p.get("first"),
                     "avg": int(total / count) if count else 0, "recent": p.get("sessions", [])[:5],
                     "role": normalize_role(a.get("role")), "banned": a.get("banned", False)})
    on_rows = sorted([r for r in rows if r["online"]], key=lambda r: -r["session"])
    off_rows = sorted([r for r in rows if not r["online"]], key=lambda r: r["last"] or "", reverse=True)
    return {"online": on_rows, "all": on_rows + off_rows, "updated": data.get("updated"),
            "server_ok": data.get("server_ok", False)}


def mark_offline(name: str) -> None:
    """After a kick/ban, close the session right away."""
    now = _now_iso()

    def change(data):
        if name in data.get("online", []):
            data["online"].remove(name)
            p = data["players"].get(name)
            if p:
                _close(p, now)
    store.update_json(FILE, EMPTY, change)
