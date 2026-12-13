# Changelog

Each version has a GitHub Release with these same notes. / Cada versión tiene su Release en GitHub con estas mismas notas.

## 1.7.0

**English:** new **Restarts** page: restart the server by itself at fixed times of the day, on the days you choose. The players get warnings in the game chat 30, 20, 15, 10, 5, 2 and 1 minute before, then 30 and 10 seconds before. Optional backup before restarting. The next restart shows on the page and on the Dashboard, and each automatic restart is written in the activity list. It is skipped if the server is stopped, and it is not run late if the portal was off or busy (backup, update, restore) at that time. Off by default. Just update the portal (no compose change).

**Español:** nueva página **Reinicios**: reinicia el servidor solo a horas fijas del día, en los días que elijas. Los jugadores reciben avisos en el chat del juego 30, 20, 15, 10, 5, 2 y 1 minuto antes, y luego 30 y 10 segundos antes. Backup opcional antes de reiniciar. El próximo reinicio sale en la página y en el Panel, y cada reinicio automático queda en la lista de actividad. Se salta si el servidor está detenido y no se hace tarde si el portal estaba apagado u ocupado (backup, actualización, restauración) a esa hora. Viene apagado. Solo actualiza el portal (el compose no cambia).

## 1.6.0

**English:** new **Versions** page in the menu: every version of the portal and what changed in it, in your language, with the installed one marked. When a newer version exists, its notes show as "Available" so you can read what it brings before pressing Update now. Just update the portal (no compose change).

**Español:** nueva página **Versiones** en el menú: todas las versiones del portal y lo que cambió en cada una, en tu idioma, con la instalada marcada. Cuando hay una versión más nueva, sus notas salen como "Disponible" para que leas qué trae antes de pulsar Actualizar ahora. Solo actualiza el portal (el compose no cambia).

## 1.5.2

**English:** Problems no longer reports "AdvancedAnimator … visitFileFailed" when the game only looks in a mod's optional folder that does not exist (for example `media/actiongroups` in CHOPPERS). That is normal and harmless. Missing *files* (like DAMN Lib's animation files) are still reported. Just update the portal.

**Español:** Problemas ya no avisa de "AdvancedAnimator … visitFileFailed" cuando el juego solo busca una carpeta opcional de un mod que no existe (por ejemplo `media/actiongroups` en CHOPPERS). Es normal e inofensivo. Los *archivos* que faltan (como los de animación de DAMN Lib) se siguen avisando. Solo actualiza el portal.

## 1.5.1

**English:** the game prints the admin password in clear text when it starts; the portal now hides passwords in the log viewer, in Problems and in "Copy report". Problems also checks three settings the game image warns about: **Soft Reset** turned on (it can crash the server), a server name with spaces or special characters (the admin account fails) and a mod list in the server's `.ini` that differs from the Mods page. The harmless "Sanitizing container name" message no longer shows as a problem. The mod screens now say a new mod may need a second restart. New guide notes: only UDP 16261 and 16262 are needed on Build 42 (8766/8767 are optional), `FORCESTEAMCLIENTSOUPDATE` for Workshop downloads, and turning off updates at every start for faster restarts. Just update the portal (no compose change).

**Español:** el juego imprime la contraseña de admin en texto claro al arrancar; el portal ahora esconde las contraseñas en el visor de logs, en Problemas y en "Copiar informe". Problemas también revisa tres ajustes de los que avisa la imagen del juego: **Soft Reset** activado (puede tumbar el servidor), un nombre de servidor con espacios o caracteres especiales (falla la cuenta admin) y una lista de mods en el `.ini` del servidor distinta a la de la página Mods. El mensaje inofensivo "Sanitizing container name" ya no sale como problema. Las pantallas de mods ahora dicen que un mod nuevo puede necesitar un segundo reinicio. Notas nuevas en la guía: en Build 42 solo hacen falta los puertos UDP 16261 y 16262 (8766/8767 son opcionales), `FORCESTEAMCLIENTSOUPDATE` para las descargas del Workshop y apagar las actualizaciones en cada arranque para reiniciar más rápido. Solo actualiza el portal (el compose no cambia).

## 1.5.0

**English:** new **Problems** page (menu, and an amber notice on the dashboard). It reads the log since the last server start, ignores the harmless Build 42 noise, groups the real errors and says which Workshop mod is probably behind each one (missing files, broken XML, missing required mod, Lua script errors, out of memory, Java crash). It also flags mods not made for Build 42 and a container that was killed or restarted by itself. Each mod problem has a "Turn this mod off" button, and "Copy report" gives plain text you can paste to a mod author. Just update the portal (no compose change).

**Español:** nueva página **Problemas** (en el menú, y un aviso ámbar en el panel). Lee el log desde el último arranque del servidor, ignora el ruido inofensivo de la Build 42, agrupa los errores de verdad y dice qué mod del Workshop es probablemente el culpable (archivos que faltan, XML roto, mod requerido que falta, errores de scripts Lua, falta de memoria, caída de Java). También avisa de mods que no son para Build 42 y de un contenedor que se cerró o se reinició solo. Cada problema de mod tiene un botón "Desactivar este mod", y "Copiar informe" da un texto para pasárselo al autor del mod. Solo actualiza el portal (el compose no cambia).

## 1.4.3

