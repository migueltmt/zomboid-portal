# zomboid-portal

**A Project Zomboid dedicated server with a friendly web control panel, in one `docker-compose.yml`.**

[Español](README.es.md) · [Install](docs/en/INSTALL.md) · [Configuration](docs/en/CONFIGURATION.md) · [Mods](docs/en/MODS.md) · [Backups](docs/en/BACKUPS.md) · [Security](docs/en/SECURITY.md) · [Updating](docs/en/UPDATING.md) · [Troubleshooting](docs/en/TROUBLESHOOTING.md)

![Dashboard](docs/images/dashboard.png)

You get the game server **and** a control panel you open in your browser. Nothing to compile, no config files to hunt for: change three values, run one command, and manage everything from the panel.

## What the portal does

| | |
|---|---|
| **Dashboard** | Server status, uptime, players online, live CPU and RAM use, next and last backup, recent activity. Start, stop and restart buttons. See the game version and choose another (stable, Build 41…). Change the server's RAM and CPU cores. "New version" notice with an **Update now** button for the portal. |
| **Players** | Who is online and for how long, total play time, sessions, last seen. Kick, ban, unban and change roles. |
| **Mods** | Paste a Steam Workshop link: the portal finds the mod's name and Mod IDs, warns you about Build 41-only mods, and writes everything in the right Build 42 format. Reorder, turn on/off, check for updates. |
| **Server & World** | Every option of the server `.ini` and the world `SandboxVars.lua`, with switches, menus and search. Undo before restarting. |
| **Console & logs** | Run any server command. Live log with filters (connections, warnings, errors) and the noise hidden. |
| **Files** | Browse the server's folder and the backups: open and edit text files (a `.bak` copy is kept), upload, download, rename, delete, new folders. Nothing else on the computer can be reached. |
| **Backups** | One-click backups, automatic backups on a schedule, download, and safe restore (it stops the server, keeps a safety copy, restores, and starts it again). |
| **Safe by design** | Password set on first launch, brute-force lock-out, CSRF protection, and a "docker guard" so the panel can only manage the game server container — nothing else on your computer. |
| **English & Spanish** | Switch language at any time. Works on phones too. |

![Players](docs/images/players.png)

## Quick start

You need a 64-bit Intel/AMD computer (the Project Zomboid server does not run on ARM), 8 GB of RAM or more, and Docker.

### Linux (one command)

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/install.sh)
```

It installs Docker if it is missing (it asks first), creates strong passwords and starts everything.

### ZimaOS / CasaOS, Windows, or by hand

1. Download [`docker-compose.yml`](docker-compose.yml).
2. Change the three values marked `>>> CHANGE <<<` (server name, admin password, RCON password).
3. Start it: `docker compose up -d` — or, on ZimaOS, **App Store → Custom install → Import** and paste the file.

Step by step for each system: **[docs/en/INSTALL.md](docs/en/INSTALL.md)**.

### Then

1. Open **`http://<your-computer's-IP>:8090`** and create the portal password.
2. Wait 5–10 minutes the first time: the server downloads and creates the world (watch it in **Console & logs**).
3. In the game: **Join → Add server →** your IP, port **16261**.
4. For friends outside your home, forward **16261/udp** and **16262/udp** on your router. **Never** forward 8090.

## How it fits together

```
┌──────────────┐  RCON + files   ┌──────────────────┐
│    portal    │ ───────────────▶│  zomboid-server  │ ◀── players (16261-16262/udp)
│ (port 8090)  │                 └──────────────────┘
└──────┬───────┘
       │ only "look / stop / start zomboid-server"
┌──────▼───────┐
│ docker-guard │ ──▶ Docker (read-only, filtered)
└──────────────┘
```

* **zomboid-server** — the game, using [Danixu's dedicated server image](https://github.com/Danixu/project-zomboid-server-docker).
* **portal** — this project (Python/Flask). It reads the server name and RCON password from the game container by itself.
* **updater** — [Watchtower](https://github.com/nicholas-fedor/watchtower) (maintained fork). It does nothing by itself: when you press **Update now** it downloads the new portal image and restarts only the portal. No open ports; optional (delete its block if you do not want it).
* **docker-guard** — [wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy), configured so the portal can only inspect, read the CPU/RAM use of, stop, start and set the CPU limit of the game container.

## Documentation

* [Install](docs/en/INSTALL.md) — ZimaOS/CasaOS, Linux, Windows, router ports, first login
* [Configuration](docs/en/CONFIGURATION.md) — every value in the compose file, ports, RAM, time zone, Build 41
* [Mods](docs/en/MODS.md) · [Backups](docs/en/BACKUPS.md) · [Security](docs/en/SECURITY.md) · [Updating](docs/en/UPDATING.md)
* [Troubleshooting](docs/en/TROUBLESHOOTING.md) — the server does not appear, "No answer", mods do not load…
* [Development](docs/en/DEVELOPMENT.md) — run the portal locally with a fake server, tests, releases

## Credits

* Game server image: [Danixu/project-zomboid-server-docker](https://github.com/Danixu/project-zomboid-server-docker)
* Docker guard: [wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy)
* Fonts: Inter, Space Grotesk and JetBrains Mono (SIL Open Font License), bundled so the portal works offline.

Project Zomboid is a game by The Indie Stone. This project is not affiliated with The Indie Stone or Valve.

## License

[MIT](LICENSE)
