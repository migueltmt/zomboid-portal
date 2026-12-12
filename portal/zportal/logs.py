"""Reads the server log (server-console.txt) and sorts each line by type."""
import re

from . import server

SPAM = ("duplicate texture", "SLF4J", "restricted method", "Use --enable-native-access", "Restricted methods will be blocked",
        "LOG  : General      f:0 st:")
TIME_RE = re.compile(r"\[(\d{2}-\d{2}-\d{2} )?(\d{2}:\d{2}:\d{2})")


# Messages every normal Build 42 start prints (missing icons and sounds, map data warnings...).
# They are hidden with the "Hide noise" switch; the lines are still in the file.
NOISE = ("could not find icon", "missing thumpsound", "no such model", "different number of attachments",
         "recursive require()", "new tag discovered that was not preprocessed", "failed", "windowshape",
         "isopropertytype", "tilepropertyaliasmap", "generatetilepropertylookuptables", "missing uiconfigscript",
         "mannequin zone missing properties", "duplicate roomdef.metaid", "suspicious zone", "invalid room metaid", "sanitizing container name")


SECRET_RE = re.compile(r"(?i)((?:admin|rcon)?\s*password\W{0,3}\s*(?:=|:|is)\s*)(\S+)")


def mask(text: str) -> str:
    """Hides passwords: the game prints ADMINPASSWORD in clear text when it starts."""
    try:
        for secret in server.info()["secrets"]:
            text = text.replace(secret, "********")
    except Exception:  # noqa: BLE001
        pass
    return SECRET_RE.sub(lambda m: m.group(1) + "********", text)


def classify(line: str) -> str:
    low = line.lower()
    if "duplicate texture" in low or "slf4j" in low or "restricted method" in low or "native-access" in low:
        return "spam"
    if any(n in low for n in NOISE) and ("require(" in low or "failed" not in low):
        return "spam"
    if "fully connected" in low or "disconnected player" in low or ("connected" in low and "user" in low) \
            or ("disconnect" in low and "player" in low) or "receive-packet: login" in low:
        return "conn"
    if "backup" in low:
        return "backup"
    if line.lstrip().startswith("ERROR") or "exception" in low or (" error" in low and "0 errors" not in low):
        return "err"
    if line.lstrip().startswith("WARN") or "warning" in low:
        return "warn"
    return "info"


def tail(n: int = 400) -> list:
    path = server.info()["log"]
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 600_000))
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return []
    out = []
    for line in lines[-4000:]:
        line = line.rstrip()
        if not line:
            continue
        kind = classify(line)
        m = TIME_RE.search(line)
        out.append({"t": m.group(2) if m else "", "type": kind, "msg": mask(line[:600])})
    return out
