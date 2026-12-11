"""Stand-ins for the game server (RCON) and the docker guard, so the portal can be tested anywhere."""
import http.server
import json
import os
import socket
import socketserver
import struct
import threading
import time


class FakeRcon:
    """Speaks the Source RCON protocol like the Project Zomboid server."""

    def __init__(self, password="rconpass", players=("Domel", "Survivor_92")):
        self.password = password
        self.players = list(players)
        self.commands = []
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen()
        self.port = self.sock.getsockname()[1]
        self.up = True
        threading.Thread(target=self._serve, daemon=True).start()

    @staticmethod
    def _pk(i, t, b):
        p = struct.pack("<ii", i, t) + b.encode() + b"\0\0"
        return struct.pack("<i", len(p)) + p

    @staticmethod
    def _rd(c):
        n = struct.unpack("<i", c.recv(4))[0]
        d = b""
        while len(d) < n:
            d += c.recv(n - len(d))
        return struct.unpack("<ii", d[:8]) + (d[8:-2].decode(),)

    def answer(self, cmd):
        word = cmd.split()[0] if cmd.split() else ""
        if word == "players":
            return f"Players connected ({len(self.players)}): \n" + "".join(f"-{p}\n" for p in self.players)
        if word in ("kickuser", "banuser"):
            name = cmd.split('"')[1] if '"' in cmd else ""
            if name in self.players:
                self.players.remove(name)
            return f"User {name} kicked."
        if word == "save":
            return "World saved"
        return "ok"

    def _serve(self):
        while True:
            c, _ = self.sock.accept()
            try:
                if not self.up:
                    c.close()
                    continue
                i, t, b = self._rd(c)
                c.sendall(self._pk(i if b == self.password else -1, 2, ""))
                if b != self.password:
                    c.close()
                    continue
                i, t, b = self._rd(c)
                self.commands.append(b)
                c.sendall(self._pk(i, 0, self.answer(b)))
            except Exception:  # noqa: BLE001
                pass
            c.close()


class FakeDocker:
    """Answers like the docker guard for one container, over a unix socket."""

    def __init__(self, path, name="zomboid-server", env=None):
        self.path, self.name, self.running = path, name, True
        self.env = env or ["SERVERNAME=TestServer", "RCONPASSWORD=rconpass", "SELF_MANAGED_MODS=true", "MEMORY=4096m"]
        self.calls = []
        self.nano_cpus = 0
        self.jitter = False   # the dev server makes the CPU / RAM numbers move
        self.started = time.time() - 3600 * 4
        self.bodies = []
        fake = self

        class H(http.server.BaseHTTPRequestHandler):
            def _send(self, code, body=None):
                self.send_response(code)
                data = json.dumps(body).encode() if body is not None else b""
                if body is not None:
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path.split("?")[0].endswith(f"/containers/{fake.name}/json"):
                    started = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(fake.started)) + "." + f"{fake.started % 1:.9f}"[2:] + "Z"
                    self._send(200, {"State": {"Running": fake.running, "Status": "running" if fake.running else "exited",
                                               "StartedAt": started},
                                     "Config": {"Env": fake.env}, "HostConfig": {"NanoCpus": fake.nano_cpus},
                                     "NetworkSettings": {"Networks": {"zomboid": {"IPAddress": "127.0.0.1"}}}})
                elif self.path.split("?")[0].endswith(f"/containers/{fake.name}/stats"):
                    import random
                    busy = random.randint(800_000_000, 2_200_000_000) if fake.jitter else 1_000_000_000
                    mem = random.randint(3_300, 3_600) if fake.jitter else 3_500
                    self._send(200, {"cpu_stats": {"cpu_usage": {"total_usage": 2_000_000_000 + busy}, "system_cpu_usage": 100_000_000_000, "online_cpus": 8},
                                     "precpu_stats": {"cpu_usage": {"total_usage": 2_000_000_000}, "system_cpu_usage": 96_000_000_000},
                                     "memory_stats": {"usage": mem * 1048576, "stats": {"inactive_file": 300 * 1048576}}})
                else:
                    self._send(403, {"message": "blocked"})

            def do_POST(self):
                fake.calls.append(self.path)
                p = self.path.split("?")[0]
                if p.endswith(f"/containers/{fake.name}/stop"):
                    fake.running = False
                    self._send(204)
                elif p.endswith(f"/containers/{fake.name}/start"):
                    fake.running = True
                    fake.started = time.time()
                    self._send(204)
                elif p.endswith(f"/containers/{fake.name}/update"):
                    n = int(self.headers.get("Content-Length") or 0)
                    body = json.loads(self.rfile.read(n) or b"{}")
                    fake.bodies.append(body)
                    fake.nano_cpus = int(body.get("NanoCpus", 0))
                    self._send(200, {"Warnings": []})
                else:
                    self._send(403, {"message": "blocked"})

            def log_message(self, *a):
                pass

        class S(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
            daemon_threads = True

        if os.path.exists(path):
            os.unlink(path)
        self.server = S(path, H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


INI = """# Players can hurt and kill other players
PVP=true
# Game time stops when there are no players online
PauseEmpty=false
# Maximum number of players
MaxPlayers=16
Password=
PublicName=Test Server
RCONPassword=rconpass
RCONPort={port}
Mods=
WorkshopItems=
Map=Muldraugh, KY
"""
LUA = """SandboxVars = {
    VERSION = 6,
    -- Default = Normal
    -- 1 = Insane
    -- 2 = Very High
    -- 4 = Normal
    Zombies = 4,
    XpMultiplier = 1.0,
    StarterKit = false,
    ZombieLore = {
        -- 1 = Sprinters
        -- 2 = Fast Shamblers
        -- 3 = Shamblers
        Speed = 2,
    },
}
"""
LOG = """LOG  : General      f:0 st:1> version=42.22.2 3d39148846
WARN : Sprite       f:0 st:2> duplicate texture f_bushes_2_13 ignore ID=1061901
ERROR: General      f:0 st:3> invalid room metaID #231 in cell 25,33 while reading map_meta.bin
LOG  : Network      f:0 st:4> *** SERVER STARTED ****
LOG  : General      f:0 st:5> RCON: listening on port 27015
"""


def make_world(root, name="TestServer", port=27015):
    from pathlib import Path
    root = Path(root)
    (root / "Server").mkdir(parents=True, exist_ok=True)
    (root / "Saves" / "Multiplayer" / name / "map").mkdir(parents=True, exist_ok=True)
    (root / "db").mkdir(parents=True, exist_ok=True)
    (root / "Server" / f"{name}.ini").write_text(INI.format(port=port))
    (root / "Server" / f"{name}_SandboxVars.lua").write_text(LUA)
    (root / "Saves" / "Multiplayer" / name / "map" / "map_1_1.bin").write_text("world-v1")
    (root / "server-console.txt").write_text(LOG)
    import sqlite3
    con = sqlite3.connect(root / "db" / f"{name}.db")
    con.execute("CREATE TABLE whitelist (id INTEGER PRIMARY KEY, username TEXT, password TEXT, accesslevel TEXT, banned TEXT)")
    con.executemany("INSERT INTO whitelist (username, accesslevel, banned) VALUES (?,?,?)",
                    [("Domel", "admin", "false"), ("Survivor_92", "", "false"), ("Griefer_X", "", "true")])
    con.commit()
    con.close()
