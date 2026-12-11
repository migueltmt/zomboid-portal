# Actualizar

[← README](../../README.es.md) · [English](../en/UPDATING.md)

## Todo (portal, portero y servidor del juego)

En la carpeta del `docker-compose.yml`:

```bash
docker compose pull
docker compose up -d
```

Tu mundo, configuración, jugadores y backups se conservan: viven en volúmenes de Docker, no dentro de los contenedores.

En ZimaOS desde el panel: abre la app y usa **Actualizar**, o ejecuta los dos comandos en la terminal.

> Haz un backup antes de actualizar el servidor del juego (**Backups → Crear backup ahora**). Las actualizaciones grandes del juego pueden cambiar los archivos del mundo.

## Solo el juego

Las versiones nuevas del juego llegan como versiones nuevas de la imagen del servidor:

```bash
docker compose pull zomboid
docker compose up -d zomboid
```

La imagen también tiene la opción `FORCEUPDATE` para actualizar los archivos del juego al arrancar; mira la [documentación de la imagen](https://github.com/Danixu/project-zomboid-server-docker#environment-variables).

## Solo el portal

```bash
docker compose pull portal
docker compose up -d portal
```

## Un `docker-compose.yml` más nuevo

Las versiones nuevas de este proyecto pueden cambiar el compose. Compara el tuyo con el [nuevo](../../docker-compose.yml), copia tus tres valores (`SERVERNAME`, `ADMINPASSWORD`, `RCONPASSWORD`) y cualquier cambio que hayas hecho, y ejecuta `docker compose up -d`. Las notas de cada versión dicen cuándo hace falta.
