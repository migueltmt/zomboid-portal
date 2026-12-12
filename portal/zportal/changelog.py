"""The list of versions and what changed in each, read from CHANGELOG.md.

A copy of CHANGELOG.md travels inside the portal (changelog.md), so the page works offline. Versions newer than the
installed one are read from GitHub (at most every 6 hours) so you can see what an update brings before pressing the button.
"""
import re
import threading
import time
import urllib.request
from pathlib import Path

from markupsafe import Markup, escape

from . import config, store, updates

LOCAL = Path(__file__).with_name("changelog.md")
FILE = config.DATA / "changelog-remote.json"
CHECK_EVERY = 6 * 3600
URL = config.LATEST_URL.rsplit("/", 1)[0] + "/CHANGELOG.md"
SECTION = re.compile(r"^## (\d{1,3}\.\d{1,3}\.\d{1,3})\s*$", re.M)
LANG = re.compile(r"\*\*(English|Español):?\*\*:?")
_lock = threading.Lock()


def _blocks(text: str) -> list:
    """Paragraphs and bullet lists, as [('p', text) | ('ul', [items])]."""
    out = []
    for raw in text.strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("- "):
            if out and out[-1][0] == "ul":
                out[-1][1].append(line[2:])
            else:
                out.append(("ul", [line[2:]]))
        else:
            out.append(("p", line))
    return out


def parse(text: str) -> list:
    """[{'version', 'en': blocks, 'es': blocks}], newest first."""
    parts = SECTION.split(text)
    found = []
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1]
        pieces = LANG.split(body)  # [before, 'English', text, 'Español', text]
        langs = {pieces[j]: pieces[j + 1] for j in range(1, len(pieces) - 1, 2)}
        found.append({"version": parts[i], "en": _blocks(langs.get("English", "")), "es": _blocks(langs.get("Español", ""))})
    found.sort(key=lambda v: updates._key(v["version"]), reverse=True)
    return found


def inline(text: str) -> Markup:
    """**bold** and `code`, with everything else escaped."""
    html = str(escape(text))
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html)
    html = re.sub(r"(?<![*\w])\*([^*\s][^*]*?)\*(?![*\w])", r"<i>\1</i>", html)
    html = re.sub(r"`(.+?)`", r"<code>\1</code>", html)
    return Markup(html)


def _remote() -> list:
    with _lock:
        saved = store.read_json(FILE, {})
        if time.time() - saved.get("epoch", 0) > CHECK_EVERY and config.UPDATE_CHECK:
            try:
                req = urllib.request.Request(URL, headers={"User-Agent": "zomboid-portal/" + config.VERSION})
                with urllib.request.urlopen(req, timeout=6) as r:
                    saved = {"text": r.read(400_000).decode("utf-8", "replace"), "epoch": time.time()}
            except (OSError, ValueError):
                saved = {**saved, "epoch": time.time() - CHECK_EVERY + 600}  # try again in 10 min
            store.write_json(FILE, saved)
    return parse(saved.get("text", ""))


def versions(fetch: bool = True) -> list:
    """Every version, newest first. Each has 'state': 'installed', 'old' or 'new' (not installed yet)."""
    try:
        local = parse(LOCAL.read_text(encoding="utf-8"))
    except OSError:
        local = []
    have = {v["version"] for v in local}
    new = []
    if fetch:
        try:
            new = [v for v in _remote() if v["version"] not in have and updates._key(v["version"]) > updates._key(config.VERSION)]
        except Exception:  # noqa: BLE001
            new = []
    allv = sorted(new + local, key=lambda v: updates._key(v["version"]), reverse=True)
    for v in allv:
        k = updates._key(v["version"])
        v["state"] = "installed" if v["version"] == config.VERSION else ("new" if k > updates._key(config.VERSION) else "old")
    return allv
