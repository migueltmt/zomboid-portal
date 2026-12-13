"""Automatic restarts at fixed times of the day.

The background loop (see __init__._background) calls tick() every few seconds. Before each restart the players get
warnings in the in-game chat (30, 20, 15, 10, 5, 2 and 1 minute, then 30 and 10 seconds before). The restart itself is a
normal job, so it never runs together with a backup, an update or a restore.
"""
import time
from datetime import datetime, timedelta
from datetime import time as dtime

from . import activity, backups, config, control, dockerapi, jobs, server, store

FILE = config.DATA / "restarts.json"
WARN_SECONDS = (1800, 1200, 900, 600, 300, 120, 60, 30, 10)
GRACE = 60          # a restart still happens up to this many seconds late; after that it is skipped
DEFAULTS = {"enabled": False, "times": "04:00", "days": [0, 1, 2, 3, 4, 5, 6], "announce": True,
            "backup_first": False, "last_run": None, "last_result": "", "handled": None, "warned": {}}


def load() -> dict:
    return {**DEFAULTS, **store.read_json(FILE, {})}


def save(s: dict) -> None:
    store.write_json(FILE, s)


def occurrences(s: dict, after: datetime, limit: int = 1) -> list:
    """The next restart times strictly after `after`."""
    times = backups.parse_times(s.get("times"))
    days = set(s.get("days") or [])
    out = []
    if not times or not days:
        return out
    for n in range(0, 9):
        d = (after + timedelta(days=n)).date()
        if d.weekday() not in days:
            continue
        for t in times:
            cand = datetime.combine(d, t, config.TZ)
            if cand > after:
                out.append(cand)
                if len(out) >= limit:
                    return out
    return out


def next_time(s: dict | None = None):
    s = s or load()
    if not s.get("enabled"):
        return None
    after = store.now()
    handled = s.get("handled")
    if handled:
        try:
            after = max(after, datetime.fromisoformat(handled))
        except ValueError:
            pass
    found = occurrences(s, after)
    return found[0] if found else None


def _minutes_text(sec: int) -> str:
    if sec >= 60:
        n = sec // 60
        return f"{n} minute" + ("s" if n != 1 else "")
    return f"{sec} seconds"


def _say(text: str) -> None:
    try:
        server.rcon("servermsg " + server.quote(text), timeout=5)
    except server.RconError:
        pass


def run_restart(log) -> str:
    s = load()
    try:
        if s.get("backup_first"):
            backups.create("auto", log)
        result = control.restart(log)
        s = load()
        s["last_result"] = "ok"
    except Exception as exc:
        s = load()
        s["last_result"] = f"error: {exc}"
        save(s)
        activity.add("restart", "act_auto_restart_failed", error=str(exc)[:120])
        raise
    s["last_run"] = store.now().isoformat(timespec="seconds")
    save(s)
    activity.add("restart", "act_auto_restart")
    return result


def tick(lang: str = "en") -> None:
    """Called every few seconds by the background loop."""
    s = load()
    if not s.get("enabled"):
        return
    now = store.now()
    # the restart to look at: the one at or just before now (still inside the grace time), else the next one
    handled = s.get("handled")
    after = now - timedelta(seconds=GRACE)
    if handled:
        try:
            after = max(after, datetime.fromisoformat(handled))
        except ValueError:
            pass
    found = occurrences(s, after)
    if not found:
        return
    target = found[0]
    key = target.isoformat(timespec="seconds")
    left = (target - now).total_seconds()
    running = dockerapi.state().get("running")

    if left > 0:  # warnings
        if not s.get("announce") or running is False:
            return
        sent = (s.get("warned") or {}).get(key, [])
        due = [w for w in WARN_SECONDS if left <= w and w not in sent]
        if due:
            nearest = min(due)  # skipped ones (portal was busy) are marked as sent, only the closest is said
            _say(f"Automatic restart in {_minutes_text(nearest)}. Please find a safe place.")
            s["warned"] = {key: sorted(set(sent) | set(due))}
            save(s)
        return

    # the time has come
    if running is False:
        s.update(handled=key, last_result="skipped: the server was stopped", warned={})
        save(s)
        return
    if jobs.busy():
        return  # try again on the next tick, until the grace time ends (then it is skipped below)
    try:
        jobs.start("job_name_auto_restart", run_restart, lang)
    except jobs.Busy:
        return
    s = load()
    s.update(handled=key, warned={})
    save(s)


def skipped_check() -> None:
    """Mark a restart as skipped when its grace time passed (portal was down or busy)."""
    s = load()
    if not s.get("enabled"):
        return
    now = store.now()
    handled = s.get("handled")
    for t in occurrences(s, now - timedelta(days=1), limit=50):
        if t >= now - timedelta(seconds=GRACE):
            break
        key = t.isoformat(timespec="seconds")
        if not handled or key > handled:
            s.update(handled=key, last_result="skipped: the portal was busy or off")
            save(s)
            handled = key
