# zomboid-portal

**Un servidor dedicado de Project Zomboid con un panel web fácil de usar, en un solo `docker-compose.yml`.**

[English](README.md) · [Instalación](docs/es/INSTALACION.md) · [Configuración](docs/es/CONFIGURACION.md) · [Mods](docs/es/MODS.md) · [Backups](docs/es/BACKUPS.md) · [Seguridad](docs/es/SEGURIDAD.md) · [Actualizar](docs/es/ACTUALIZAR.md) · [Problemas](docs/es/PROBLEMAS.md)

![Panel](docs/images/dashboard-es.png)

Obtienes el servidor del juego **y** un panel de control que abres en el navegador. No hay que compilar nada ni buscar archivos de configuración: cambias tres valores, ejecutas un comando y manejas todo desde el panel.

## Qué hace el portal

| | |
|---|---|
| **Panel** | Estado del servidor, tiempo encendido, jugadores en línea, uso de CPU y RAM en vivo, próximo y último backup, actividad reciente. Botones Arrancar, Detener y Reiniciar. Ve la versión del juego y elige otra (estable, Build 41…). Cambia la RAM y los núcleos del servidor. Aviso de versión nueva con botón **Actualizar ahora** para el portal. |
| **Jugadores** | Quién está conectado y desde hace cuánto, tiempo total, sesiones, última vez. Expulsar, banear, desbanear y cambiar roles. |
| **Mods** | Pega un enlace del Steam Workshop: el portal encuentra el nombre y los Mod IDs, te avisa si el mod es solo de la 41 y escribe todo en el formato correcto de la 42. Ordenar, activar/desactivar, buscar actualizaciones. |
| **Servidor y Mundo** | Todas las opciones del `.ini` y del `SandboxVars.lua`, con interruptores, menús y buscador. Deshacer antes de reiniciar. |
| **Consola y logs** | Ejecuta cualquier comando. Log en vivo con filtros (conexiones, avisos, errores) y sin el ruido. |
| **Archivos** | Recorre la carpeta del servidor y la de backups: abre y edita archivos de texto (queda una copia `.bak`), sube, descarga, cambia nombres, borra y crea carpetas. No se puede llegar a nada más del equipo. |
| **Backups** | Backups con un clic, automáticos por horario, descarga y restauración segura (detiene el servidor, guarda una copia de seguridad, restaura y lo vuelve a encender). |
| **Seguro** | Contraseña creada al primer inicio, bloqueo por intentos fallidos, protección CSRF y un "portero" de Docker para que el panel solo pueda manejar el contenedor del juego, nada más de tu equipo. |
| **Inglés y español** | Cambia el idioma cuando quieras. Funciona también en el teléfono. |

## Inicio rápido

Necesitas un equipo de 64 bits Intel/AMD (el servidor de Project Zomboid no funciona en ARM), 8 GB de RAM o más, y Docker.

### Linux (un comando)

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/install.sh)
```

Instala Docker si falta (pregunta antes), crea contraseñas seguras y arranca todo.

### ZimaOS / CasaOS, Windows, o a mano

1. Descarga [`docker-compose.yml`](docker-compose.yml).
2. Cambia los tres valores marcados `>>> CHANGE <<<` (nombre del servidor, contraseña de admin, contraseña RCON).
3. Arráncalo: `docker compose up -d`. En ZimaOS: **App Store → Instalación personalizada → Importar** y pega el archivo.

Paso a paso para cada sistema: **[docs/es/INSTALACION.md](docs/es/INSTALACION.md)**.

### Después

1. Abre **`http://<IP-de-tu-equipo>:8090`** y crea la contraseña del portal.
2. Espera 5–10 minutos la primera vez: el servidor descarga y crea el mundo (míralo en **Consola y logs**).
3. En el juego: **Unirse → Agregar servidor →** tu IP, puerto **16261**.
4. Para amigos fuera de tu casa, abre en el router **16261/udp** y **16262/udp**. **Nunca** abras el 8090.

## Cómo encaja todo

* **zomboid-server**: el juego, con la [imagen de Danixu](https://github.com/Danixu/project-zomboid-server-docker).
* **portal**: este proyecto (Python/Flask). Lee solo el nombre del servidor y la contraseña RCON del contenedor del juego.
* **updater** (actualizador): [Watchtower](https://github.com/nicholas-fedor/watchtower) (versión mantenida). No hace nada solo: al pulsar **Actualizar ahora** descarga la imagen nueva del portal y reinicia solo el portal. Sin puertos abiertos; es opcional (borra su bloque si no lo quieres).
* **docker-guard**: [wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy), configurado para que el portal solo pueda ver, leer el uso de CPU/RAM, detener, arrancar y poner el límite de CPU del contenedor del juego.

## Documentación

* [Instalación](docs/es/INSTALACION.md): ZimaOS/CasaOS, Linux, Windows, puertos del router, primer inicio
* [Configuración](docs/es/CONFIGURACION.md): cada valor del compose, puertos, RAM, zona horaria, Build 41
* [Mods](docs/es/MODS.md) · [Backups](docs/es/BACKUPS.md) · [Seguridad](docs/es/SEGURIDAD.md) · [Actualizar](docs/es/ACTUALIZAR.md)
* [Problemas frecuentes](docs/es/PROBLEMAS.md): el servidor no aparece, "Sin respuesta", los mods no cargan…
* [Desarrollo](docs/en/DEVELOPMENT.md) (en inglés)

## Créditos

* Imagen del servidor: [Danixu/project-zomboid-server-docker](https://github.com/Danixu/project-zomboid-server-docker)
* Portero de Docker: [wollomatic/socket-proxy](https://github.com/wollomatic/socket-proxy)
* Letras: Inter, Space Grotesk y JetBrains Mono (SIL Open Font License), incluidas para que el portal funcione sin internet.

Project Zomboid es un juego de The Indie Stone. Este proyecto no está afiliado a The Indie Stone ni a Valve.

## Licencia

[MIT](LICENSE)
