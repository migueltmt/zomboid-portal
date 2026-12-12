# Updating

[← README](../../README.md) · [Español](../es/ACTUALIZAR.md)

## From the portal (easiest)

When a new portal version exists, the Dashboard shows **New: x.y.z** with an **Update now** button. Press it: the portal restarts by itself in about a minute and the page reloads. The game keeps running and nobody is disconnected. This uses the `updater` container; if your `docker-compose.yml` does not have it (installed before 1.4), see below.

## Everything (portal, guard and game server)

In the folder with `docker-compose.yml`:

```bash
docker compose pull
docker compose up -d
```

Your world, settings, players and backups are kept: they live in Docker volumes, not in the containers.

On ZimaOS from the dashboard: open the app and use **Update** / **Check then update**, or run the two commands in the terminal.

> Make a backup before updating the game server (**Backups → Back up now**). Big game updates can change world files.

## Only the game

New game versions arrive as new versions of the server image:

```bash
docker compose pull zomboid
docker compose up -d zomboid
```

The image also has a `FORCEUPDATE` option to update the game files when it starts; see the [image's documentation](https://github.com/Danixu/project-zomboid-server-docker#environment-variables).

## Only the portal

```bash
docker compose pull portal
docker compose up -d portal
```

## From 1.0 to 1.1 (CPU/RAM on the Dashboard)

Version 1.1 needs the new `docker-compose.yml`: the game starts through a small wrapper (so the portal can change its RAM) and the docker guard allows two more requests (live usage and the CPU limit). Copy the `entrypoint:` block of the `zomboid` service and the two `-allow…` lines of `docker-guard` from the [new compose file](../../docker-compose.yml) into yours, then run `docker compose pull` and `docker compose up -d`. Until you do, the Dashboard says it has no data, and changing the cores shows "the docker guard refused the request".

## A newer `docker-compose.yml`

New versions of this project may change the compose file. Compare yours with the [new one](../../docker-compose.yml), copy your three values (`SERVERNAME`, `ADMINPASSWORD`, `RCONPASSWORD`) and any changes you made, and run `docker compose up -d`. The release notes say when this is needed.

## From 1.3 to 1.4 (updater, game version, less RAM at start)

Version 1.4 changes `docker-compose.yml`: a new `updater` service and `updates` network, two `UPDATER_` lines and a label on `portal`, a new `entrypoint:` wrapper and `FORCEUPDATE: "1"` on `zomboid`. The easiest way is to copy the new [docker-compose.yml](../../docker-compose.yml), keep your own `SERVERNAME`, passwords and `MEMORY`, write the same random text in the two `change-me-updater-token` places, and run `docker compose up -d`. Until you do, everything works except the **Update now** button (the Dashboard shows the two commands instead) and the game-version choice.

## Game version

On the Dashboard, **Game version** chooses the Steam branch the server downloads when it starts: *Stable* (normal), *Build 41 (old)* or *Another branch* (type its name, for example the test version). A backup is made first and the change applies on the next restart. Build 41 and Build 42 worlds are **not** compatible. The switch *Update the game every time the server starts* is on by default.
