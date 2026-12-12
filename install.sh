#!/usr/bin/env bash
# zomboid-portal installer for Linux (Ubuntu, Debian, Fedora, ZimaOS shell, Raspberry-like x86 boxes...).
#
#   bash <(curl -fsSL https://raw.githubusercontent.com/migueltmt/zomboid-portal/main/install.sh)
#
# What it does, step by step (it asks before changing anything important):
#   1. Checks that Docker is installed. If not, offers to install it with Docker's official script.
#   2. Creates a folder (default: ~/zomboid-portal) with the docker-compose.yml.
#   3. Asks for the server name and creates strong random passwords.
#   4. Downloads everything and starts the server and the portal.
#
# No questions mode:  SERVER_NAME=MyServer ADMIN_PASSWORD=... ZP_YES=1 bash install.sh
set -euo pipefail

REPO_RAW="https://raw.githubusercontent.com/migueltmt/zomboid-portal/main"
DIR="${ZP_DIR:-$HOME/zomboid-portal}"
YES="${ZP_YES:-0}"
DRY="${ZP_DRY_RUN:-0}"
# Folder this script is in (to use the docker-compose.yml next to it, when run from a clone of the repo)
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"

bold=$'\e[1m'; green=$'\e[32m'; yellow=$'\e[33m'; red=$'\e[31m'; off=$'\e[0m'
say()  { printf '%s\n' "${bold}==>${off} $*"; }
ok()   { printf '%s\n' "${green}✔${off} $*"; }
warn() { printf '%s\n' "${yellow}!${off} $*"; }
die()  { printf '%s\n' "${red}✘ $*${off}" >&2; exit 1; }

# Questions are read from the terminal, so "bash <(curl ...)" works too.
ask() { # ask "Question" "default" -> prints the answer
  local q="$1" def="${2:-}" ans=""
  if [ "$YES" = "1" ] || [ ! -r /dev/tty ]; then printf '%s' "$def"; return; fi
  if [ -n "$def" ]; then printf '%s [%s]: ' "$q" "$def" > /dev/tty; else printf '%s: ' "$q" > /dev/tty; fi
  IFS= read -r ans < /dev/tty || true
  printf '%s' "${ans:-$def}"
}
yes_no() { # yes_no "Question" -> 0 for yes
  local a; a="$(ask "$1 (y/n)" "y")"; [[ "$a" =~ ^[YySs] ]]
}
random_text() { # random letters and digits
  LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c "${1:-24}" || true
}

echo
echo "${bold}zomboid-portal installer${off} — Project Zomboid server + web control panel"
echo

[ "$(uname -s)" = "Linux" ] || die "This script is for Linux. On Windows or macOS, follow docs/en/INSTALL.md (Docker Desktop)."
case "$(uname -m)" in
  x86_64|amd64) ;;
  *) die "The Project Zomboid server needs a 64-bit Intel/AMD (x86_64) computer. This one is $(uname -m)." ;;
esac

SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  if command -v sudo >/dev/null 2>&1; then SUDO="sudo"; else SUDO=""; fi
fi

# --- 1. Docker -----------------------------------------------------------------
if ! command -v docker >/dev/null 2>&1; then
  warn "Docker is not installed."
  if yes_no "Install Docker now with Docker's official script (get.docker.com)?"; then
    command -v curl >/dev/null 2>&1 || die "curl is needed to install Docker. Install curl and run this again."
    [ "$DRY" = "1" ] || curl -fsSL https://get.docker.com | $SUDO sh
    [ "$DRY" = "1" ] || $SUDO systemctl enable --now docker 2>/dev/null || true
    ok "Docker installed."
  else
    die "Docker is required. See https://docs.docker.com/engine/install/"
  fi
fi

DOCKER="docker"
if ! docker info >/dev/null 2>&1; then
  if [ -n "$SUDO" ] && $SUDO docker info >/dev/null 2>&1; then
    DOCKER="$SUDO docker"
    warn "Using sudo for Docker. (To skip that next time: sudo usermod -aG docker \$USER, then log out and in.)"
  elif [ "$DRY" != "1" ]; then
    die "Docker is installed but not running. Start it (sudo systemctl start docker) and run this again."
  fi
