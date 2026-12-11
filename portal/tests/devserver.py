"""Run the portal locally with a fake game server, for trying the interface.

    pip install -r requirements.txt
    python tests/devserver.py         # then open http://127.0.0.1:8099
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakes import FakeDocker, FakeRcon, make_world  # noqa: E402

root = Path(os.environ.get("DEV_ROOT") or tempfile.mkdtemp(prefix="zp-dev-"))
rcon = FakeRcon(players=["Domel", "Survivor_92", "KnoxKid"])
docker = FakeDocker(str(root / "docker.sock"))
docker.jitter = True
if not (root / "zomboid").exists():
    make_world(root / "zomboid", port=rcon.port)
else:  # keep the world, point it at the new fake RCON port
    ini = root / "zomboid/Server/TestServer.ini"
    ini.write_text("\n".join(f"RCONPort={rcon.port}" if l.startswith("RCONPort=") else l for l in ini.read_text().splitlines()))
os.environ.update(PZ_DATA_DIR=str(root / "zomboid"), PORTAL_DATA_DIR=str(root / "data"), BACKUP_DIR=str(root / "backups"),
                  DOCKER_HOST=f"unix://{root / 'docker.sock'}", PLAYERS_POLL_SECONDS="10")
from zportal import create_app  # noqa: E402

print(f"Dev data in {root}")
create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 8099)), threaded=True)
