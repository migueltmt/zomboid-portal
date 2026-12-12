"""Is there a newer portal? And the "Update now" button.

The newest version number is a one-line text file (VERSION) in the project's GitHub repository.
It is checked at most every 6 hours. The update itself is done by the updater container, which
downloads the newest portal image and restarts only the portal; the portal just asks it to.
"""
import http.client
import re
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from . import config, store

FILE = config.DATA / "latest.json"
CHECK_EVERY = 6 * 3600
VER_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}$")
_lock = threading.Lock()


def _key(v: str):
    return tuple(int(x) for x in v.split("."))


def can_update() -> bool:
    return bool(config.UPDATER_URL and config.UPDATER_TOKEN)


def latest(force: bool = False, fetch: bool = True) -> dict:
    """{'current','latest','available','can_update','checked','error'}"""
    out = {"current": config.VERSION, "latest": None, "available": False, "can_update": can_update(),
           "checked": None, "error": ""}
    if not config.UPDATE_CHECK:
        out["error"] = "off"
        return out
    with _lock:
        saved = store.read_json(FILE, {})
        age = time.time() - saved.get("epoch", 0)
        if fetch and ((force and age >= 20) or age > CHECK_EVERY):
            try:
                req = urllib.request.Request(config.LATEST_URL, headers={"User-Agent": "zomboid-portal/" + config.VERSION})
                with urllib.request.urlopen(req, timeout=6) as r:
                    text = r.read(64).decode("ascii", "replace").strip()
                if not VER_RE.match(text):
                    raise ValueError("unexpected answer")
                saved = {"latest": text, "epoch": time.time(), "error": ""}
            except (OSError, ValueError, urllib.error.URLError, http.client.HTTPException) as exc:
                saved = {**saved, "epoch": time.time() - CHECK_EVERY + 600, "error": str(exc)[:120]}  # try again in 10 min
            store.write_json(FILE, saved)
    if saved.get("latest") and VER_RE.match(saved["latest"]):
        out["latest"] = saved["latest"]
        out["available"] = _key(saved["latest"]) > _key(config.VERSION)
    out["checked"] = saved.get("epoch")
    out["error"] = saved.get("error", "")
    return out


def trigger() -> None:
    """Ask the updater to update the portal. The portal is restarted by it, so this runs in a thread
    and the answer is never waited for."""
    if not can_update():
        raise RuntimeError("no updater")
    parts = urlsplit(config.UPDATER_URL)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise RuntimeError("bad updater address")

    def run():
        try:
            conn = http.client.HTTPConnection(parts.hostname, parts.port or 8080, timeout=600)
            conn.request("POST", "/v1/update", headers={"Authorization": "Bearer " + config.UPDATER_TOKEN})
            conn.getresponse().read()
        except (OSError, http.client.HTTPException):
            pass        # the portal is being restarted: that is the expected end

    threading.Thread(target=run, daemon=True).start()


def reachable() -> bool:
    """Is the updater there? (Any answer, even 'not allowed', means yes.)"""
    if not config.UPDATER_URL:
        return False
    parts = urlsplit(config.UPDATER_URL)
    try:
        conn = http.client.HTTPConnection(parts.hostname, parts.port or 8080, timeout=3)
        conn.request("GET", "/v1/update")
        conn.getresponse().read()
        return True
    except (OSError, http.client.HTTPException, ValueError):
        return False
