# Backups

[← README](../../README.es.md) · [English](../en/BACKUPS.md)

Un backup es un `.zip` con el mundo, la configuración del servidor y las cuentas de jugadores. No hace falta detener el servidor: el portal guarda el mundo primero y luego lo copia.

## Tipos

| Tipo | Se hace cuando |
|---|---|
| **Manual** | Le das a **Crear backup ahora** (puedes ponerle una nota). |
| **Automático** | Según el horario. |
| **De seguridad** | Solo, justo antes de restaurar o de aplicar mods. |

Cada tipo tiene su propio **límite de copias**: los más viejos que pasen el límite se borran solos (`0` = guardar todos).

## Horario

**Backups → Backups automáticos**: cada N horas, o a horas fijas (`04:00, 16:00`) en la zona horaria del `TZ` del portal. Puede avisar a los jugadores en el chat antes de cada uno. Viene encendido (cada 6 horas, guardando 14).

## Restaurar

1. Dale a **Restaurar** en un backup y escribe la palabra de confirmación (`RESTAURAR` / `RESTORE`).
2. El portal: guarda y **detiene** el servidor → hace un **backup de seguridad** del estado actual → reemplaza el mundo, la configuración y las cuentas → **arranca** el servidor.
3. Mira el progreso en el recuadro de arriba. Lo jugado después de ese backup se pierde, pero queda en el backup de seguridad.

Restaurar necesita el portero de Docker (para detener y arrancar el servidor).

## Descargar y guardar copias en otro lado

**Descargar** te da el `.zip`. Guardar una copia en otro disco o en la nube te protege si falla el disco de este equipo.

## Restaurar a mano (sin el portal)

```bash
docker compose stop zomboid
docker run --rm -v zomboid_zomboid-data:/z -v "$PWD":/b alpine sh -c "cd /z && unzip -o /b/<backup>.zip"
docker compose start zomboid
```
