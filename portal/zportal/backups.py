"""Backups: create, list, restore, delete, and the automatic schedule."""
import os
import re
import shutil
import zipfile
from datetime import datetime, timedelta
from datetime import time as dtime
from pathlib import Path, PurePosixPath

from . import activity, config, control, dockerapi, server, store

KINDS = ("manual", "auto", "safety")
NAME_RE = re.compile(r"^(manual|auto|safety|prerestore)-(.+)-(\d{8}-\d{6})(?:--(.+))?\.zip$")
LEGACY_RE = re.compile(r"^(.+)-(\d{8}-\d{6})\.zip$")
SCHEDULE_FILE = config.DATA / "schedule.json"
DEFAULT_SCHEDULE = {"enabled": True, "mode": "interval", "every_hours": 6, "times": "04:00, 16:00",
                    "announce": True, "keep_auto": 14, "keep_manual": 0, "keep_safety": 5,
                    "anchor": None, "last_run": None, "last_result": ""}


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def load_schedule() -> dict:
    return {**DEFAULT_SCHEDULE, **store.read_json(SCHEDULE_FILE, {})}


def save_schedule(s: dict) -> None:
    store.write_json(SCHEDULE_FILE, s)


def path_of(name: str) -> Path:
    """Only plain .zip names that exist in the backups folder."""
    if not name or "/" in name or "\\" in name or name.startswith(".") or not name.endswith(".zip"):
        raise ValueError("bad_backup_name")
    p = config.BACKUPS / name
    if not p.is_file():
        raise ValueError("backup_not_found")
    return p


def info(p: Path) -> dict:
    m = NAME_RE.match(p.name)
    if m:
        kind, srv, stamp, note = m.groups()
        kind = "safety" if kind == "prerestore" else kind
    else:
        lm = LEGACY_RE.match(p.name)
        kind, srv, stamp, note = ("manual", lm.group(1), lm.group(2), None) if lm else ("manual", "?", None, None)
    st = p.stat()
    when = datetime.strptime(stamp, "%Y%m%d-%H%M%S").replace(tzinfo=config.TZ) if stamp else \
        datetime.fromtimestamp(st.st_mtime, config.TZ)
    return {"name": p.name, "kind": kind, "server": srv, "note": (note or "").replace("_", " "),
            "when": when, "bytes": st.st_size, "size": human(st.st_size),
            "other_server": srv not in ("?", server.info()["name"])}


def all_backups() -> list:
    items = [info(p) for p in config.BACKUPS.glob("*.zip") if p.is_file()]
    return sorted(items, key=lambda b: b["when"], reverse=True)


def prune(kind: str, log=None) -> None:
    keep = int(load_schedule().get(f"keep_{kind}", 0) or 0)
    if keep <= 0:
        return
    for b in [b for b in all_backups() if b["kind"] == kind][keep:]:
        (config.BACKUPS / b["name"]).unlink(missing_ok=True)
        if log:
            log("job_pruned", name=b["name"])


def _roots():
    srv = server.info()
    return [p for p in (srv["save"], config.PZ_DATA / "Server", config.PZ_DATA / "db") if p.exists()]


def create(kind: str, log, note: str = "", save_first: bool = True) -> str:
    if save_first:
        try:
            log("job_saving")
            server.rcon("save", timeout=180)
        except server.RconError:
            log("job_copy_as_is")
    note = re.sub(r"[^A-Za-z0-9_-]+", "_", note.strip())[:40].strip("_")
    name = f"{kind}-{server.info()['name']}-{store.now():%Y%m%d-%H%M%S}" + (f"--{note}" if note else "") + ".zip"
    target, part = config.BACKUPS / name, config.BACKUPS / (name + ".part")
    count = 0
    log("job_compressing")
    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as zf:
            for base in _roots():
                for f in base.rglob("*"):
                    if f.is_file():
                        zf.write(f, f.relative_to(config.PZ_DATA).as_posix())
                        count += 1
                        if count % 2000 == 0:
                            log("job_files", n=count)
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)
    if count == 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("nothing to back up yet (has the server created its world?)")
    size = human(target.stat().st_size)
    log("job_backup_ready", name=name, n=count, size=size)
    activity.add("backup", "act_backup", kind=kind, size=size)
    prune(kind, log)
    return "job_backup_created"


