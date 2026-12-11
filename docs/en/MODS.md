# Mods

[← README](../../README.md) · [Español](../es/MODS.md)

![Mods](../images/mods.png)

## Add a mod

1. Find the mod on the [Steam Workshop](https://steamcommunity.com/app/108600/workshop/) and copy its address (or just its number, the `id=` part).
2. In the portal go to **Mods**, paste it and press **Search**.
3. Check the card:
   * **Mod IDs** — the portal reads them from the Workshop description. Untick the ones you do not want (some mods ship several variants). If the description does not list any, type them yourself.
   * **Build 42 / Build 41 only** — from the Workshop tags. Build 41-only mods can stop a Build 42 server from starting.
   * **Map** — map mods also need the map folder; the portal adds it when the description lists it.
4. Press **Add to server**, then **Apply & restart**.

Applying does this, in order: a safety backup → stops the server → writes `Mods=`, `WorkshopItems=` and `Map=` in the server `.ini` → starts the server. The server downloads the mods during that start, so **the first start with new mods takes longer**. Players download the mods automatically when they join.

## Load order, turning off, removing

* **Arrows** — change the load order (some mods must load after others; their Workshop page says so).
* **Switch** — turn a mod off without losing it.
* **Trash** — remove it. Items from that mod may disappear from the world.

Changes wait until you press **Apply & restart**.

## Updates

**Check for updates** asks Steam which mods changed. A restart downloads the new versions (the server checks the Workshop when it starts).

## The format the portal writes

On Build 42, each Mod ID needs a backslash in front (`Mods=\ModA;\ModB`); Build 41 uses no backslash. The portal detects the server's version from its log and writes the right one. The base map `Muldraugh, KY` always goes last in `Map=`.

## Problems

* **"SELF_MANAGED_MODS is not true"** — the game container erases the mod list on every start. Set `SELF_MANAGED_MODS: "true"` in `docker-compose.yml` and run `docker compose up -d`.
* **The server does not start after adding a mod** — turn the last mod off, **Apply & restart**, and look at **Console & logs → Errors**. You can always restore the safety backup made before applying.
* **Players are kicked when they join** — usually a Build 41 mod on a Build 42 server, or a mod that needs another one ("Required items" on the Workshop page). Add the required mod too.
* **"Cannot reach Steam"** — the portal container needs internet to look mods up.
