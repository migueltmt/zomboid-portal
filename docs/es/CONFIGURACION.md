# Configuración

[← README](../../README.es.md) · [English](../en/CONFIGURATION.md)

Casi todo se cambia **desde el portal** (Servidor, Mundo, Mods, Backups). El compose solo tiene lo que los contenedores necesitan para arrancar.

## Los valores de `docker-compose.yml`

### Servidor del juego (`zomboid`)

| Valor | Qué es | Ejemplo |
|---|---|---|
| `SERVERNAME` | Nombre del servidor y de sus archivos (`<nombre>.ini`, la carpeta del mundo). Letras, números, `-` y `_`. **Si lo cambias después, empieza un mundo nuevo** (el viejo queda guardado). | `ServidorAmigos` |
| `ADMINPASSWORD` | Contraseña de la cuenta `admin` dentro del juego. Se usa al crear el servidor la primera vez. | una contraseña larga |
| `RCONPASSWORD` | Contraseña con la que el portal manda comandos. No la escribes tú; el portal la lee del contenedor. | texto al azar |
| `MEMORY` | RAM inicial para el juego. `4096m` va bien hasta ~8 jugadores. Después de instalar, cámbiala desde el Panel (ver abajo). | `6144m` |
| `SELF_MANAGED_MODS` | Tiene que quedar en `"true"` para que el portal maneje los mods. | `"true"` |
| `TZ` | Zona horaria (para los logs). [Lista de zonas](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones). | `America/Santo_Domingo` |

La imagen acepta más opciones (puertos de Steam, Build 41, etc.): mira la [documentación de la imagen](https://github.com/Danixu/project-zomboid-server-docker#environment-variables).

### Portal (`portal`)

| Valor | Qué es |
|---|---|
| `TZ` | Zona horaria del horario de backups y de las horas que muestra el portal. Usa la misma que el servidor. |

Opcionales (normalmente no hacen falta): `PZ_SERVER_NAME`, `RCON_HOST`, `RCON_PORT` y `RCON_PASSWORD` fuerzan esos valores en vez de descubrirlos; `PLAYERS_POLL_SECONDS` (por defecto `30`) dice cada cuánto se revisa la lista de jugadores; `MAX_UPLOAD_MB` (por defecto `2048`) es lo máximo que se puede subir en Archivos.

Después de cambiar el compose, aplícalo con:

```bash
docker compose up -d
```

## RAM y núcleos de CPU (desde el Panel)

El Panel muestra el uso de CPU y RAM del servidor en vivo, y te deja cambiar:

* **RAM para el servidor** (de 2 GB hasta la RAM de tu equipo menos 2 GB). El juego reserva esa memoria al arrancar, así que el cambio **se aplica en el próximo reinicio**; el portal te ofrece reiniciar en ese momento.
* **Núcleos de CPU** (*Todos*, o de 1 hasta los núcleos de tu equipo). Es un límite de Docker y **cambia al instante**, sin reiniciar.

Cómo funciona: el compose arranca el juego con un pequeño envoltorio. Si existe el archivo `.portal/memory` en los datos del servidor (lo escribe el portal y solo tiene un valor como `6144m`), el envoltorio lo usa en lugar de `MEMORY`; cualquier otra cosa en ese archivo se ignora. El límite de CPU lo mantiene el portal: si el contenedor se recrea (por ejemplo con `docker compose up -d` y una imagen nueva), el portal vuelve a ponerlo en menos de un minuto.

Para volver al valor `MEMORY` del compose, borra `.portal/memory` de los datos del servidor y reinicia.

## Versión del juego y actualizaciones (desde el Panel)

Mira [Actualizar → Versión del juego](ACTUALIZAR.md#versión-del-juego). Por dentro el portal escribe archivos pequeños (`branch`, `update`, `memory`) en la carpeta `.portal` del servidor y el arranque del juego en `docker-compose.yml` los lee. RAM: el juego arranca con 1 GB (`MIN_MEMORY`) y puede crecer hasta el valor que elijas (`MAX_MEMORY`).

## Puertos

| Puerto | Lo usa | Cambiarlo |
|---|---|---|
| `16261/udp`, `16262/udp` | el juego | Si los cambias, cambia los dos lados (`"17261:17261/udp"`) **y** las variables `PORT`/`UDPPORT` de la imagen. Los jugadores usan el puerto nuevo. |
| `8090` | el portal | Cambia solo el lado izquierdo: `"9000:8080"` → el portal queda en `http://IP:9000`. |

## Dónde están los datos

Con `docker-compose.yml`, tres volúmenes de Docker guardan todo aunque se actualicen o recreen los contenedores (en ZimaOS, mira la sección siguiente):

| Volumen | Contenido |
|---|---|
| `zomboid_zomboid-data` | El mundo, `Server/<nombre>.ini`, `<nombre>_SandboxVars.lua`, cuentas de jugadores (`db/`), logs |
| `zomboid_portal-data` | Contraseña del portal (cifrada), historial de tiempo de jugadores, actividad, lista de mods, horario |
| `zomboid_zomboid-backups` | Los `.zip` de los backups |

Los ves con `docker volume ls`. Lo más fácil para sacar archivos es **Backups → Descargar** en el portal.

### Carpetas normales (ZimaOS)

En ZimaOS, el instalador y [`docker-compose.zimaos.yml`](../../docker-compose.zimaos.yml) usan carpetas normales:

| Carpeta | Contenido |
|---|---|
| `/DATA/AppData/zomboid-portal/server` | El mundo, la configuración, las cuentas de jugadores y los logs (los comparten el juego y el portal) |
| `/DATA/AppData/zomboid-portal/portal` | Contraseña del portal (cifrada), historial, actividad, lista de mods, horario |
| `/DATA/AppData/zomboid-portal/backups` | Los `.zip` de los backups |

En cualquier otro Linux también puedes pedirle carpetas al instalador: `ZP_FOLDERS=/ruta/a/la/carpeta bash install.sh`.

## Build 41 (legacy)

La imagen `latest` trae la 42 (la versión estable actual). Para un servidor de la 41, usa un tag de la 41 de la imagen (busca uno que empiece con `41.78` en sus [tags](https://hub.docker.com/r/danixu86/project-zomboid-dedicated-server/tags)) y dale su propio `SERVERNAME`. El portal detecta la versión en el log y escribe la lista de mods en el formato correcto para cada una.

## Idioma

Cada usuario puede cambiar entre English y Español abajo del menú. La primera vez, el portal sigue el idioma del navegador.

## Reinicios automáticos

Abre **Reinicios** en el menú, actívalo y elige las horas (24 horas, por ejemplo `04:00 16:00`) y los días. Las horas usan el `TZ` que pusiste en `docker-compose.yml`. Antes de cada reinicio se avisa a los jugadores en el chat del juego 30, 20, 15, 10, 5, 2 y 1 minuto antes, y luego 30 y 10 segundos antes (los avisos se pueden apagar). El reinicio guarda el mundo primero; también puedes agregar un backup. Se salta si el servidor está detenido y no se hace tarde si el portal estaba apagado u ocupado (backup, actualización, restauración) a esa hora. El resultado del último sale en la página y en la lista de actividad del Panel.
