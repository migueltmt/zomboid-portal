# Development

[← README](../../README.md)

## Layout

```
docker-compose.yml        the all-in-one stack
install.sh                Linux installer
portal/
  Dockerfile              the portal image (python:3.12-slim + gunicorn)
  zportal/                the Flask app
    server.py             discovery (name, RCON password, address) + RCON client
    dockerapi.py          talks to the docker guard
    control.py            safe stop / start / restart
    players.py            join/leave tracking, sessions, roles from the game's database
    options.py            .ini / SandboxVars.lua parsing and editing
    mods.py               Steam Workshop lookup and Mods=/WorkshopItems=/Map= lines
    backups.py            backups, restore, schedule
    jobs.py               background tasks with progress
    security.py           first-run password, login lock-out, CSRF, headers
    i18n.py               English and Spanish texts, date formatting
    templates/, static/   the interface (no build step; fonts bundled)
  tests/                  pytest suite + fake RCON server + fake docker guard
```

## Run it locally with a fake server

```bash
cd portal
pip install -r requirements.txt
python tests/devserver.py        # http://127.0.0.1:8099
```

A fake game server (RCON) and a fake docker guard answer like the real ones, with three players online.

## Tests

```bash
pip install pytest
python -m pytest -q portal/tests
```

GitHub Actions runs them on every push, plus `docker compose config` and `shellcheck install.sh`.

## Releases

Every push to `main` publishes `ghcr.io/migueltmt/zomboid-portal:latest` (amd64 + arm64). A tag `v1.2.3` also publishes `1.2.3` and `1.2`. Bump `VERSION` in `portal/zportal/config.py`.

For each new version: add its section to `CHANGELOG.md` (English and Spanish), update `VERSION` and `config.VERSION`, and copy the changelog into the portal with `cp CHANGELOG.md portal/zportal/changelog.md` (the Versions page reads that copy; a test fails if they differ).

> The first time the image is published, GitHub makes the package **private**. Open the package page (your profile → Packages → zomboid-portal → Package settings) and change its visibility to **Public**, otherwise `docker compose pull` fails for everyone else.

## Translations

Add a language by adding a dictionary to `TEXTS` and an entry to `LANGS` in `i18n.py`. Missing keys fall back to English.
