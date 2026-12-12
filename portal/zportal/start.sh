#!/bin/bash
# Start-up wrapper for the game. The portal writes this file (do not edit it: it is replaced when the portal starts).
d=/home/steam/Zomboid/.portal
m="${MEMORY:-4096m}"
if [ -f "$d/memory" ]; then
  x=$(head -c 16 "$d/memory" | tr -d '[:space:]')
  if [[ "$x" =~ ^[0-9]{3,6}m$ ]]; then m="$x"; fi
fi
if [[ "$m" =~ ^([0-9]+)m$ ]]; then
  n="${BASH_REMATCH[1]}"
  if [ "$n" -ge 2048 ]; then lo=1024; else lo=$((n / 2)); fi
  export MIN_MEMORY="${lo}m" MAX_MEMORY="$m"; unset MEMORY
  echo "[portal] RAM for the game: from ${lo}m up to $m"
fi
if [ -f "$d/branch" ]; then
  b=$(head -c 41 "$d/branch" | tr -d '[:space:]')
  if [[ "$b" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$ ]]; then export STEAMAPPBRANCH="$b"; echo "[portal] game version (Steam branch): $b"; fi
fi
if [ -f "$d/update" ] && [ "$(head -c 1 "$d/update")" = "0" ]; then export FORCEUPDATE=0; fi
if [ -f "$d/update-once" ]; then export FORCEUPDATE=1; fi
exec /server/scripts/entry.sh
