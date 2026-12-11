# Mods

[← README](../../README.es.md) · [English](../en/MODS.md)

## Agregar un mod

1. Busca el mod en el [Steam Workshop](https://steamcommunity.com/app/108600/workshop/) y copia su dirección (o solo su número, la parte de `id=`).
2. En el portal entra a **Mods**, pégalo y dale a **Buscar**.
3. Revisa la tarjeta:
   * **Mod IDs**: el portal los lee de la descripción del Workshop. Desmarca los que no quieras (algunos mods traen varias variantes). Si la descripción no dice ninguno, escríbelos tú.
   * **Build 42 / Solo B41**: sale de las etiquetas del Workshop. Los mods solo de la 41 pueden impedir que un servidor de la 42 arranque.
   * **Mapa**: los mods de mapa necesitan además la carpeta del mapa; el portal la agrega cuando la descripción la dice.
4. Dale a **Agregar al servidor** y luego a **Aplicar y reiniciar**.

Aplicar hace esto, en orden: un backup de seguridad → detiene el servidor → escribe `Mods=`, `WorkshopItems=` y `Map=` en el `.ini` → arranca el servidor. El servidor descarga los mods en ese arranque, así que **el primer arranque con mods nuevos tarda más**. Los jugadores descargan los mods solos al entrar.

## Orden de carga, apagar, quitar

* **Flechas**: cambian el orden de carga (algunos mods tienen que cargar después de otros; su página del Workshop lo dice).
* **Interruptor**: apaga un mod sin perderlo.
* **Papelera**: lo quita. Los objetos de ese mod pueden desaparecer del mundo.

Los cambios esperan a que le des a **Aplicar y reiniciar**.

## Actualizaciones

**Buscar actualizaciones** le pregunta a Steam qué mods cambiaron. Un reinicio descarga las versiones nuevas (el servidor revisa el Workshop al arrancar).

## El formato que escribe el portal

En la 42, cada Mod ID lleva una barra invertida delante (`Mods=\ModA;\ModB`); la 41 va sin barra. El portal detecta la versión del servidor en su log y escribe la correcta. El mapa base `Muldraugh, KY` siempre va de último en `Map=`.

## Problemas

* **"SELF_MANAGED_MODS no está en true"**: el contenedor del juego borra la lista de mods en cada arranque. Pon `SELF_MANAGED_MODS: "true"` en `docker-compose.yml` y ejecuta `docker compose up -d`.
* **El servidor no arranca después de agregar un mod**: apaga el último mod, **Aplicar y reiniciar**, y mira **Consola y logs → Errores**. Siempre puedes restaurar el backup de seguridad que se hizo antes de aplicar.
* **Expulsa a los jugadores al entrar**: casi siempre es un mod de la 41 en un servidor de la 42, o un mod que necesita otro ("Required items" en su página del Workshop). Agrega también el mod requerido.
* **"No se llega a Steam"**: el contenedor del portal necesita internet para buscar los mods.
