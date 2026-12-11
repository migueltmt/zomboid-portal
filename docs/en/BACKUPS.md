# Backups

[← README](../../README.md) · [Español](../es/BACKUPS.md)

![Backups](../images/backups.png)

A backup is a `.zip` with the world, the server settings and the player accounts. Backups do not need the server to stop: the portal saves the world first and then copies it.

## Kinds

| Kind | Made when |
|---|---|
| **Manual** | You press **Back up now** (you can add a note). |
| **Automatic** | On the schedule. |
| **Safety** | Automatically, right before a restore or before applying mods. |

Each kind has its own **keep** limit: the oldest ones over the limit are deleted by themselves (`0` = keep all).

## Schedule

**Backups → Automatic backups**: every N hours, or at fixed times (`04:00, 16:00`) in the time zone of the portal's `TZ`. Optionally warns players in the chat before each one. It is on by default (every 6 hours, keep 14).

## Restore

1. Press **Restore** on a backup and type the confirmation word (`RESTORE` / `RESTAURAR`).
2. The portal: saves and **stops** the server → makes a **safety backup** of the current state → replaces the world, settings and accounts → **starts** the server.
3. Watch the progress box at the top. Anything played after that backup is lost, but it stays in the safety backup.

Restoring needs the docker guard (to stop and start the server).

## Download and keep copies elsewhere

**Download** gives you the `.zip`. Keeping a copy on another disk or in the cloud protects you if this computer's disk fails.

## Restore by hand (without the portal)

```bash
docker compose stop zomboid
docker run --rm -v zomboid_zomboid-data:/z -v "$PWD":/b alpine sh -c "cd /z && unzip -o /b/<backup>.zip"
docker compose start zomboid
```
