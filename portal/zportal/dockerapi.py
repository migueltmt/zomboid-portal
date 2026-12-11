"""Talks to Docker through the "docker guard", which only allows looking at the game
server container (details and live usage), starting and stopping it, and changing its CPU limit."""
import http.client
import json
import re
import socket
import time
from datetime import datetime

from . import config

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


class DockerError(Exception):
    pass


class _UnixConnection(http.client.HTTPConnection):
    def __init__(self, path, timeout):
        super().__init__("localhost", timeout=timeout)
        self._path = path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self._path)
        self.sock = sock


def _connection(timeout):
    host = config.DOCKER_HOST
    if host.startswith("unix://"):
        return _UnixConnection(host[len("unix://"):], timeout)
    if host.startswith("tcp://"):
        hostport = host[len("tcp://"):].rstrip("/")
        name, _, port = hostport.partition(":")
        return http.client.HTTPConnection(name, int(port or 2375), timeout=timeout)
    raise DockerError(f"DOCKER_HOST must start with tcp:// or unix:// (got {host!r})")


def call(method: str, path: str, timeout: float = 30, body=None):
    if not NAME_RE.match(config.PZ_CONTAINER):
        raise DockerError("PZ_CONTAINER is not a valid container name")
    try:
        conn = _connection(timeout)
        headers = {"Host": "docker"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        body = resp.read()
        conn.close()
    except (OSError, http.client.HTTPException) as exc:
        raise DockerError(f"cannot reach the docker guard ({exc})") from exc
    if resp.status == 404:
        raise DockerError(f"container '{config.PZ_CONTAINER}' not found")
    if resp.status in (401, 403, 405):
        raise DockerError("the docker guard refused the request")
    if resp.status >= 400:
        raise DockerError(f"docker answered {resp.status}: {body[:200].decode(errors='replace')}")
    if body and "json" in (resp.getheader("Content-Type") or ""):
        return json.loads(body)
    return None


_cache = {"t": 0.0, "v": None}


def inspect(max_age: float = 5.0):
    """The game container's details (cached for a few seconds)."""
    if _cache["v"] is not None and time.time() - _cache["t"] < max_age:
        return _cache["v"]
    data = call("GET", f"/containers/{config.PZ_CONTAINER}/json", timeout=10)
    _cache.update(t=time.time(), v=data)
    return data


def forget():
    _cache.update(t=0.0, v=None)


def state() -> dict:
    try:
        data = inspect()
        st = data.get("State", {})
        started = None
        raw = st.get("StartedAt") or ""
        if raw and not raw.startswith("0001"):
            m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d{1,6})?", raw)  # e.g. 2026-12-11T05:02:12.123456789Z
            try:
                started = datetime.fromisoformat(m.group(1) + (m.group(2) or ".0").ljust(7, "0")[:7] + "+00:00") if m else None
            except ValueError:
                started = None
        return {"available": True, "running": bool(st.get("Running")), "status": st.get("Status", "?"),
                "started": started, "error": ""}
    except DockerError as exc:
        return {"available": False, "running": None, "status": "?", "started": None, "error": str(exc)}


def wait_running(want: bool, seconds: int) -> bool:
    for _ in range(max(1, seconds // 2)):
        forget()
        if state().get("running") is want:
            return True
        time.sleep(2)
    return False


def stop(timeout: int = 120):
    forget()
    call("POST", f"/containers/{config.PZ_CONTAINER}/stop?t={timeout}", timeout=timeout + 60)
    forget()


def start():
    forget()
    call("POST", f"/containers/{config.PZ_CONTAINER}/start", timeout=60)
    forget()


def stats():
    """One sample of the container's CPU and memory use (Docker waits about a second to compare)."""
    return call("GET", f"/containers/{config.PZ_CONTAINER}/stats?stream=false", timeout=15)


def set_cpus(cores: int):
    """Limit the container to this many CPU cores (0 = no limit). Takes effect at once."""
    forget()
    call("POST", f"/containers/{config.PZ_CONTAINER}/update", timeout=30, body={"NanoCpus": int(cores) * 1_000_000_000})
    forget()
