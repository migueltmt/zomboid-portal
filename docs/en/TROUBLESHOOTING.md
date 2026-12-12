# Troubleshooting

[← README](../../README.md) · [Español](../es/PROBLEMAS.md)

First, look at what is running and its logs, in the folder with `docker-compose.yml`:

```bash
docker compose ps
docker compose logs --tail 100 zomboid        # the game
docker compose logs --tail 100 portal         # the portal
docker compose logs --tail 50 docker-guard    # the guard
```

## The portal does not open (`http://IP:8090`)

* Is it running? `docker compose ps` should show `zomboid-portal` as `running` / `healthy`.
* Use the computer's **local** IP and `http://` (not https).
* Port 8090 may be used by another app: change `"8090:8080"` to `"9000:8080"` and open `:9000`.
* On Windows, allow Docker Desktop through the firewall.

## The Dashboard says "No answer" / "RCON not answering"

* **First start:** the server needs 5–10 minutes (download + world creation). Watch **Console & logs** or `docker compose logs -f zomboid` until `SERVER STARTED`.
* **"wrong RCON password":** you changed `RCONPASSWORD` but the server still has the old one in its `.ini`. Run `docker compose up -d` so the container restarts with the new value.
* **ZimaOS:** if the import added `network_mode: bridge`, remove it (see below).

## The server has errors or crashes: which mod is it?

Open **Problems** in the menu (an amber number shows when something was found). It reads the log since the last start, hides the normal Build 42 noise and groups the real errors. Each card says which Workshop mod is probably behind it and offers **Turn this mod off**; **Copy report** gives text to send to the mod's author. A server that keeps running while a mod prints errors (for example missing animation files) is a warning, not a crash. Out of memory or a Java crash is red: raise the RAM in **Server**.

## No Docker access

The Dashboard says *No Docker access* and Stop/Start/Restore do not work.

* `docker compose ps` — is `zomboid-docker-guard` running? Its logs (`docker compose logs docker-guard`) say why if not.
* The guard and the portal must share the `guard` network, and the portal must be called `zomboid-portal` (the guard only answers that name).
* **ZimaOS/CasaOS:** after a dashboard import, check that the services did not get `network_mode: bridge`. With it, containers cannot find each other by name. Remove those lines (edit the app's compose) and reinstall/update.
* The game container must be called `zomboid-server`. If you renamed it, change the guard's two `-allow…` lines.

Everything else in the portal (players, options, mods, console, manual backups) works without the guard; only stop/start/restore need it.

## "Update now" does nothing / "the updater does not answer"

Check `docker ps`: `zomboid-updater` must be running. Its token must be the same text in `UPDATER_TOKEN` (portal) and `WATCHTOWER_HTTP_API_TOKEN` (updater). If the new version is announced but the update changes nothing, the new image is still being built on GitHub: wait a few minutes. Or update by hand: `docker compose pull portal && docker compose up -d portal`.

## The RAM meter shows less than the limit

That is normal now: the game starts with 1 GB and grows up to the limit you set. Java keeps what it took, so after hours of play the number stays high.

## Friends cannot join

* From outside, they need your **public** IP and port 16261. Check [whatismyip.com](https://www.whatismyip.com/).
* Forward **16261/udp and 16262/udp** to the server computer's local IP (and give that computer a fixed IP).
* On Build 42 only those two UDP ports are needed. If the server still does not show in the Steam server list, you can also forward **8766/udp and 8767/udp** (older guides ask for them). Do not forward TCP ranges for players.
* Same game version as the server (Build 42 normal branch, unless you run a Build 41 server).
* Some internet providers use CGNAT (no real public IP): port forwarding cannot work. Ask your provider for a public IP, or use a VPN such as Tailscale/ZeroTier for your friends.

## You cannot join from your own home with the public IP

Normal on many routers. Use the local IP (`192.168.x.x`) at home.

## Mods do not load

See [Mods → Problems](MODS.md#problems).

## Mods do not download, or a new mod is missing

The game image installs a new mod on the **second** start after you add it, so if a mod is missing after "Apply & restart", restart once more. If the Workshop downloads still fail, add `FORCESTEAMCLIENTSOUPDATE: "1"` to the `zomboid` service's `environment:` in `docker-compose.yml`, run `docker compose up -d`, and remove it again once the mods download (the image's author says not to leave it on if everything works).

## Restarts are slow

Each start checks Steam for a game update. On the **Dashboard**, in the game-version card, turn off **Updates** (it downloads the newest game version at every start) and update only when you want to.

## The server restarts by itself or is very slow

* Not enough RAM: raise it on the Dashboard (*Server resources*) and restart, and check the computer has it free.
* Many mods or players: 6–8 GB.

## "Player times" look wrong

The portal counts time by checking the player list every 30 seconds, from the moment it was installed. Time played while the portal was off is not counted.

## Start over (deletes the world!)

```bash
docker compose down -v      # -v deletes the volumes: world, portal data and BACKUPS
docker compose up -d
```

Download the backups you want first.