fi
if [ "$DRY" != "1" ] && ! $DOCKER compose version >/dev/null 2>&1; then
  die "The 'docker compose' plugin is missing. Install it: https://docs.docker.com/compose/install/linux/"
fi
ok "Docker is ready."

# Turns the compose file's Docker volumes into normal folders under $1 (used on ZimaOS,
# where the data then shows up in the Files app). Reads stdin, writes stdout.
to_folders() {
  local base="${1%/}"
  sed -e "s|- zomboid-data:/home/steam/Zomboid |- ${base}/server:/home/steam/Zomboid |" \
      -e "s|- zomboid-data:/zomboid |- ${base}/server:/zomboid |" \
      -e "s|- portal-data:/data |- ${base}/portal:/data |" \
      -e "s|- zomboid-backups:/backups |- ${base}/backups:/backups |" \
      -e '/^volumes:$/,/^$/d' \
      -e "s|^name: zomboid$|# Data folders: ${base}/server (world, settings), ${base}/portal, ${base}/backups\\nname: zomboid|"
}

IS_ZIMA=0
if [ -d /DATA ] && { [ -d /var/lib/casaos ] || grep -qiE 'zima|casaos' /etc/os-release 2>/dev/null; }; then IS_ZIMA=1; fi
FOLDERS="${ZP_FOLDERS:-}"             # a folder for the data, or "no" for Docker volumes
if [ "$IS_ZIMA" = "1" ]; then
  ok "ZimaOS / CasaOS detected."
  [ -n "${ZP_DIR:-}" ] || DIR="/DATA/AppData/zomboid-portal"
  [ -n "$FOLDERS" ] || FOLDERS="auto"
fi

# --- 2. Folder and compose file -------------------------------------------------
DIR="$(ask "Install folder" "$DIR")"
if ! mkdir -p "$DIR" 2>/dev/null || [ ! -w "$DIR" ]; then   # e.g. /DATA/AppData belongs to root
  if ! { $SUDO mkdir -p "$DIR" && $SUDO chown "$(id -u):$(id -g)" "$DIR"; }; then die "Cannot create $DIR"; fi
fi
cd "$DIR"
if [ -f docker-compose.yml ]; then
  warn "There is already a docker-compose.yml in $DIR."
  if ! yes_no "Keep it and just (re)start everything?"; then
    cp docker-compose.yml "docker-compose.yml.bak.$(date +%s)"
    rm docker-compose.yml
  fi
fi
FRESH=0
if [ ! -f docker-compose.yml ]; then
  FRESH=1
  if [ -n "$SRC" ] && [ -f "$SRC/docker-compose.yml" ] && [ "$SRC" != "$DIR" ]; then
    cp "$SRC/docker-compose.yml" docker-compose.yml
  else
    curl -fsSL "$REPO_RAW/docker-compose.yml" -o docker-compose.yml || die "Could not download docker-compose.yml"
  fi
  if [ "$FOLDERS" = "auto" ]; then
    if yes_no "Keep the world, settings and backups in normal folders inside $DIR (you see them in the Files app)?"; then FOLDERS="$DIR"; else FOLDERS="no"; fi
  fi
  if [ -n "$FOLDERS" ] && [ "$FOLDERS" != "no" ]; then
    FOLDERS="$(cd "$FOLDERS" 2>/dev/null && pwd || echo "$FOLDERS")"
    to_folders "$FOLDERS" < docker-compose.yml > docker-compose.yml.new && mv docker-compose.yml.new docker-compose.yml
    $SUDO mkdir -p "$FOLDERS/server" "$FOLDERS/portal" "$FOLDERS/backups"
    ok "Data folders: $FOLDERS/server (world and settings), $FOLDERS/portal, $FOLDERS/backups"
  fi
  ok "docker-compose.yml saved in $DIR"
fi

