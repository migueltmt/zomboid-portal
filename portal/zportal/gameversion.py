"""Which version of the game the server runs, and which one it should run.

The game image downloads the game from Steam when it starts. The portal only writes small files in
<game data>/.portal that the start-up wrapper in docker-compose.yml reads:
  branch       the Steam branch to download ("public" = the normal, stable version)
  update       "0" = do not download updates at start (missing = update at every start)
  update-once  present = update at the next start no matter what (set when the branch changes)
The change applies on the next restart. Before a branch change the portal makes a backup.
"""
import re

from . import config, dockerapi, server, store

FILE = config.DATA / "gameversion.json"
BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$")
STABLE = "public"
B41 = "b41multiplayer"


def _dir():
    return config.PZ_DATA / ".portal"


def _read(name: str) -> str:
    try:
        return (_dir() / name).read_text(errors="replace")[:64].strip()
    except OSError:
        return ""


def _write(name: str, text: str) -> None:
    d = _dir()
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / (name + ".tmp")
    tmp.write_text(text + "\n")
    tmp.chmod(0o644)
    tmp.replace(d / name)


def _remove(name: str) -> None:
    try:
        (_dir() / name).unlink()
    except OSError:
        pass


def install_wrapper() -> bool:
    """Put the start-up script where the game container's entrypoint looks for it (.portal/start.sh).
    It is rewritten when it differs, so portal updates also update it. Returns True if it wrote."""
    from pathlib import Path
    src = Path(__file__).with_name("start.sh").read_text()
    try:
        if _read_all("start.sh") == src:
            return False
        _write("start.sh", src.rstrip("\n"))
        (_dir() / "start.sh").chmod(0o755)
        return True
    except OSError:
        return False


def _read_all(name: str) -> str:
    try:
        return (_dir() / name).read_text()
    except OSError:
        return ""


def kind(branch: str) -> str:
    """'stable', 'b41' or 'other' (for the label and the warning when going between 41 and 42)."""
    b = (branch or STABLE).lower()
    if b == STABLE:
        return "stable"
    return "b41" if b.startswith("b41") else "other"


def _env() -> dict:
    try:
        data = dockerapi.inspect()
    except dockerapi.DockerError:
        return {}
    return dict(e.split("=", 1) for e in (data.get("Config", {}).get("Env") or []) if "=" in e)


def settings() -> dict:
    env = _env()
    saved = store.read_json(FILE, {})
    wanted = _read("branch") or env.get("STEAMAPPBRANCH") or STABLE
    if not BRANCH_RE.match(wanted):
        wanted = STABLE
    applied = saved.get("applied") or wanted
    started = dockerapi.state().get("started")
    saved_at = saved.get("saved_at")
    if saved_at and started and store.parse_dt(saved_at) < started:
        applied = wanted                      # the server started after the change: it is in use now
        _remove("update-once")
        if saved.get("applied") != wanted:
            store.write_json(FILE, {**saved, "applied": wanted})
    flag = _read("update")
    auto = flag == "1" or (flag != "0" and env.get("FORCEUPDATE", "1").lower() not in ("0", "false", "no", ""))
    return {"branch": wanted, "applied": applied, "kind": kind(wanted), "applied_kind": kind(applied),
            "pending": applied != wanted, "auto": auto, "version": server.game_version(),
            "build": server.build_version(), "crosses_build": (kind(wanted) == "b41") != (kind(applied) == "b41")}


def save_auto(auto: bool) -> bool:
    """Returns True if it changed."""
    if auto == settings()["auto"]:
        return False
    _write("update", "1" if auto else "0")
    return True


def save_branch(branch: str) -> bool:
    """Choose the Steam branch for the next start. Returns True if it changed."""
    branch = (branch or "").strip()
    if not BRANCH_RE.match(branch):
        raise ValueError("branch")
    cur = settings()
    if branch == cur["branch"]:
        return False
    saved = store.read_json(FILE, {})
    saved.update(applied=cur["applied"], saved_at=store.now().isoformat(timespec="microseconds"))
    store.write_json(FILE, saved)
    _write("branch", branch)
    _write("update-once", "1")
    return True