**English:** fixed "Internal Server Error" after adding a Workshop mod. Steam sends the mod's size and update time as text, and the Mods page tried to do maths on it. Mods already added keep working: the portal now reads those values safely. Just update the portal (no compose change).

**Español:** corregido el "Internal Server Error" al agregar un mod del Workshop. Steam manda el tamaño y la fecha de actualización del mod como texto y la página de Mods intentaba hacer cuentas con eso. Los mods que ya agregaste siguen funcionando: el portal ahora lee esos valores de forma segura. Solo actualiza el portal (el compose no cambia).

## 1.4.2

**English:** the "Hide noise" switch in Console & logs now also hides the harmless messages every Build 42 start prints (missing icons and sounds, map data warnings). Real errors still show.

**Español:** el interruptor "Ocultar ruido" de Consola y logs ahora también oculta los mensajes inofensivos que la Build 42 imprime en cada arranque (iconos y sonidos que faltan, avisos de datos del mapa). Los errores de verdad siguen saliendo.

## 1.4.1

**English:** fixed importing the compose file in ZimaOS ("invalid interpolation format"): the game's start-up script now lives in a file the portal keeps in the server's `.portal` folder, so `docker-compose.yml` has no `$` signs. **Upgrading from 1.4.0:** copy the new `docker-compose.yml` (only the `entrypoint:` of `zomboid` changed).

**Español:** corregido el error al importar el compose en ZimaOS ("invalid interpolation format"): el script de arranque del juego ahora es un archivo que el portal guarda en la carpeta `.portal` del servidor, así `docker-compose.yml` ya no tiene signos `$`. **Si vienes de la 1.4.0:** copia el `docker-compose.yml` nuevo (solo cambió el `entrypoint:` de `zomboid`).

## 1.4.0

**English**
- Dashboard: **Start**, **Stop** and **Restart** buttons (enabled according to the server's state, with confirmation).
- Dashboard: shows the **game version** (for example 42.22.2) and lets you choose the Steam branch (Stable, Build 41 or another one). A backup is made first; it applies on restart. Switch to update the game at every start.
- Dashboard: **new portal version notice** with an **Update now** button, powered by a new optional `updater` container (no open ports, only touches the portal).
- RAM: the game now starts with 1 GB and grows up to the chosen limit, so the meter shows real use instead of a fixed reservation. Labels now say "RAM in use / limit".
- `install.sh` creates the updater's random token. New `VERSION` file and `CHANGELOG.md`; releases are created automatically.
- **Upgrading from 1.3:** copy the new `docker-compose.yml` (see docs/en/UPDATING.md).

**Español**
- Panel: botones **Arrancar**, **Detener** y **Reiniciar** (se activan según el estado del servidor y piden confirmación).
- Panel: muestra la **versión del juego** (por ejemplo 42.22.2) y deja elegir la rama de Steam (Estable, Build 41 u otra). Antes se hace un backup; se aplica al reiniciar. Interruptor para actualizar el juego en cada arranque.
- Panel: **aviso de versión nueva del portal** con botón **Actualizar ahora**, con un contenedor `updater` nuevo y opcional (sin puertos abiertos, solo toca el portal).
- RAM: el juego arranca con 1 GB y crece hasta el límite elegido, así el medidor muestra el uso real y no una reserva fija. Los textos dicen "RAM en uso / límite".
- `install.sh` crea el token aleatorio del actualizador. Archivos nuevos `VERSION` y `CHANGELOG.md`; los releases se crean solos.
- **Si vienes de la 1.3:** copia el `docker-compose.yml` nuevo (mira docs/es/ACTUALIZAR.md).

## 1.3.0

**English:** new **Files** page: browse the server's folder and the backups, edit text files (a `.bak` copy is kept), upload, download, rename, delete and create folders. Nothing else on the computer can be reached.

**Español:** página nueva **Archivos**: ver la carpeta del servidor y los backups, editar archivos de texto (se guarda una copia `.bak`), subir, descargar, renombrar, borrar y crear carpetas. Nada más del equipo es accesible.

## 1.2.0

**English:** on ZimaOS the data lives in normal folders (`/DATA/AppData/zomboid-portal/{server,portal,backups}`) that show up in the Files app. `install.sh` detects ZimaOS; new `docker-compose.zimaos.yml`.

**Español:** en ZimaOS los datos están en carpetas normales (`/DATA/AppData/zomboid-portal/{server,portal,backups}`) que se ven en la app Archivos. `install.sh` detecta ZimaOS; nuevo `docker-compose.zimaos.yml`.

## 1.1.1

**English:** fixed "Internal Server Error / no secret key" on first start (two workers raced to create the key).

**Español:** corregido el "Internal Server Error / no secret key" en el primer arranque (dos procesos competían por crear la clave).

## 1.1.0

**English:** live CPU and RAM use on the Dashboard, and a card to change the server's RAM and CPU cores.

**Español:** uso de CPU y RAM en vivo en el Panel, y una tarjeta para cambiar la RAM y los núcleos de CPU del servidor.

## 1.0.0

**English:** first version: Project Zomboid Build 42 server + web control panel + docker guard in one compose, installer, English and Spanish docs.

**Español:** primera versión: servidor de Project Zomboid Build 42 + panel web + portero de Docker en un solo compose, instalador y documentación en inglés y español.
