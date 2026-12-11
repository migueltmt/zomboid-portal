"""Reads and edits the server .ini and the world SandboxVars.lua, one option at a time."""
import re
from pathlib import Path

from . import activity, config, server, store

NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")
OPT_RE = re.compile(r"^(-?\d+)\s*=\s*(.+)$")
LUA_TABLE = re.compile(r"^(\w+)\s*=\s*\{\s*$")
LUA_KV = re.compile(r"^(\w+)\s*=\s*(.*?)\s*,?\s*$")
PENDING_FILE = config.DATA / "pending.json"

# Options managed elsewhere (compose file, Mods page) or that would break the portal.
LOCKED = {"RCONPassword": "lock_rcon", "RCONPort": "lock_rcon", "DefaultPort": "lock_compose",
          "UDPPort": "lock_compose", "SteamPort1": "lock_compose", "SteamPort2": "lock_compose",
          "Mods": "lock_mods", "WorkshopItems": "lock_mods", "Map": "lock_mods"}
HIDDEN = {"ResetID", "ServerPlayerID", "VERSION"}

SERVER_GROUPS = ["access", "gameplay", "chat", "safehouse", "advanced"]
_ACCESS = {"PublicName", "PublicDescription", "Password", "MaxPlayers", "Public", "Open", "AutoCreateUserInWhiteList",
           "MaxAccountsPerUser", "DenyLoginOnOverloadedServer", "LoginQueueEnabled", "AllowNonAsciiUsername",
           "DropOffWhiteListAfterDeath", "KickFastPlayers", "PingLimit"}
_CHAT = {"GlobalChat", "ServerWelcomeMessage", "VoiceEnable", "VoiceMinDistance", "VoiceMaxDistance", "Voice3D",
         "ChatStreams", "DiscordEnable", "DiscordChannel", "DiscordChannelID", "DiscordToken", "AnnounceDeath",
         "DisableRadioStaff", "DisableRadioAdmin", "DisableRadioGM", "DisableRadioOverseer", "DisableRadioModerator",
         "DisableRadioInvisible", "BanKickGlobalSound"}
WORLD_GROUPS = ["zombies", "resources", "time", "character", "vehicles", "other"]
_TIME = {"DayLength", "StartYear", "StartMonth", "StartDay", "StartTime", "TimeSinceApo", "NightLength", "NightDarkness"}
_RES = {"WaterShut", "ElecShut", "WaterShutModifier", "ElecShutModifier", "XpMultiplier", "Farming", "NatureAbundance",
        "Alarm", "LockedHouses", "FoodRotSpeed", "FridgeFactor", "LootRespawn", "SeenHoursPreventLootRespawn",
        "Generators", "GeneratorFuelConsumption", "ErosionSpeed", "PlantResilience", "PlantAbundance"}
_CHAR = {"StarterKit", "Nutrition", "CharacterFreePoints", "ConstructionBonusPoints", "AllowMiniMap", "MapRemotePlayerVisibility",
         "PlayerBuiltFloodInfection", "InjurySeverity", "BoneFracture", "Temperature", "Rain", "MultiHitZombies",
         "RearVulnerability", "AttackBlockMovements", "AllClothesUnlocked", "EnableSnowOnGround", "MuscleStrainFactor"}


def _group_server(key):
    if key in _ACCESS:
        return "access"
    if key in _CHAT:
        return "chat"
    if "Safehouse" in key or "Safety" in key or key.startswith("Faction"):
        return "safehouse"
    if key in {"PVP", "PauseEmpty", "SleepAllowed", "SleepNeeded", "HoursForLootRespawn", "NoFire", "SpawnItems",
               "SpawnPoint", "PlayerRespawnWithSelf", "PlayerRespawnWithOther", "AllowCoop", "SaveWorldEveryMinutes",
               "HoursForCorpseRemoval", "HoursForWorldItemRemoval", "ItemNumbersLimitPerContainer", "BloodSplatLifespanDays",
               "MinutesPerPage", "TrashDeleteAll", "PVPMeleeDamageModifier", "PVPFirearmDamageModifier", "SneakModeHideFromOtherPlayers"}:
        return "gameplay"
    return "advanced"


def _group_world(path):
    top = path.split(".")[0]
    if top.startswith("Zombie") or top in ("Zombies", "Distribution", "DayNightMultiplier"):
        return "zombies"
    if top == "Map":
        return "character"
    if top in _TIME:
        return "time"
    if top in _RES or "Loot" in top or "Loot" in path:
        return "resources"
    if top in _CHAR:
        return "character"
    if "Car" in top or "Vehicle" in top or "Gas" in top or "Chance" in top and "Car" in path:
        return "vehicles"
    return "other"


