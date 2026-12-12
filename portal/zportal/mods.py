"""Steam Workshop mods: look them up, keep a list, and write it to the server .ini.

Needs SELF_MANAGED_MODS=true on the game container (set in docker-compose.yml),
otherwise the container wipes the Mods= lines on every start.
"""
import json
import re
import urllib.parse
import urllib.request

from . import activity, config, control, backups, dockerapi, options, server, store

FILE = config.DATA / "mods.json"
API = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
PZ_APP = 108600
BASE_MAP = "Muldraugh, KY"


class ModError(Exception):
    pass


def workshop_id(text: str) -> str:
    text = (text or "").strip()
    m = re.search(r"[?&]id=(\d{6,})", text) or re.fullmatch(r"(\d{6,})", text)
    if not m:
        raise ModError("mod_bad_link")
    return m.group(1)


def _num(value) -> int:
    """Steam sends sizes and times as text ("1200000"); keep them as whole numbers."""
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return 0


def _clean(s):
    return re.sub(r"\[/?[a-z0-9=\"' ]+\]", "", s or "", flags=re.I).strip()


def lookup(wid: str) -> dict:
    """Ask Steam for a Workshop item's name, size, tags and the Mod IDs written in its description."""
    body = urllib.parse.urlencode({"itemcount": 1, "publishedfileids[0]": wid}).encode()
    req = urllib.request.Request(API, data=body, headers={"User-Agent": "zomboid-portal"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
    except Exception as exc:  # noqa: BLE001
        raise ModError("mod_steam_unreachable") from exc
    det = (data.get("response", {}).get("publishedfiledetails") or [{}])[0]
    if det.get("result") != 1:
        raise ModError("mod_not_found")
    if det.get("consumer_app_id") not in (PZ_APP, None) and det.get("creator_app_id") != PZ_APP:
        raise ModError("mod_not_pz")
    desc = det.get("description", "")
    mod_ids = []
    for m in re.finditer(r"Mod\s*ID\s*:\s*([^\r\n]+)", desc, flags=re.I):
        for part in re.split(r"[;,]", _clean(m.group(1))):
            part = part.strip().lstrip("\\")
            if part and part not in mod_ids and len(part) < 120:
                mod_ids.append(part)
    maps = []
    for m in re.finditer(r"Map\s*Folder\s*:\s*([^\r\n]+)", desc, flags=re.I):
        for part in re.split(r";", _clean(m.group(1))):
            part = part.strip()
            if part and part not in maps:
                maps.append(part)
    tags = [t.get("tag", "") for t in det.get("tags", [])]
    has42 = any("42" in t for t in tags)
    has41 = any("41" in t for t in tags)
    return {"wid": wid, "title": det.get("title") or wid, "size": _num(det.get("file_size")),
            "updated": _num(det.get("time_updated")), "preview": det.get("preview_url", ""),
            "mod_ids": mod_ids, "maps": maps, "tags": tags,
            "b42": True if has42 else (False if has41 else None)}


def _default():
    return {"mods": [], "pending": False, "imported": False}


def state() -> dict:
    data = store.read_json(FILE, None)
    if data is None:
        data = _default()
        _import_from_ini(data)
        store.write_json(FILE, data)
    for m in data.get("mods", []):  # lists saved by older versions may hold text numbers
        m["size"] = _num(m.get("size"))
        m["updated"] = _num(m.get("updated"))
    return data


def _ini_lines():
    out = {}
    for line in options.read("server").splitlines():
        for key in ("Mods", "WorkshopItems", "Map"):
            if line.startswith(key + "="):
                out[key] = line.split("=", 1)[1].strip()
    return out


def _import_from_ini(data):
    """First run: keep the mods already written in the .ini."""
    lines = _ini_lines()
    wids = [w for w in lines.get("WorkshopItems", "").split(";") if w.strip()]
    ids = [m.strip().lstrip("\\") for m in lines.get("Mods", "").split(";") if m.strip()]
    for i, wid in enumerate(wids):
        data["mods"].append({"wid": wid.strip(), "title": wid.strip(), "mod_ids": ids if len(wids) == 1 else [],
                             "enabled_ids": ids if len(wids) == 1 else [], "maps": [], "enabled": True,
                             "b42": None, "size": 0, "updated": 0, "isnew": False})
    if len(wids) > 1 and ids:
        data["mods"].append({"wid": "", "title": "Mod IDs (from the .ini)", "mod_ids": ids, "enabled_ids": ids,
                             "maps": [], "enabled": True, "b42": None, "size": 0, "updated": 0, "isnew": False})
    data["imported"] = True


def _save(fn):
    def change(data):
        if not data.get("imported"):
            _import_from_ini(data)
        return fn(data)
    return store.update_json(FILE, _default(), change)


def add(wid: str, mod_ids: list, info: dict) -> None:
    def fn(data):
        if any(m["wid"] == wid for m in data["mods"]):
            raise ModError("mod_already")
        data["mods"].insert(0, {"wid": wid, "title": info.get("title", wid), "mod_ids": info.get("mod_ids", []),
                                "enabled_ids": [m for m in mod_ids if m], "maps": info.get("maps", []), "enabled": True,
                                "b42": info.get("b42"), "size": _num(info.get("size")), "updated": _num(info.get("updated")),
                                "isnew": True})
        data["pending"] = True
    _save(fn)
    activity.add("mod", "act_mod_added", title=info.get("title", wid))


def toggle(wid: str, enabled: bool):
    def fn(data):
        for m in data["mods"]:
            if m["wid"] == wid:
                m["enabled"] = bool(enabled)
        data["pending"] = True
    _save(fn)


def move(wid: str, delta: int):
    def fn(data):
        mods = data["mods"]
        i = next((n for n, m in enumerate(mods) if m["wid"] == wid), -1)
        j = i + delta
        if i < 0 or j < 0 or j >= len(mods):
            return
        mods[i], mods[j] = mods[j], mods[i]
        data["pending"] = True
    _save(fn)


def remove(wid: str):
    def fn(data):
        data["mods"] = [m for m in data["mods"] if m["wid"] != wid]
        data["pending"] = True
    _save(fn)


def lines_for(data) -> dict:
    b42 = server.build_version() != "41"
    on = [m for m in data["mods"] if m.get("enabled")]
    ids = []
    for m in on:
        for i in m.get("enabled_ids") or m.get("mod_ids") or []:
            if i not in ids:
                ids.append(i)
    maps = []
    for m in on:
        for mp in m.get("maps", []):
            if mp not in maps:
                maps.append(mp)
    return {"Mods": ";".join(("\\" + i) if b42 else i for i in ids),
            "WorkshopItems": ";".join(m["wid"] for m in on if m.get("wid")),
            "Map": ";".join(maps + [BASE_MAP])}


def apply(log) -> str:
    data = state()
    if not server.info()["self_managed_mods"]:
        log("job_mods_warning_self_managed")
    lines = lines_for(data)
    running = bool(dockerapi.state().get("running"))
    log("job_safety_backup")
    try:
        backups.create("safety", log, note="before mods")
    except RuntimeError:
        log("job_nothing_current")
    if running and dockerapi.state().get("available"):
        control.stop(log)
    log("job_writing_mods")
    options.write("server", options.ini_set(options.read("server"), lines))

    def fn(d):
        d["pending"] = False
        for m in d["mods"]:
            m["isnew"] = False
    _save(fn)
    activity.add("mod", "act_mods_applied", n=len([m for m in data["mods"] if m.get("enabled")]))
    if running and dockerapi.state().get("available"):
        control.start(log)
    elif running:
        control.restart(log)
    return "job_mods_applied"


def check_updates() -> int:
    """Refresh names/sizes from Steam; returns how many mods changed since they were added."""
    data = state()
    changed = 0
    for m in data["mods"]:
        if not m.get("wid"):
            continue
        try:
            fresh = lookup(m["wid"])
        except ModError:
            continue
        if _num(m.get("updated")) and fresh["updated"] > _num(m.get("updated")):
            changed += 1

        def fn(d, wid=m["wid"], fresh=fresh):
            for x in d["mods"]:
                if x["wid"] == wid:
                    x.update(title=fresh["title"], size=fresh["size"], updated=fresh["updated"], b42=fresh["b42"],
                             mod_ids=fresh["mod_ids"] or x.get("mod_ids", []), maps=fresh["maps"] or x.get("maps", []))
                    if not x.get("enabled_ids"):
                        x["enabled_ids"] = x["mod_ids"]
        _save(fn)
    return changed
