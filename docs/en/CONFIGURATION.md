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
| `MEMORY` | RAM for the game. `4096m` is fine for up to ~8 players; give 6–8 GB for more players or many mods. | `6144m` |
| `SELF_MANAGED_MODS` | Must stay `"true"` so the portal can manage mods. | `"true"` |
| `TZ` | Time zone (for logs). [List of time zones](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones). | `Europe/Madrid` |

The image accepts more options (Steam ports, Build 41, etc.): see the [image's documentation](https://github.com/Danixu/project-zomboid-server-docker#environment-variables).

### Portal (`portal`)

| Value | What it is |
|---|---|
| `TZ` | Time zone used for the backup schedule and the times shown in the portal. Use the same as the server. |

Optional (normally not needed): `PZ_SERVER_NAME`, `RCON_HOST`, `RCON_PORT`, `RCON_PASSWORD` force those values instead of discovering them; `PLAYERS_POLL_SECONDS` (default `30`) sets how often the player list is checked.

After changing the compose file, apply it with:

```bash
docker compose up -d
```

## Ports

| Port | Used by | Change it |
|---|---|---|
| `16261/udp`, `16262/udp` | the game | If you change them, change both sides (`"17261:17261/udp"`) **and** the image's `PORT`/`UDPPORT` variables. Players then use the new port. |
| `8090` | the portal | Change only the left side: `"9000:8080"` → portal at `http://IP:9000`. |

## Where the data is

Three Docker volumes keep everything when containers are updated or recreated:

| Volume | Contents |
|---|---|
| `zomboid_zomboid-data` | The world, `Server/<name>.ini`, `<name>_SandboxVars.lua`, player accounts (`db/`), logs |
| `zomboid_portal-data` | Portal password (hashed), player time history, activity, mods list, schedule |
| `zomboid_zomboid-backups` | Backup `.zip` files |

See them with `docker volume ls`. The easiest way to take files out is **Backups → Download** in the portal.

### Prefer normal folders?

Replace the volume names with folder paths, for example on ZimaOS:

```yaml
    volumes:
      - /DATA/AppData/zomboid/server:/home/steam/Zomboid
```

and the same path for the portal's `/zomboid`. Use the **same folder** in both services.

## Build 41 (legacy)

The latest image runs Build 42 (the current stable version). For a Build 41 server, use a Build 41 tag of the image — look for one starting with `41.78` in the image's [tags](https://hub.docker.com/r/danixu86/project-zomboid-dedicated-server/tags) — and give it its own `SERVERNAME`. The portal detects the version from the log and writes the mod list in the right format for each.

## Language

Every user can switch between English and Español at the bottom of the menu. The first time, the portal follows the browser's language.