def _item(key, path, raw, comments, quoted=False):
    options, help_lines = [], []
    for c in comments:
        m = OPT_RE.match(c)
        if m:
            options.append((m.group(1), m.group(2).strip()))
        elif c:
            help_lines.append(c)
    if quoted:
        kind = "text"
    elif raw.lower() in ("true", "false"):
        kind = "bool"
    elif NUM_RE.match(raw):
        kind = "select" if options and any(o[0] == raw for o in options) else "number"
    else:
        kind = "text"
    return {"key": path, "name": key, "value": raw, "kind": kind, "options": options,
            "help": " ".join(help_lines)[:300], "locked": LOCKED.get(key, "")}


def parse_ini(text):
    items, comments = [], []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            comments.append(s.lstrip("#").strip())
        elif "=" in s:
            k, v = s.split("=", 1)
            k = k.strip()
            if k not in HIDDEN:
                it = _item(k, k, v.strip(), comments)
                it["group"] = _group_server(k)
                items.append(it)
            comments = []
        else:
            comments = []
    return items


def parse_lua(text):
    items, comments, stack = [], [], []
    for idx, line in enumerate(text.splitlines()):
        s = line.strip()
        if s.startswith("--"):
            comments.append(s[2:].strip())
            continue
        m = LUA_TABLE.match(s)
        if m:
            stack.append(m.group(1))
            comments = []
            continue
        if s.startswith("}"):
            if stack:
                stack.pop()
            comments = []
            continue
        m = LUA_KV.match(s)
        if m and stack:
            name, raw = m.group(1), m.group(2)
            quoted = len(raw) >= 2 and raw[0] == raw[-1] == '"'
            path = ".".join(stack[1:] + [name])
            if name not in HIDDEN:
                it = _item(name, path, raw[1:-1] if quoted else raw, comments, quoted)
                it.update(line=idx, quoted=quoted, group=_group_world(path), section=stack[-1] if stack[1:] else "")
                items.append(it)
        comments = []
    return items


def ini_set(text, updates: dict):
    lines = text.splitlines()
    done = set()
    for i, line in enumerate(lines):
        if "=" in line and not line.lstrip().startswith("#"):
            key = line.split("=", 1)[0].strip()
            if key in updates:
                lines[i] = f"{key}={updates[key]}"
                done.add(key)
    for key, val in updates.items():
        if key not in done:
            lines.append(f"{key}={val}")
    return "\n".join(lines) + "\n"


def lua_set(text, item, value):
    lines = text.splitlines()
    line = lines[item["line"]]
    indent = line[: len(line) - len(line.lstrip())]
    if item["quoted"]:
        value = '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    lines[item["line"]] = f"{indent}{item['name']} = {value},"
    return "\n".join(lines) + "\n"


def validate(item, value):
    value = str(value).strip()
    if item["locked"]:
        raise ValueError(item["locked"])
    if item["kind"] == "bool" and value not in ("true", "false"):
        raise ValueError("bad_value")
    if item["kind"] in ("number", "select") and not NUM_RE.match(value):
        raise ValueError("must_be_number")
    if "\n" in value or "\r" in value:
        raise ValueError("bad_value")
    return value


def path_for(which: str) -> Path:
    srv = server.info()
    return srv["ini"] if which == "server" else srv["sandbox"]


def read(which: str) -> str:
    p = path_for(which)
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def write(which: str, text: str) -> None:
    p = path_for(which)
    if p.exists():
        p.with_name(p.name + ".bak").write_text(read(which), encoding="utf-8")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:  # keeps the file's owner
        fh.write(text.replace("\r\n", "\n"))


def items(which: str):
    text = read(which)
    return parse_ini(text) if which == "server" else parse_lua(text)


def pending() -> dict:
    return store.read_json(PENDING_FILE, {"server": {}, "world": {}})


def clear_pending():
    store.write_json(PENDING_FILE, {"server": {}, "world": {}})


def set_value(which: str, key: str, value: str) -> str:
    text = read(which)
    its = parse_ini(text) if which == "server" else parse_lua(text)
    item = next((i for i in its if i["key"] == key), None)
    if item is None:
        raise ValueError("unknown_option")
    value = validate(item, value)
    new = ini_set(text, {key: value}) if which == "server" else lua_set(text, item, value)
    write(which, new)

    def remember(data):
        data.setdefault(which, {})
        orig = data[which].get(key, item["value"]) if key in data[which] else item["value"]
        if orig == value:
            data[which].pop(key, None)
        else:
            data[which][key] = orig
    store.update_json(PENDING_FILE, {"server": {}, "world": {}}, remember)
    activity.add("option", "act_option", option=item["name"], value=value)
    return value


def undo(which=None) -> int:
    data = pending()
    n = 0
    for w in ([which] if which else ["server", "world"]):
        changes = data.get(w, {})
        if not changes:
            continue
        text = read(w)
        if w == "server":
            text = ini_set(text, changes)
        else:
            for key, orig in changes.items():
                item = next((i for i in parse_lua(text) if i["key"] == key), None)
                if item:
                    text = lua_set(text, item, orig)
        write(w, text)
        n += len(changes)
        data[w] = {}
    store.write_json(PENDING_FILE, data)
    return n


def write_raw(which: str, text: str) -> None:
    write(which, text)
    activity.add("option", "act_raw", file=path_for(which).name)
