"""Settings read from environment variables.

Almost nothing needs to be set: the portal discovers the server name, the RCON
password and the server's address from the game container itself.
"""
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

VERSION = "1.5.2"


def env(name: str, default=None):
    value = os.environ.get(name)
    return value if value not in (None, "") else default


# The game server container (container_name in docker-compose.yml).
PZ_CONTAINER = env("PZ_CONTAINER", "zomboid-server")
# How to reach Docker: the filtered "docker guard" by default. unix:///path also works.
DOCKER_HOST = env("DOCKER_HOST", "tcp://zomboid-docker-guard:2375")

# The updater container (optional): powers the "Update now" button for the portal itself.
UPDATER_URL = env("UPDATER_URL", "").rstrip("/")
UPDATER_TOKEN = env("UPDATER_TOKEN", "")
# Where the newest portal version number is published (a plain text file on GitHub).
LATEST_URL = env("LATEST_VERSION_URL", "https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/VERSION")
UPDATE_CHECK = env("UPDATE_CHECK", "1") == "1"       # set to 0 so the portal never contacts GitHub

# Folders (volumes) inside the portal container.
PZ_DATA = Path(env("PZ_DATA_DIR", "/zomboid"))          # the server's Zomboid folder
DATA = Path(env("PORTAL_DATA_DIR", "/data"))            # portal settings, players, history
BACKUPS = Path(env("BACKUP_DIR", "/backups"))           # backup .zip files
MAX_UPLOAD = int(env("MAX_UPLOAD_MB", "2048")) * 1024 * 1024   # biggest upload on the Files page

# Optional overrides. Leave empty to auto-discover from the game container.
OVERRIDE_SERVER_NAME = env("PZ_SERVER_NAME")
OVERRIDE_RCON_HOST = env("RCON_HOST")
OVERRIDE_RCON_PORT = env("RCON_PORT")
OVERRIDE_RCON_PASSWORD = env("RCON_PASSWORD")

PLAYERS_POLL_SECONDS = max(10, int(env("PLAYERS_POLL_SECONDS", "30")))
BACKGROUND = env("PORTAL_BACKGROUND", "1") == "1"   # players tracking + scheduled backups

try:
    TZ = ZoneInfo(env("TZ", "UTC"))
except (ZoneInfoNotFoundError, ValueError):
    TZ = ZoneInfo("UTC")

for folder in (DATA, BACKUPS):
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