def _plan(zf: zipfile.ZipFile):
    roots = set()
    for item in zf.infolist():
        parts = PurePosixPath(item.filename).parts
        if not parts or item.filename.startswith("/") or ".." in parts or "\\" in item.filename:
            raise ValueError(f"unsafe path in the zip: {item.filename}")
        if parts[0] == "Saves" and len(parts) >= 4 and parts[1] == "Multiplayer":
            roots.add(f"Saves/Multiplayer/{parts[2]}")
        elif parts[0] in ("Server", "db") and len(parts) >= 2:
            roots.add(parts[0])
        else:
            raise ValueError(f"this zip is not a backup made by the portal: {item.filename}")
    if not roots:
        raise ValueError("the backup is empty")
    return sorted(roots)


def _chown(path: Path, uid: int, gid: int):
    os.chown(path, uid, gid)
    for p in path.rglob("*"):
        os.chown(p, uid, gid, follow_symlinks=False)


def restore(name: str, log) -> str:
    path = path_of(name)
    log("job_checking", name=name)
    with zipfile.ZipFile(path) as zf:
        roots = _plan(zf)
        bad = zf.testzip()
        if bad:
            raise ValueError(f"the zip is damaged ({bad}); nothing was restored")
    was_running = bool(dockerapi.state().get("running"))
    control.stop(log)
    try:
        log("job_safety_backup")
        try:
            create("safety", log, note="before restore " + info(path)["when"].strftime("%Y-%m-%d %H%M"), save_first=False)
        except RuntimeError:
            log("job_nothing_current")
        owner = config.PZ_DATA.stat()
        for root in roots:
            target = config.PZ_DATA / root
            if target.exists():
                shutil.rmtree(target)
        log("job_extracting")
        with zipfile.ZipFile(path) as zf:
            zf.extractall(config.PZ_DATA)
        for root in roots:
            _chown(config.PZ_DATA / root, owner.st_uid, owner.st_gid)
        activity.add("backup", "act_restored", name=name)
        log("job_restored_files")
    finally:
        if was_running:
            try:
                control.start(log)
            except dockerapi.DockerError as exc:
                log("job_error", error=str(exc))
        else:
            log("job_left_stopped")
    return "job_restored"


# --------------------------------------------------------------------------- schedule
def _parse(value):
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None


def parse_times(text: str):
    out = []
    for part in re.split(r"[,\s]+", text or ""):
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", part)
        if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
            out.append(dtime(int(m.group(1)), int(m.group(2))))
    return sorted(set(out))


def next_run(s: dict):
    if not s.get("enabled"):
        return None
    ref = _parse(s.get("last_run")) or _parse(s.get("anchor"))
    if ref is None:
        ref = store.now()
        s["anchor"] = ref.isoformat(timespec="seconds")
        save_schedule(s)
    if s.get("mode") == "times":
        times = parse_times(s.get("times"))
        for day in range(0, 3):
            d = (ref + timedelta(days=day)).date()
            for t in times:
                cand = datetime.combine(d, t, config.TZ)
                if cand > ref:
                    return cand
        return None
    return ref + timedelta(hours=max(0.25, float(s.get("every_hours") or 6)))


def scheduled_backup(log) -> str:
    s = load_schedule()
    if s.get("announce"):
        try:
            server.rcon("servermsg " + server.quote("Automatic backup in progress: you may notice a short hiccup."), timeout=5)
        except server.RconError:
            pass
    try:
        result = create("auto", log)
        s = load_schedule()
        s["last_result"] = "ok"
    except Exception as exc:
        s = load_schedule()
        s["last_result"] = f"error: {exc}"
        save_schedule(s)
        raise
    save_schedule(s)
    return result
