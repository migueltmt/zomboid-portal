"""Finds what is going wrong from the server log and the game container, and says which mod is probably behind it.

It only reads. It never changes anything. Errors that every Build 42 start prints are ignored (see logs.NOISE).
"""
import os
import re
import time

from . import dockerapi, logs, mods, server

# Where in the log a new start begins: the game prints its version at the top of each start.
START_RE = re.compile(r">\s*version=\d+\.\d+(\.\d+)?\s+[0-9a-f]{6,}")
# Mod path inside an error: the Steam Workshop folder (has the Workshop id) or a local mods folder.
WORKSHOP_RE = re.compile(r"workshop[/\\]content[/\\]108600[/\\](\d{6,})[/\\]mods[/\\]([^/\\\s\"']+)", re.I)
LOCAL_RE = re.compile(r"[/\\]mods[/\\]([^/\\\s\"']+)[/\\]", re.I)
MAX_BYTES = 3_000_000
AFTER = 10  # lines after an error that may name the file or the mod

_cache = {"key": None, "t": 0.0, "v": None}


def _read():
    """The recent log lines, cut at the last start when it can be found. Returns (lines, scope)."""
    try:
        with open(server.info()["log"], "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - MAX_BYTES))
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None, "none"
    last = max((i for i, ln in enumerate(lines) if START_RE.search(ln)), default=None)
    if last is not None:
        return lines[last:], "last_start"
    return lines, "recent"


def _mod_from(window):
    """(workshop id, folder name) of the mod named in these lines, or (None, None)."""
    for ln in window:
        m = WORKSHOP_RE.search(ln)
        if m:
            return m.group(1), m.group(2)
    for ln in window:
        m = LOCAL_RE.search(ln)
        if m and m.group(1).lower() not in ("common", "media", "mods"):
            return None, m.group(1)
    return None, None


def _find_mod(wid, folder, listed):
    """Match the path's mod to the portal's mod list. Returns a dict for the page."""
    for m in listed:
        if wid and m.get("wid") == wid:
            return {"wid": m["wid"], "title": m.get("title") or folder or wid, "name": folder or "", "known": True,
                    "enabled": bool(m.get("enabled"))}
    low = (folder or "").lower()
    if low:
        for m in listed:
            ids = [i.lower().lstrip("\\") for i in (m.get("enabled_ids") or []) + (m.get("mod_ids") or [])]
            if low in ids:
                return {"wid": m.get("wid", ""), "title": m.get("title") or folder, "name": folder, "known": True,
                        "enabled": bool(m.get("enabled"))}
    if wid or folder:
        return {"wid": wid or "", "title": folder or wid, "name": folder or "", "known": False, "enabled": True}
    return None


def _short(path: str) -> str:
    """The last two parts of a file path, lower case: 'aim/damn_aim_default.xml'."""
    parts = [p for p in re.split(r"[/\\]", path.strip().strip("\"'.,)")) if p]
    return "/".join(parts[-2:]).lower()


def _kind_of(head: str, window: list):
    """What kind of problem this error is, and one example line for it."""
    text = " ".join(window)
    low = text.lower()
    if "outofmemoryerror" in low:
        return "memory", ""
    if "filenotfoundexception" in low:
        m = re.search(r"FileNotFoundException:\s*([^\s(]+)", text)
        return "file_missing", _short(m.group(1)) if m else ""
    if "pzxmlparserexception" in low or "saxparseexception" in low:
        m = re.search(r"parsing XML file \"([^\"]+)\"", text)
        return "bad_xml", _short(m.group(1)) if m else ""
    if ("mod" in head.lower()) and re.search(r"not found|required mod|missing mod", head, re.I):
        return "mod_missing", re.sub(r"\s+", " ", head)[:140]
    if re.match(r"\s*ERROR\s*:\s*Lua", head):
        msg = head.split(">", 1)[-1].strip() if ">" in head else head
        return "script", re.sub(r"\s+", " ", msg)[:160]
    msg = head.split(">", 1)[-1].strip() if ">" in head else head
    return "other", re.sub(r"\s+", " ", re.sub(r"\d+", "#", msg))[:140]


def _container():
    """Signs in the game container itself: restarts it did by itself, memory kills, error exits."""
    try:
        data = dockerapi.inspect()
    except dockerapi.DockerError:
        return []
    st = data.get("State", {}) or {}
    out = []
    restarts = int(data.get("RestartCount") or 0)
    code = int(st.get("ExitCode") or 0)
    if st.get("OOMKilled"):
        out.append({"id": "c-oom", "kind": "c_oom", "severity": "bad", "count": 1, "mod": None, "examples": [],
                    "params": {}})
    if restarts > 0:
        out.append({"id": "c-restarts", "kind": "c_restarts", "severity": "bad", "count": restarts, "mod": None,
                    "examples": [], "params": {"n": restarts, "code": code}})
    if not st.get("Running") and code not in (0, 137, 143) and not st.get("OOMKilled"):
        out.append({"id": "c-exit", "kind": "c_exit", "severity": "bad", "count": 1, "mod": None, "examples": [],
                    "params": {"code": code}})
    return out


def _structure(listed):
    """Things wrong with the mod list itself (no log needed)."""
    out = []
    build = server.build_version()
    for m in listed:
        if m.get("enabled") and m.get("b42") is False and build == "42":
            out.append({"id": "b41-" + str(m.get("wid")), "kind": "b41", "severity": "warn", "count": 1,
                        "mod": {"wid": m.get("wid", ""), "title": m.get("title") or m.get("wid", ""), "name": "",
                                "known": True, "enabled": True},
                        "examples": [], "params": {"title": m.get("title") or m.get("wid", "")}})
    return out


def _config(listed):
    """Settings that are known to cause trouble (no log needed)."""
    out = []
    srv = server.info()
    if srv.get("soft_reset"):
        out.append({"id": "cfg-softreset", "kind": "soft_reset", "severity": "bad", "count": 1, "mod": None,
                    "examples": [], "params": {}})
    if not re.fullmatch(r"[A-Za-z0-9_-]+", srv.get("name") or ""):
        out.append({"id": "cfg-name", "kind": "bad_name", "severity": "warn", "count": 1, "mod": None,
                    "examples": [], "params": {"name": srv.get("name") or ""}})
    try:
        data = mods.state()
        if not data.get("pending"):
            want, have = mods.lines_for(data), mods._ini_lines()
            norm = lambda v: {x.lstrip("\\").strip() for x in (v or "").split(";") if x.strip()}  # noqa: E731
            if have and (norm(want["Mods"]) != norm(have.get("Mods")) or
                         norm(want["WorkshopItems"]) != norm(have.get("WorkshopItems"))):
                out.append({"id": "cfg-ini", "kind": "ini_mismatch", "severity": "warn", "count": 1, "mod": None,
                            "examples": [], "params": {}})
    except Exception:  # noqa: BLE001
        pass
    return out


def _missing_folder(window) -> bool:
    """True when the error is only 'this folder does not exist' (a path with no file extension)."""
    for ln in window:
        m = re.search(r"NoSuchFileException:\s*(\S+)", ln)
        if m:
            return "." not in m.group(1).rstrip("/").rsplit("/", 1)[-1]
    return False


def analyze(lines, listed):
    """Group the error lines of a log. Returns a list of problem groups, worst first."""
    groups = {}
    n = len(lines)
    for i, line in enumerate(lines):
        low = line.lower()
        head_ok = line.lstrip().startswith("ERROR") and logs.classify(line) != "spam"
        fatal = ("outofmemoryerror" in low and not line.startswith((" ", "\t"))) or \
                "a fatal error has been detected by the java runtime" in low
        if not (head_ok or fatal):
            continue
        window = lines[max(0, i - 1): min(n, i + 1 + AFTER)]
        if "visitfilefailed" in low and _missing_folder(window):
            continue  # the game looks in a mod's optional folder (like media/actiongroups) and it is not there: harmless
        if fatal and "fatal error" in low:
            kind, example = "java", ""
        else:
            kind, example = _kind_of(line, window)
        wid, folder = _mod_from(window)
        mod = _find_mod(wid, folder, listed)
        key = (kind, mod["wid"] or mod["name"] if mod else "", example if kind in ("script", "other", "mod_missing") else "")
        g = groups.get(key)
        if g is None:
            g = groups[key] = {"id": "-".join(str(k) for k in key if k) or kind, "kind": kind, "count": 0, "mod": mod,
                               "examples": [], "params": {},
                               "severity": "bad" if kind in ("memory", "java") else "warn"}
        g["count"] += 1
        if example and example not in g["examples"] and len(g["examples"]) < 4:
            g["examples"].append(logs.mask(example))
    return list(groups.values())


def scan(force: bool = False) -> dict:
    """The full picture, cached while the log does not change."""
    try:
        st = os.stat(server.info()["log"])
        sig = (st.st_mtime_ns, st.st_size)
    except OSError:
        sig = None
    if not force and _cache["v"] is not None and _cache["key"] == sig and time.time() - _cache["t"] < 20:
        return _cache["v"]
    lines, scope = _read()
    listed = mods.state().get("mods", [])
    problems = _container() + _config(listed) + _structure(listed)
    if lines is not None:
        problems += analyze(lines, listed)
    order = {"bad": 0, "warn": 1}
    problems.sort(key=lambda p: (order.get(p["severity"], 2), -p["count"]))
    state = "bad" if any(p["severity"] == "bad" for p in problems) else ("warn" if problems else "ok")
    result = {"state": state, "scope": scope, "problems": problems, "has_log": lines is not None,
              "lines": len(lines or [])}
    _cache.update(key=sig, t=time.time(), v=result)
    return result


def summary() -> int:
    """How many problems there are (for the menu badge). Never raises."""
    try:
        return len(scan()["problems"])
    except Exception:  # noqa: BLE001
        return 0


def report(result: dict, tr) -> str:
    """Plain text to copy and paste when asking for help. `tr(key, **params)` translates."""
    out = [f"Zomboid Portal problems report ({tr('prob_state_' + result['state'])})"]
    for p in result["problems"]:
        mod = p["mod"]
        who = f" | mod: {mod['title']} ({mod['wid'] or mod['name']})" if mod else ""
        out.append(f"- {tr('prob_k_' + p['kind'], **p['params'])} x{p['count']}{who}")
        out += [f"    {e}" for e in p["examples"]]
    return logs.mask("\n".join(out))
