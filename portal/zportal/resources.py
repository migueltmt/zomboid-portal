"""CPU and RAM: live usage of the game server, and the RAM / CPU cores it is allowed to use.

* RAM is the Java memory the server reserves (-Xms/-Xmx). The game image reads it only when it
  starts, from MEMORY. The compose file starts the game through a tiny wrapper that, when the file
  <game data>/.portal/memory holds a value like "6144m", uses it instead of MEMORY. So a change is
  saved here and applies on the next restart.
* CPU cores are a Docker limit on the container (NanoCpus). It changes at once, with no restart.
  The background thread puts it back if the container is ever re-created (for example on update).
"""
import os
import re

from . import config, dockerapi, store

FILE = config.DATA / "resources.json"
MIN_RAM_MB = 2048
HOST_RESERVE_MB = 2048          # left for the operating system and other apps
MEM_RE = re.compile(r"^(\d{3,6})([mMgG])$")


def memory_file():
    return config.PZ_DATA / ".portal" / "memory"


def host() -> dict:
    """Total cores and RAM of the machine (containers see the host's numbers)."""
    total = avail = 0
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, _, v = line.partition(":")
                if k == "MemTotal":
                    total = int(v.split()[0]) // 1024
                elif k == "MemAvailable":
                    avail = int(v.split()[0]) // 1024
    except OSError:
        pass
    return {"cores": os.cpu_count() or 1, "ram_mb": total, "free_mb": avail}


def limits() -> dict:
    h = host()
    max_mb = max(MIN_RAM_MB, ((h["ram_mb"] - HOST_RESERVE_MB) // 1024) * 1024) if h["ram_mb"] else 16384
    return {"min_gb": MIN_RAM_MB // 1024, "max_gb": max_mb // 1024, "cores": h["cores"],
            "warn_gb": max(MIN_RAM_MB, h["ram_mb"] - 4096) // 1024 if h["ram_mb"] else 99}


def parse_mem(value) -> int:
    """'4096m' / '6g' -> megabytes (0 if not understood)."""
    m = MEM_RE.match(str(value or "").strip())
    if not m:
        return 0
    n = int(m.group(1))
    return n * 1024 if m.group(2).lower() == "g" else n


def _env_memory(data) -> int:
    env = dict(e.split("=", 1) for e in (data.get("Config", {}).get("Env") or []) if "=" in e)
    return parse_mem(env.get("MAX_MEMORY") or env.get("MEMORY"))


def settings() -> dict:
    """What is configured, what the running server uses, and what waits for a restart."""
    saved = store.read_json(FILE, {})
    try:
        data = dockerapi.inspect()
    except dockerapi.DockerError:
        data = {}
    env_mb = _env_memory(data) if data else 0
    file_mb = 0
    try:
        file_mb = parse_mem(memory_file().read_text()[:16])
    except OSError:
        pass
    wanted_mb = file_mb or env_mb
    applied_mb = saved.get("applied_mb") or wanted_mb
    started = dockerapi.state().get("started") if data else None
    saved_at = saved.get("saved_at")
    if saved_at and started and store.parse_dt(saved_at) < started:
        applied_mb = wanted_mb      # the server started after the change: it is in use now
    nano = ((data.get("HostConfig") or {}).get("NanoCpus") or 0) if data else 0
    cores_now = int(round(nano / 1e9)) if nano else 0
    return {"ram_mb": wanted_mb, "applied_mb": applied_mb, "pending": bool(wanted_mb and applied_mb != wanted_mb),
            "cores": saved.get("cores", cores_now), "cores_now": cores_now, "limits": limits()}


def usage() -> dict:
    """Live CPU % (of the whole machine) and memory used by the game container."""
    h = host()
    out = {"cpu": None, "mem_mb": None, "host": h}
    try:
        s = dockerapi.stats()
    except dockerapi.DockerError as exc:
        out["error"] = str(exc)
        return out
    if not s:
        return out
    cpu, pre = s.get("cpu_stats") or {}, s.get("precpu_stats") or {}
    d_cpu = (cpu.get("cpu_usage") or {}).get("total_usage", 0) - (pre.get("cpu_usage") or {}).get("total_usage", 0)
    d_sys = cpu.get("system_cpu_usage", 0) - pre.get("system_cpu_usage", 0)
    if d_cpu >= 0 and d_sys > 0:
        out["cpu"] = round(min(100.0, d_cpu / d_sys * 100), 1)
    mem = s.get("memory_stats") or {}
    if mem.get("usage") is not None:
        st = mem.get("stats") or {}
        cache = st.get("inactive_file", st.get("total_inactive_file", st.get("cache", 0)))
        out["mem_mb"] = max(0, int((mem["usage"] - cache) / 1048576))
    return out


def save(ram_gb=None, cores=None) -> dict:
    """Store new values. Returns {'ram_changed': bool, 'cores_changed': bool}."""
    lim = limits()
    cur = settings()
    saved = store.read_json(FILE, {})
    res = {"ram_changed": False, "cores_changed": False}
    if ram_gb is not None:
        ram_gb = int(ram_gb)
        if not lim["min_gb"] <= ram_gb <= lim["max_gb"]:
            raise ValueError("ram")
        mb = ram_gb * 1024
        if mb != cur["ram_mb"]:
            f = memory_file()
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(f"{mb}m\n")
            os.chmod(tmp, 0o644)
            os.replace(tmp, f)
            saved.update(applied_mb=cur["applied_mb"] or cur["ram_mb"], saved_at=store.now().isoformat(timespec="microseconds"))
            res["ram_changed"] = True
    if cores is not None:
        cores = int(cores)
        if not 0 <= cores <= lim["cores"]:
            raise ValueError("cores")
        if cores != cur["cores_now"]:
            dockerapi.set_cpus(cores)
            res["cores_changed"] = True
        saved["cores"] = cores
    store.write_json(FILE, saved)
    return res


def keep_cores():
    """Background check: put the CPU limit back if the container lost it (re-created)."""
    saved = store.read_json(FILE, {})
    if "cores" not in saved:
        return
    try:
        nano = (dockerapi.inspect(max_age=0).get("HostConfig") or {}).get("NanoCpus") or 0
        if int(round(nano / 1e9)) != int(saved["cores"]):
            dockerapi.set_cpus(int(saved["cores"]))
    except dockerapi.DockerError:
        pass
