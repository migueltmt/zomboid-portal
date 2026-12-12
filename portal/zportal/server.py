"""Everything about the game server: where its files are, its name, and RCON.

The server name and RCON password are read from the game container's own
settings, so they only have to be written once, in docker-compose.yml.
"""
import socket
import struct
import time
from pathlib import Path

from . import config, dockerapi


class RconError(Exception):
    pass


_info = {"t": 0.0, "v": None}


def info(max_age: float = 15.0) -> dict:
    """name, rcon_password, rcon_hosts, and the paths of the server's files."""
    if _info["v"] is not None and time.time() - _info["t"] < max_age:
        return _info["v"]
    env, hosts = {}, []
    try:
        data = dockerapi.inspect(max_age)
        for item in (data.get("Config", {}) or {}).get("Env", []) or []:
            key, _, value = item.partition("=")
            env[key] = value
        hosts.append(config.PZ_CONTAINER)
        for net in ((data.get("NetworkSettings", {}) or {}).get("Networks", {}) or {}).values():
            if net.get("IPAddress"):
                hosts.append(net["IPAddress"])
    except dockerapi.DockerError:
        pass
    name = config.OVERRIDE_SERVER_NAME or env.get("SERVERNAME") or _guess_name() or "servertest"
    if config.OVERRIDE_RCON_HOST:
        hosts = [config.OVERRIDE_RCON_HOST]
    elif not hosts:
        hosts = [config.PZ_CONTAINER]
    result = {
        "name": name,
        "rcon_password": config.OVERRIDE_RCON_PASSWORD or env.get("RCONPASSWORD", ""),
        "rcon_hosts": hosts,
        "self_managed_mods": env.get("SELF_MANAGED_MODS", "").lower() in ("1", "true", "yes"),
        "soft_reset": env.get("SOFTRESET", "").strip().lower() not in ("", "0", "false", "no", "off"),
        "secrets": [v for v in (env.get("ADMINPASSWORD", ""), env.get("RCONPASSWORD", "")) if len(v) >= 4
                    and not v.startswith("change-me")],
        "default_passwords": [k for k in ("ADMINPASSWORD", "RCONPASSWORD") if env.get(k, "").startswith("change-me")],
        "ini": config.PZ_DATA / "Server" / f"{name}.ini",
        "sandbox": config.PZ_DATA / "Server" / f"{name}_SandboxVars.lua",
        "save": config.PZ_DATA / "Saves" / "Multiplayer" / name,
        "db": config.PZ_DATA / "db" / f"{name}.db",
        "log": config.PZ_DATA / "server-console.txt",
    }
    _info.update(t=time.time(), v=result)
    return result


def _guess_name():
    """Without Docker: the only .ini in the Server folder, if there is just one."""
    try:
        inis = [p for p in (config.PZ_DATA / "Server").glob("*.ini")]
        return inis[0].stem if len(inis) == 1 else None
    except OSError:
        return None


def rcon_port() -> int:
    if config.OVERRIDE_RCON_PORT:
        return int(config.OVERRIDE_RCON_PORT)
    try:
        for line in Path(info()["ini"]).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("RCONPort="):
                return int(line.split("=", 1)[1].strip() or 27015)
    except (OSError, ValueError):
        pass
    return 27015


# --------------------------------------------------------------------------- RCON
def _packet(req_id: int, ptype: int, body: str) -> bytes:
    payload = struct.pack("<ii", req_id, ptype) + body.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(payload)) + payload


def _exact(sock, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise RconError("connection closed")
        buf += chunk
    return buf


def _read(sock):
    size = struct.unpack("<i", _exact(sock, 4))[0]
    data = _exact(sock, size)
    req_id, ptype = struct.unpack("<ii", data[:8])
    return req_id, ptype, data[8:-2].decode("utf-8", errors="replace")


def rcon(command: str, timeout: float = 8.0) -> str:
    srv = info()
    if not srv["rcon_password"]:
        raise RconError("no RCON password: set RCONPASSWORD in docker-compose.yml")
    last = None
    for host in srv["rcon_hosts"]:
        try:
            with socket.create_connection((host, rcon_port()), timeout=timeout) as s:
                s.settimeout(timeout)
                s.sendall(_packet(1, 3, srv["rcon_password"]))
                while True:
                    req_id, ptype, _ = _read(s)
                    if ptype == 2:
                        break
                if req_id == -1:
                    raise RconError("wrong RCON password")
                s.sendall(_packet(2, 2, command))
                return _read(s)[2]
        except RconError:
            raise
        except (OSError, socket.timeout) as exc:
            last = exc
    raise RconError(f"the server does not answer ({last})")


def online() -> bool:
    try:
        rcon("players", timeout=4)
        return True
    except RconError:
        return False


def players() -> list:
    out = rcon("players", timeout=6)
    return [line.lstrip("-").strip() for line in out.splitlines() if line.startswith("-") and line.strip("- ")]


def quote(text: str) -> str:
    return '"' + str(text).replace('"', "'").replace("\n", " ") + '"'


def build_version():
    """'42', '41' or None, read from the server log."""
    try:
        with open(info()["log"], "rb") as fh:
            head = fh.read(400_000).decode("utf-8", errors="replace")
        import re
        m = re.search(r"version=(\d+)\.", head)
        return m.group(1) if m else None
    except OSError:
        return None


def game_version():
    """The full game version, like '42.22.2', read from the server log (None if not there yet)."""
    import re
    try:
        with open(info()["log"], "rb") as fh:
            head = fh.read(400_000).decode("utf-8", errors="replace")
        found = re.findall(r"version=(\d+\.\d+(?:\.\d+)?)", head)
        return found[-1] if found else None
    except OSError:
        return None
