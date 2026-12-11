# Updating

[← README](../../README.md) · [Español](../es/ACTUALIZAR.md)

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