# --- 3. Settings -----------------------------------------------------------------
if [ "$FRESH" = "1" ]; then
  while :; do
    NAME="$(ask "Server name (letters, numbers, - or _)" "${SERVER_NAME:-MyZomboidServer}")"
    [[ "$NAME" =~ ^[A-Za-z0-9_-]{1,40}$ ]] && break
    warn "Use only letters, numbers, - and _ (no spaces)."
    [ "$YES" = "1" ] && die "Invalid SERVER_NAME"
  done
  ADMIN="${ADMIN_PASSWORD:-}"
  if [ -z "$ADMIN" ]; then
    ADMIN="$(ask "Password for the in-game admin account (leave empty for a random one)" "")"
    [ -n "$ADMIN" ] || ADMIN="$(random_text 16)"
  fi
  ADMIN="${ADMIN//\"/}"; ADMIN="${ADMIN//\\/}"   # quotes and backslashes would break the compose file
  RCON="$(random_text 32)"
  UPDTOKEN="$(random_text 40)"
  TZNAME="$(cat /etc/timezone 2>/dev/null || timedatectl show -p Timezone --value 2>/dev/null || echo UTC)"
  TZNAME="$(ask "Time zone" "${TZ:-$TZNAME}")"
  RAM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 8192)
  MEM=$(( RAM_MB - 2048 )); [ "$MEM" -gt 8192 ] && MEM=8192; [ "$MEM" -lt 2048 ] && MEM=2048
  MEM="$(ask "RAM for the game server, in MB (this computer has ${RAM_MB} MB)" "${MEMORY_MB:-$MEM}")"
  [[ "$MEM" =~ ^[0-9]+$ ]] || die "RAM must be a number of MB"

  esc() { printf '%s' "$1" | sed -e 's/[\/&|]/\\&/g'; }
  sed -i \
    -e "s|SERVERNAME: \"MyZomboidServer\"|SERVERNAME: \"$(esc "$NAME")\"|" \
    -e "s|ADMINPASSWORD: \"change-me-admin-password\"|ADMINPASSWORD: \"$(esc "$ADMIN")\"|" \
    -e "s|RCONPASSWORD: \"change-me-rcon-password\"|RCONPASSWORD: \"$(esc "$RCON")\"|" \
    -e "s|change-me-updater-token|${UPDTOKEN}|g" \
    -e "s|MEMORY: \"4096m\"|MEMORY: \"${MEM}m\"|" \
    -e "s|TZ: \"America/New_York\"|TZ: \"$(esc "$TZNAME")\"|g" \
    docker-compose.yml
  umask 077
  cat > credentials.txt <<EOF
zomboid-portal — keep this file private
Server name:            $NAME
In-game admin user:     admin
In-game admin password: $ADMIN
(The RCON password is in docker-compose.yml; you never need to type it.)
EOF
  umask 022
  ok "Settings saved (your admin password is in $DIR/credentials.txt)."
fi

# --- 4. Start ------------------------------------------------------------------
for port in 8090/tcp 16261/udp 16262/udp; do
  p="${port%/*}"
  if command -v ss >/dev/null 2>&1 && ss -lnu -lnt 2>/dev/null | awk '{print $5}' | grep -qE "[:.]$p\$"; then
    warn "Port $port is already in use on this computer. If the start fails, change it in docker-compose.yml."
  fi
done

if [ "$DRY" = "1" ]; then
  ok "Dry run: not downloading or starting anything."
else
  say "Downloading the server, the portal and the docker guard (the first time takes a few minutes)…"
  $DOCKER compose pull
  say "Starting…"
  $DOCKER compose up -d
fi

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"; IP="${IP:-<this-computer-IP>}"
echo
ok "${bold}Done!${off}"
cat <<EOF

  1. Open the portal:   ${bold}http://$IP:8090${off}
     The first time it asks you to create the portal password.

  2. The game server needs 5–10 minutes the first time (it downloads and creates the world).
     You can watch it in the portal: Console & logs.

  3. To play from outside your home, forward these ports on your router to $IP:
       16261/udp and 16262/udp
     (Never forward 8090: the portal is only for your home network.)

  In Project Zomboid: Join → Add server → IP $IP, port 16261.

  Useful commands (run them in $DIR):
    ${DOCKER} compose ps          see what is running
    ${DOCKER} compose logs -f     see the logs
    ${DOCKER} compose pull && ${DOCKER} compose up -d     update everything
EOF
