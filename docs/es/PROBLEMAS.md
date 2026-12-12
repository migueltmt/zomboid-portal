# Problemas frecuentes

[← README](../../README.es.md) · [English](../en/TROUBLESHOOTING.md)

Primero, mira qué está corriendo y sus logs, en la carpeta del `docker-compose.yml`:

```bash
docker compose ps
docker compose logs --tail 100 zomboid        # el juego
docker compose logs --tail 100 portal         # el portal
docker compose logs --tail 50 docker-guard    # el portero
```

## El portal no abre (`http://IP:8090`)

* ¿Está encendido? `docker compose ps` debe mostrar `zomboid-portal` como `running` / `healthy`.
* Usa la IP **local** del equipo y `http://` (no https).
* Puede que otra app use el puerto 8090: cambia `"8090:8080"` por `"9000:8080"` y abre `:9000`.
* En Windows, permite Docker Desktop en el firewall.

## El Panel dice "Sin respuesta" / "RCON no responde"

* **Primer arranque:** el servidor necesita 5–10 minutos (descarga + creación del mundo). Mira **Consola y logs** o `docker compose logs -f zomboid` hasta `SERVER STARTED`.
* **"wrong RCON password":** cambiaste `RCONPASSWORD` pero el servidor tiene la vieja en su `.ini`. Ejecuta `docker compose up -d` para que el contenedor arranque con el valor nuevo.
* **ZimaOS:** si al importar se agregó `network_mode: bridge`, quítalo (mira abajo).

## El servidor tiene errores o se cae: ¿qué mod es?

Abre **Problemas** en el menú (sale un número ámbar cuando se encontró algo). Lee el log desde el último arranque, esconde el ruido normal de la Build 42 y agrupa los errores de verdad. Cada tarjeta dice qué mod del Workshop es probablemente el culpable y ofrece **Desactivar este mod**; **Copiar informe** da un texto para mandárselo al autor del mod. Si el servidor sigue funcionando mientras un mod imprime errores (por ejemplo, archivos de animación que faltan) es un aviso, no una caída. Falta de memoria o caída de Java sale en rojo: sube la RAM en **Servidor**.

## Sin acceso a Docker

El Panel dice *Sin acceso a Docker* y Detener/Arrancar/Restaurar no funcionan.

* `docker compose ps`: ¿está corriendo `zomboid-docker-guard`? Si no, sus logs (`docker compose logs docker-guard`) dicen por qué.
* El portero y el portal tienen que compartir la red `guard`, y el portal se tiene que llamar `zomboid-portal` (el portero solo le responde a ese nombre).
* **ZimaOS/CasaOS:** después de importar desde el panel, revisa que los servicios no hayan quedado con `network_mode: bridge`. Con eso, los contenedores no se encuentran por nombre. Borra esas líneas (edita el compose de la app) y reinstala o actualiza.
* El contenedor del juego se tiene que llamar `zomboid-server`. Si le cambiaste el nombre, cambia las dos líneas `-allow…` del portero.

Todo lo demás del portal (jugadores, opciones, mods, consola, backups manuales) funciona sin el portero; solo detener/arrancar/restaurar lo necesitan.

## "Actualizar ahora" no hace nada / "el actualizador no responde"

Mira `docker ps`: `zomboid-updater` debe estar encendido. Su token debe ser el mismo texto en `UPDATER_TOKEN` (portal) y `WATCHTOWER_HTTP_API_TOKEN` (actualizador). Si anuncia versión nueva pero no cambia nada, la imagen nueva aún se está construyendo en GitHub: espera unos minutos. O actualiza a mano: `docker compose pull portal && docker compose up -d portal`.

## El medidor de RAM marca menos que el límite

Es normal: el juego arranca con 1 GB y crece hasta el límite que pusiste. Java se queda con lo que tomó, así que tras horas de juego el número se mantiene alto.

## Mis amigos no pueden entrar

* Desde fuera necesitan tu IP **pública** y el puerto 16261. Mírala en [whatismyip.com](https://www.whatismyip.com/).
* Abre **16261/udp y 16262/udp** hacia la IP local del equipo del servidor (y dale a ese equipo una IP fija).
* En Build 42 solo hacen falta esos dos puertos UDP. Si aun así el servidor no sale en la lista de Steam, puedes abrir también **8766/udp y 8767/udp** (guías viejas los piden). No abras rangos TCP para jugadores.
* La misma versión del juego que el servidor (rama normal de la 42, salvo que tengas un servidor de la 41).
* Algunos proveedores de internet usan CGNAT (no tienes una IP pública real): abrir puertos no puede funcionar. Pídele a tu proveedor una IP pública, o usa una VPN como Tailscale/ZeroTier con tus amigos.

## No puedo entrar desde mi casa con la IP pública

Es normal en muchos routers. En casa usa la IP local (`192.168.x.x`).

## Los mods no cargan

Mira [Mods → Problemas](MODS.md#problemas).

## Los mods no bajan, o falta un mod nuevo

La imagen del juego instala un mod nuevo en el **segundo** arranque después de agregarlo, así que si falta un mod tras "Aplicar y reiniciar", reinicia una vez más. Si las descargas del Workshop siguen fallando, agrega `FORCESTEAMCLIENTSOUPDATE: "1"` en el `environment:` del servicio `zomboid` en `docker-compose.yml`, ejecuta `docker compose up -d` y quítalo cuando los mods bajen (el autor de la imagen dice que no se deje puesto si todo funciona).

## Los reinicios tardan mucho

Cada arranque revisa en Steam si hay una actualización del juego. En el **Panel**, en la tarjeta de la versión del juego, apaga **Actualizaciones** (baja la versión más nueva en cada arranque) y actualiza solo cuando quieras.

## El servidor se reinicia solo o va muy lento

* Falta RAM: súbela en el Panel (*Recursos del servidor*) y reinicia, y revisa que el equipo la tenga libre.
* Muchos mods o jugadores: 6–8 GB.

## Los tiempos de los jugadores se ven raros

El portal cuenta el tiempo revisando la lista de jugadores cada 30 segundos, desde que se instaló. El tiempo jugado con el portal apagado no se cuenta.

## Empezar de cero (¡borra el mundo!)

```bash
docker compose down -v      # -v borra los volúmenes: mundo, datos del portal y BACKUPS
docker compose up -d
```

Descarga antes los backups que quieras guardar.
