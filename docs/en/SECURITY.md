# Security

[← README](../../README.md) · [Español](../es/SEGURIDAD.md)

## The short version

1. **Forward only 16261/udp and 16262/udp** on your router. Never 8090 (the portal).
2. **Change `ADMINPASSWORD` and `RCONPASSWORD`** in `docker-compose.yml`. The Dashboard shows a red warning while the example values are still there.
3. Use a **long portal password**, different from the others.
4. To use the portal away from home, use a VPN such as [Tailscale](https://tailscale.com/) (also available as a ZimaOS app). Then it is as if you were at home, without opening anything.

## What protects the portal

| Protection | What it does |
|---|---|
| First-launch password | Nobody can use the panel until you create its password; it is stored hashed. |
| Lock-out | 5 failed logins from the same address lock it for 15 minutes. |
| CSRF tokens | Another web page cannot press buttons in your panel on your behalf. |
| Sessions | Expire after 12 hours; changing the password logs everyone out. |
| Security headers | The panel cannot be embedded in other sites; no caching of pages. |
| Files page | Reaches only two folders: the server's data and the backups. `..`, absolute paths and links that point outside are refused; deleting a link never deletes what it points to. Saving a file keeps a `.bak` copy. |
| Minimal container rights | All Linux capabilities are dropped except the three needed to edit the server's files; `no-new-privileges`. |

## The updater

The `updater` container needs the full Docker socket (it must re-create the portal container), so treat it with care. It is limited like this: it has no published ports and sits on its own network shared only with the portal; it answers only with the secret token (`install.sh` makes a random one); it is told to touch only containers with the label `com.centurylinklabs.watchtower.enable=true`, which only the portal has; it does nothing unless the portal asks. Do not want it? Delete the `updater` block and the two `UPDATER_` lines: the Dashboard then shows the two update commands instead of the button. The portal contacts GitHub only to read a one-line version number (set `UPDATE_CHECK=0` to stop that).

## The docker guard

To stop, start and restart the game, show its CPU/RAM use and limit its CPU cores, the portal needs Docker. Giving it the Docker socket directly would give it control of the **whole computer**. Instead, the `docker-guard` container ([wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy)) sits in between and allows exactly these requests, and only for the `zomboid-server` container:

* look at it (`GET /containers/zomboid-server/json`)
* read its live CPU and memory use (`GET …/stats`)
* stop it (`POST …/stop`)
* start it (`POST …/start`)
* change its resource limits (`POST …/update`), used for the CPU cores setting. Docker's update can only change limits such as CPU, memory and restart policy: it cannot add folders, ports or privileges.

Everything else (other containers, creating containers, reading files of the computer) is refused. The guard has no internet and no access to your home network (an `internal` network shared only with the portal), runs with a read-only file system and no capabilities, and only answers the portal.

If you rename the game container, change the two `-allow…` lines of the guard too.

## RCON

The RCON port (27015) is **not published**: only the portal can reach it, inside the project's private Docker network. That is why its password does not need to be typed by you.
