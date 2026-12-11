# Install

[← README](../../README.md) · [Español](../es/INSTALACION.md)

## What you need

* A computer that stays on: **64-bit Intel/AMD (x86_64)**. The Project Zomboid server does not run on ARM (Raspberry Pi, Apple M1-M4 without emulation).
* **RAM:** 8 GB or more is comfortable (the game uses about 4 GB for a few players).
* **Disk:** about 10 GB for the server, plus room for the world and backups.
* **Docker** with the `docker compose` command. The Linux installer can install it for you.

Pick your system:

* [ZimaOS / CasaOS](#zimaos--casaos)
* [Linux (Ubuntu, Debian, Fedora…)](#linux)
* [Windows](#windows)
* [macOS](#macos) (only Intel Macs)

Then: [first start](#first-start) · [open the ports on your router](#play-from-outside-your-home) · [connect from the game](#connect-from-the-game)

---

## ZimaOS / CasaOS

### Option A — from the dashboard (no terminal)

1. Open [`docker-compose.zimaos.yml`](../../docker-compose.zimaos.yml) on GitHub and press **Copy raw file** (the copy icon). This version keeps everything in `/DATA/AppData/zomboid-portal/` (`server/`, `portal/`, `backups/`), so you see the world, settings and backups in the **Files** app.
2. In ZimaOS open **App Store**, then **Custom install** (top right) and choose **Import** (the "Docker Compose" tab).
3. Paste the file.
4. Change the three values marked `>>> CHANGE <<<`:
   * `SERVERNAME` — your server's name, letters and numbers only (example: `FriendsServer`).
   * `ADMINPASSWORD` — the password of the in-game `admin` account. Make it long.
   * `RCONPASSWORD` — any long random text. You never type it; the portal uses it.
5. Press **Install** and wait until the three apps are running.

> **Important:** after importing, check that ZimaOS did **not** add `network_mode: bridge` to the services. If it did, delete those lines: the project needs its own networks (`zomboid` and `guard`) for the portal to reach the server and the docker guard. If the panel later says "No Docker access", see [Troubleshooting](TROUBLESHOOTING.md#no-docker-access).

### Option B — from the ZimaOS terminal (SSH)

ZimaOS is Linux, so the installer works there too. Open a terminal (Settings → SSH, or the web terminal) and run the [Linux](#linux) command. On ZimaOS it installs in `/DATA/AppData/zomboid-portal/` with the data in normal folders (`server/`, `portal/`, `backups/`) that you see in the **Files** app. To update later:

```bash
cd /DATA/AppData/zomboid-portal
sudo docker compose pull
sudo docker compose up -d
```

Installed this way, the apps are not listed in the ZimaOS App Store, but they run the same.

---

## Linux

### One command (recommended)

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/install.sh)
```

The installer:

1. Checks Docker. If it is missing, asks to install it with Docker's official script.
2. Creates `~/zomboid-portal/` with the `docker-compose.yml`.
3. Asks for the server name, creates a strong admin password (or uses yours) and a random RCON password, and picks the RAM based on your computer.
4. Downloads and starts everything.

Your admin password is saved in `~/zomboid-portal/credentials.txt` (only your user can read it).

No questions (for scripts):

```bash
SERVER_NAME=MyServer ADMIN_PASSWORD='a long password' ZP_YES=1 bash install.sh
```

### By hand

```bash
mkdir ~/zomboid-portal && cd ~/zomboid-portal
curl -fsSLO https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/docker-compose.yml
nano docker-compose.yml          # change the 3 values marked >>> CHANGE <<<
docker compose up -d
```

If Docker is not installed: `curl -fsSL https://get.docker.com | sudo sh`, then `sudo usermod -aG docker $USER` and log out and back in.

---

## Windows

1. Install **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** and start it (it asks to enable WSL 2: say yes and restart).
2. Create a folder, for example `C:\zomboid-portal`.
3. Save [`docker-compose.yml`](../../docker-compose.yml) in that folder (on GitHub: **Download raw file**).
4. Open it with Notepad and change the three values marked `>>> CHANGE <<<`.
5. Open **PowerShell** in that folder (Shift + right click → *Open PowerShell window here*) and run:

   ```powershell
   docker compose up -d
   ```

6. Allow Docker through the Windows firewall if it asks.

> With Docker Desktop on Windows the first start is slower (the game files go through WSL). This is normal.

## macOS

Only Intel Macs can run the Project Zomboid server. Install Docker Desktop and follow the Windows steps with the Terminal app.

---

## First start

1. Find your computer's IP on your home network:
   * Linux / ZimaOS: `hostname -I` (the first number, like `192.168.1.50`)
   * Windows: `ipconfig` → *IPv4 Address*
2. Open **`http://<IP>:8090`** in your browser.
3. The portal asks you to **create its password** (10 characters or more). This is the password of the panel, not of the game.
4. The game server needs **5–10 minutes the first time**: it downloads the game and creates the world. Watch **Console & logs** until you see `SERVER STARTED`. The Dashboard turns **Online**.

## Play from outside your home

Your friends need two ports forwarded on your router to the server computer's IP:

| Port | Protocol |
|---|---|
| 16261 | UDP |
| 16262 | UDP |

Look for "Port forwarding", "NAT" or "Virtual server" in your router's page. Give the server computer a fixed IP (a "DHCP reservation") so the forwarding keeps working.

**Never forward 8090** (the portal). To use the portal away from home, use a VPN such as [Tailscale](https://tailscale.com/) — see [Security](SECURITY.md).

## Connect from the game

1. Start Project Zomboid. Use the same version as the server (the normal branch is Build 42).
2. **Join → Add server** (or *Favorites*):
   * **IP:** your computer's IP from home, or your public IP (see [whatismyip.com](https://www.whatismyip.com/)) from outside.
   * **Port:** `16261`
   * **Username / password:** anything you like the first time; the account is created when you join. Use `admin` and your `ADMINPASSWORD` for the admin account.
3. Press **Join**.

> From inside your home, your public IP often does not work even when everything is right (many routers do not allow it). Use the local IP at home.

Next: [Configuration](CONFIGURATION.md) · [Mods](MODS.md) · [Backups](BACKUPS.md)
