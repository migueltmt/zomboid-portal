# Configuration

[← README](../../README.md) · [Español](../es/CONFIGURACION.md)

Almost everything is changed **from the portal** (Server, World, Mods, Backups). The compose file only holds what the containers need to start.

## The values in `docker-compose.yml`

### Game server (`zomboid`)

| Value | What it is | Example |
|---|---|---|
| `SERVERNAME` | Name of the server and of its files (`<name>.ini`, the world folder). Letters, numbers, `-` and `_`. **Changing it later starts a new world** (the old one stays on disk). | `FriendsServer` |
| `ADMINPASSWORD` | Password of the in-game `admin` account. It is used when the server is created the first time. | a long password |
| `RCONPASSWORD` | Password the portal uses to send commands. Never typed by you; the portal reads it from the container. | random text |
| `MEMORY` | Starting RAM for the game. `4096m` is fine for up to ~8 players. After installing, change it from the Dashboard (see below). | `6144m` |
| `SELF_MANAGED_MODS` | Must stay `"true"` so the portal can manage mods. | `"true"` |
| `TZ` | Time zone (for logs). [List of time zones](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones). | `Europe/Madrid` |

The image accepts more options (Steam ports, Build 41, etc.): see the [image's documentation](https://github.com/Danixu/project-zomboid-server-docker#environment-variables).

### Portal (`portal`)

| Value | What it is |
|---|---|
| `TZ` | Time zone used for the backup schedule and the times shown in the portal. Use the same as the server. |

Optional (normally not needed): `PZ_SERVER_NAME`, `RCON_HOST`, `RCON_PORT`, `RCON_PASSWORD` force those values instead of discovering them; `PLAYERS_POLL_SECONDS` (default `30`) sets how often the player list is checked; `MAX_UPLOAD_MB` (default `2048`) is the biggest upload on the Files page.

After changing the compose file, apply it with:

```bash
docker compose up -d
```

## RAM and CPU cores (from the Dashboard)

The Dashboard shows the live CPU and RAM use of the game server, and lets you change:

* **RAM for the server** (2 GB up to your computer's RAM minus 2 GB). The game reserves this memory when it starts, so the change **applies on the next restart**; the portal offers to restart right away.
* **CPU cores** (*All*, or 1 up to your computer's cores). This is a Docker limit and **changes at once**, without a restart.

How it works: the compose file starts the game through a short wrapper. If the file `.portal/memory` exists in the server data (the portal writes it, it only holds a value like `6144m`), the wrapper uses it instead of `MEMORY`; anything else in that file is ignored. The CPU limit is kept by the portal: if the container is re-created (for example after `docker compose up -d` with a new image), the portal puts the limit back within a minute.

To go back to the `MEMORY` value of the compose file, delete `.portal/memory` from the server data and restart.

## Game version and updates (from the Dashboard)

See [Updating → Game version](UPDATING.md#game-version). Behind the scenes the portal writes small files (`branch`, `update`, `memory`) in the server's `.portal` folder and the game's start-up wrapper in `docker-compose.yml` reads them. RAM: the game starts with 1 GB (`MIN_MEMORY`) and may grow up to the value you choose (`MAX_MEMORY`).

## Ports

| Port | Used by | Change it |
|---|---|---|
| `16261/udp`, `16262/udp` | the game | If you change them, change both sides (`"17261:17261/udp"`) **and** the image's `PORT`/`UDPPORT` variables. Players then use the new port. |
| `8090` | the portal | Change only the left side: `"9000:8080"` → portal at `http://IP:9000`. |

## Where the data is

With `docker-compose.yml`, three Docker volumes keep everything when containers are updated or recreated (on ZimaOS, see the next section):

| Volume | Contents |
|---|---|
| `zomboid_zomboid-data` | The world, `Server/<name>.ini`, `<name>_SandboxVars.lua`, player accounts (`db/`), logs |
| `zomboid_portal-data` | Portal password (hashed), player time history, activity, mods list, schedule |
| `zomboid_zomboid-backups` | Backup `.zip` files |

See them with `docker volume ls`. The easiest way to take files out is **Backups → Download** in the portal.

### Normal folders (ZimaOS)

On ZimaOS the installer and [`docker-compose.zimaos.yml`](../../docker-compose.zimaos.yml) use normal folders instead:

| Folder | Contents |
|---|---|
| `/DATA/AppData/zomboid-portal/server` | The world, settings, player accounts, logs (the game and the portal share it) |
| `/DATA/AppData/zomboid-portal/portal` | Portal password (hashed), history, activity, mods list, schedule |
| `/DATA/AppData/zomboid-portal/backups` | Backup `.zip` files |

On any other Linux you can ask the installer for folders too: `ZP_FOLDERS=/path/to/folder bash install.sh`.

## Build 41 (legacy)

The latest image runs Build 42 (the current stable version). For a Build 41 server, use a Build 41 tag of the image — look for one starting with `41.78` in the image's [tags](https://hub.docker.com/r/danixu86/project-zomboid-dedicated-server/tags) — and give it its own `SERVERNAME`. The portal detects the version from the log and writes the mod list in the right format for each.

## Language

Every user can switch between English and Español at the bottom of the menu. The first time, the portal follows the browser's language.

## Automatic restarts

Open **Restarts** in the menu, turn it on and choose the times (24-hour, for example `04:00 16:00`) and the days. Times use the `TZ` you set in `docker-compose.yml`. Before each restart the players are warned in the game chat 30, 20, 15, 10, 5, 2 and 1 minute before, then 30 and 10 seconds before (you can turn the warnings off). The restart saves the world first; you can also add a backup. It is skipped if the server is stopped, and it is not run late if the portal was off or busy (backup, update, restore) at that time. The result of the last one shows on the page and in the Dashboard's activity list.
