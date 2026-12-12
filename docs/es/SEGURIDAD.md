# Seguridad

[← README](../../README.es.md) · [English](../en/SECURITY.md)

## Lo más importante

1. **Abre en el router solo 16261/udp y 16262/udp**. Nunca el 8090 (el portal).
2. **Cambia `ADMINPASSWORD` y `RCONPASSWORD`** en `docker-compose.yml`. El Panel muestra un aviso rojo mientras sigan los valores de ejemplo.
3. Usa una **contraseña del portal larga** y distinta a las demás.
4. Para usar el portal fuera de casa, usa una VPN como [Tailscale](https://tailscale.com/) (también está como app de ZimaOS). Así es como estar en casa, sin abrir nada.

## Qué protege al portal

| Protección | Qué hace |
|---|---|
| Contraseña al primer inicio | Nadie puede usar el panel hasta que crees su contraseña; se guarda cifrada. |
| Bloqueo | 5 intentos fallidos desde la misma dirección la bloquean 15 minutos. |
| Tokens CSRF | Otra página web no puede apretar botones de tu panel por ti. |
| Sesiones | Caducan a las 12 horas; cambiar la contraseña cierra todas las sesiones. |
| Cabeceras de seguridad | El panel no se puede meter dentro de otras páginas; las páginas no se guardan en caché. |
| Página Archivos | Solo llega a dos carpetas: los datos del servidor y los backups. Se rechazan `..`, rutas absolutas y enlaces que apunten afuera; borrar un enlace nunca borra a lo que apunta. Al guardar un archivo queda una copia `.bak`. |
| Permisos mínimos | El contenedor no tiene permisos especiales de Linux salvo los tres necesarios para editar los archivos del servidor; `no-new-privileges`. |

## El actualizador

El contenedor `updater` necesita el socket completo de Docker (tiene que volver a crear el contenedor del portal), así que hay que tratarlo con cuidado. Está limitado así: no publica puertos y está en su propia red, compartida solo con el portal; responde solo con el token secreto (`install.sh` crea uno aleatorio); solo toca contenedores con la etiqueta `com.centurylinklabs.watchtower.enable=true`, que solo tiene el portal; no hace nada si el portal no se lo pide. ¿No lo quieres? Borra el bloque `updater` y las dos líneas `UPDATER_`: el Panel mostrará los dos comandos en vez del botón. El portal solo contacta con GitHub para leer un número de versión de una línea (pon `UPDATE_CHECK=0` para evitarlo).

## El portero de Docker

Para detener, arrancar y reiniciar el juego, mostrar su uso de CPU/RAM y limitar sus núcleos, el portal necesita Docker. Darle el socket de Docker directamente le daría el control de **todo el equipo**. En su lugar, el contenedor `docker-guard` ([wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy)) se pone en medio y deja pasar exactamente esto, y solo para el contenedor `zomboid-server`:

* verlo (`GET /containers/zomboid-server/json`)
* leer su uso de CPU y memoria en vivo (`GET …/stats`)
* detenerlo (`POST …/stop`)
* arrancarlo (`POST …/start`)
* cambiar sus límites de recursos (`POST …/update`), para la opción de núcleos. El update de Docker solo cambia límites como CPU, memoria y política de reinicio: no puede agregar carpetas, puertos ni permisos.

Todo lo demás (otros contenedores, crear contenedores, leer archivos del equipo) se rechaza. El portero no tiene internet ni acceso a tu red de casa (está en una red `internal` que solo comparte con el portal), corre con el disco en solo lectura y sin permisos especiales, y solo le responde al portal.

Si le cambias el nombre al contenedor del juego, cambia también las dos líneas `-allow…` del portero.

## RCON

El puerto RCON (27015) **no se publica**: solo el portal llega a él, dentro de la red privada de Docker del proyecto. Por eso no tienes que escribir nunca su contraseña.
