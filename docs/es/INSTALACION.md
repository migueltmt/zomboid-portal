# Instalación

[← README](../../README.es.md) · [English](../en/INSTALL.md)

## Qué necesitas

* Un equipo que quede encendido: **64 bits Intel/AMD (x86_64)**. El servidor de Project Zomboid no funciona en ARM (Raspberry Pi, Mac M1–M4 sin emulación).
* **RAM:** 8 GB o más va bien (el juego usa unos 4 GB con pocos jugadores).
* **Disco:** unos 10 GB para el servidor, más espacio para el mundo y los backups.
* **Docker** con el comando `docker compose`. El instalador de Linux lo puede instalar por ti.

Elige tu sistema:

* [ZimaOS / CasaOS](#zimaos--casaos)
* [Linux (Ubuntu, Debian, Fedora…)](#linux)
* [Windows](#windows)
* [macOS](#macos) (solo Mac con Intel)

Después: [primer inicio](#primer-inicio) · [abrir puertos en el router](#jugar-desde-fuera-de-tu-casa) · [conectarse desde el juego](#conectarse-desde-el-juego)

---

## ZimaOS / CasaOS

### Opción A: desde el panel (sin terminal)

1. Abre [`docker-compose.zimaos.yml`](../../docker-compose.zimaos.yml) en GitHub y dale a **Copy raw file** (el icono de copiar). Esta versión guarda todo en `/DATA/AppData/zomboid-portal/` (`server/`, `portal/`, `backups/`), así ves el mundo, la configuración y los backups en la app **Archivos**.
2. En ZimaOS abre **App Store**, luego **Instalación personalizada** (arriba a la derecha) y elige **Importar** (pestaña "Docker Compose").
3. Pega el archivo.
4. Cambia los tres valores marcados `>>> CHANGE <<<`:
   * `SERVERNAME`: nombre del servidor, solo letras y números (ejemplo: `ServidorAmigos`).
   * `ADMINPASSWORD`: contraseña de la cuenta `admin` dentro del juego. Que sea larga.
   * `RCONPASSWORD`: cualquier texto largo al azar. Nunca lo escribes tú; lo usa el portal.
5. Dale a **Instalar** y espera a que las tres apps estén encendidas.

> **Importante:** después de importar, revisa que ZimaOS **no** haya agregado `network_mode: bridge` a los servicios. Si lo agregó, borra esas líneas: el proyecto necesita sus propias redes (`zomboid` y `guard`) para que el portal llegue al servidor y al portero. Si luego el panel dice "Sin acceso a Docker", mira [Problemas](PROBLEMAS.md#sin-acceso-a-docker).

### Opción B: desde la terminal de ZimaOS (SSH)

ZimaOS es Linux, así que el instalador también funciona. Abre una terminal (Ajustes → SSH, o la terminal web) y ejecuta el comando de [Linux](#linux). En ZimaOS se instala en `/DATA/AppData/zomboid-portal/` con los datos en carpetas normales (`server/`, `portal/`, `backups/`) que ves en la app **Archivos**. Para actualizar después:

```bash
cd /DATA/AppData/zomboid-portal
sudo docker compose pull
sudo docker compose up -d
```

Instalado así, las apps no salen en la tienda de ZimaOS, pero funcionan igual.

---

## Linux

### Un comando (recomendado)

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/install.sh)
```

El instalador:

1. Revisa Docker. Si falta, pregunta si lo instala con el script oficial de Docker.
2. Crea `~/zomboid-portal/` con el `docker-compose.yml`.
3. Pregunta el nombre del servidor, crea una contraseña de admin segura (o usa la tuya) y una contraseña RCON al azar, y elige la RAM según tu equipo.
4. Descarga y arranca todo.

Tu contraseña de admin queda en `~/zomboid-portal/credentials.txt` (solo tu usuario la puede leer).

Sin preguntas (para scripts):

```bash
SERVER_NAME=MiServidor ADMIN_PASSWORD='una clave larga' ZP_YES=1 bash install.sh
```

### A mano

```bash
mkdir ~/zomboid-portal && cd ~/zomboid-portal
curl -fsSLO https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/docker-compose.yml
nano docker-compose.yml          # cambia los 3 valores marcados >>> CHANGE <<<
docker compose up -d
```

Si no tienes Docker: `curl -fsSL https://get.docker.com | sudo sh`, luego `sudo usermod -aG docker $USER` y cierra y vuelve a abrir sesión.

---

## Windows

1. Instala **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** y ábrelo (pide activar WSL 2: acepta y reinicia).
2. Crea una carpeta, por ejemplo `C:\zomboid-portal`.
3. Guarda [`docker-compose.yml`](../../docker-compose.yml) en esa carpeta (en GitHub: **Download raw file**).
4. Ábrelo con el Bloc de notas y cambia los tres valores marcados `>>> CHANGE <<<`.
5. Abre **PowerShell** en esa carpeta (Mayús + clic derecho → *Abrir ventana de PowerShell aquí*) y ejecuta:

   ```powershell
   docker compose up -d
   ```

6. Si Windows lo pide, permite Docker en el firewall.

> Con Docker Desktop en Windows el primer arranque es más lento (los archivos del juego pasan por WSL). Es normal.

## macOS

Solo los Mac con Intel pueden correr el servidor de Project Zomboid. Instala Docker Desktop y sigue los pasos de Windows con la app Terminal.

---

## Primer inicio

1. Busca la IP de tu equipo en tu red de casa:
   * Linux / ZimaOS: `hostname -I` (el primer número, como `192.168.1.50`)
   * Windows: `ipconfig` → *Dirección IPv4*
2. Abre **`http://<IP>:8090`** en el navegador.
3. El portal te pide **crear su contraseña** (10 caracteres o más). Es la contraseña del panel, no la del juego.
4. El servidor necesita **5–10 minutos la primera vez**: descarga el juego y crea el mundo. Mira **Consola y logs** hasta que aparezca `SERVER STARTED`. El Panel se pone **En línea**.

## Jugar desde fuera de tu casa

Tus amigos necesitan dos puertos abiertos en el router hacia la IP del equipo del servidor:

| Puerto | Protocolo |
|---|---|
| 16261 | UDP |
| 16262 | UDP |

Búscalo como "Port forwarding", "Reenvío de puertos", "NAT" o "Servidor virtual" en la página del router. Dale al equipo del servidor una IP fija ("reserva DHCP") para que no deje de funcionar.

**Nunca abras el 8090** (el portal). Para usar el portal fuera de casa, usa una VPN como [Tailscale](https://tailscale.com/). Mira [Seguridad](SEGURIDAD.md).

## Conectarse desde el juego

1. Abre Project Zomboid con la misma versión que el servidor (la rama normal es la 42).
2. **Unirse → Agregar servidor** (o *Favoritos*):
   * **IP:** la IP local de tu equipo desde tu casa, o tu IP pública (mírala en [whatismyip.com](https://www.whatismyip.com/)) desde fuera.
   * **Puerto:** `16261`
   * **Usuario / contraseña:** los que quieras la primera vez; la cuenta se crea al entrar. Usa `admin` y tu `ADMINPASSWORD` para la cuenta de administrador.
3. Dale a **Unirse**.

> Desde dentro de tu casa, tu IP pública muchas veces no funciona aunque todo esté bien (muchos routers no lo permiten). Usa la IP local en casa.

Siguiente: [Configuración](CONFIGURACION.md) · [Mods](MODS.md) · [Backups](BACKUPS.md)
