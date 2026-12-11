"""The Files page: browse, view, edit, upload, download, rename and delete files.

Only two places can be reached: the game server's data folder ("server") and the backups
folder ("backups"). Every path is checked so that nothing outside them can be read or
changed, not even through "..", absolute paths or symbolic links."""
import os
import shutil
import stat
from pathlib import Path

from . import config

ROOTS = {"server": lambda: config.PZ_DATA, "backups": lambda: config.BACKUPS}
MAX_EDIT = 2 * 1024 * 1024          # bigger text files can be downloaded, not edited here
TEXT_EXT = {".ini", ".lua", ".txt", ".log", ".json", ".cfg", ".xml", ".csv", ".md", ".yml", ".yaml", ".properties", ".bak", ""}


class FileError(Exception):
    """A message key for the user (see i18n), with optional parameters."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key, self.params = key, params


def root_path(root: str) -> Path:
    if root not in ROOTS:
        raise FileError("err_files_root")
    return Path(os.path.realpath(ROOTS[root]()))


def clean_rel(rel: str) -> str:
    """'a/b/../c' style input -> a safe relative path ('' for the root)."""
    rel = (rel or "").replace("\\", "/").strip("/")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if any(p == ".." or "\0" in p for p in parts):
        raise FileError("err_files_path")
    return "/".join(parts)


def resolve(root: str, rel: str, must_exist=True) -> Path:
    base = root_path(root)
    rel = clean_rel(rel)
    path = base / rel if rel else base
    real = Path(os.path.realpath(path))
    if real != base and base not in real.parents:
        raise FileError("err_files_path")          # a link that points outside, for example
    if must_exist and not os.path.lexists(path):
        raise FileError("err_files_missing")
    return real if must_exist else path


def check_name(name: str) -> str:
    name = (name or "").strip()
    if not name or name in (".", "..") or len(name) > 255 or any(c in name for c in "/\\\0"):
        raise FileError("err_files_name")
    return name


def _entry(p: Path) -> dict:
    try:
        st = p.stat()
    except OSError:
        return {"name": p.name, "dir": False, "size": 0, "mtime": 0, "count": 0, "broken": True}
    is_dir = stat.S_ISDIR(st.st_mode)
    count = 0
    if is_dir:
        try:
            count = sum(1 for _ in os.scandir(p))
        except OSError:
            count = 0
    return {"name": p.name, "dir": is_dir, "size": 0 if is_dir else st.st_size, "mtime": st.st_mtime, "count": count}


def listing(root: str, rel: str) -> list:
    path = resolve(root, rel)
    if not path.is_dir():
        raise FileError("err_files_not_dir")
    items = [_entry(path / e.name) for e in os.scandir(path)]
    return sorted(items, key=lambda e: (not e["dir"], e["name"].lower()))


def info(root: str, rel: str) -> dict:
    path = resolve(root, rel)
    e = _entry(path)
    e["text"] = None
    if not e["dir"]:
        e["editable"] = e["size"] <= MAX_EDIT
        if e["editable"]:
            try:
                data = path.read_bytes()
                if b"\0" not in data[:8192] and (path.suffix.lower() in TEXT_EXT or len(data) < 512 * 1024):
                    e["text"] = data.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                e["text"] = None
    return e


def _owner_like(path: Path, ref: Path):
    """Give a new file the owner of its folder (the game runs as its own user)."""
    try:
        st = ref.stat()
        os.chown(path, st.st_uid, st.st_gid)
    except OSError:
        pass


def save_text(root: str, rel: str, text: str) -> str:
    path = resolve(root, rel)
    if path.is_dir():
        raise FileError("err_files_not_file")
    data = text.encode("utf-8")
    if len(data) > MAX_EDIT:
        raise FileError("err_files_too_big")
    bak = path.with_name(path.name + ".bak")
    if not path.name.endswith(".bak"):
        shutil.copy2(path, bak)
        _owner_like(bak, path)
    tmp = path.with_name(f".{path.name}.portal-tmp")
    tmp.write_bytes(data)
    shutil.copymode(path, tmp)
    _owner_like(tmp, path)
    os.replace(tmp, path)
    return bak.name


def mkdir(root: str, rel: str, name: str) -> str:
    parent = resolve(root, rel)
    name = check_name(name)
    target = parent / name
    if os.path.lexists(target):
        raise FileError("err_files_exists", name=name)
    target.mkdir()
    _owner_like(target, parent)
    return name


def _item(root: str, rel: str) -> Path:
    """The entry itself (a link stays a link), inside a folder that is inside the root."""
    rel = clean_rel(rel)
    if not rel:
        raise FileError("err_files_root_change")
    parent_rel, _, name = rel.rpartition("/")
    parent = resolve(root, parent_rel)
    path = parent / name
    if not os.path.lexists(path):
        raise FileError("err_files_missing")
    return path


def rename(root: str, rel: str, new_name: str) -> str:
    path = _item(root, rel)
    new_name = check_name(new_name)
    target = path.parent / new_name
    if os.path.lexists(target):
        raise FileError("err_files_exists", name=new_name)
    os.rename(path, target)
    return new_name


def delete(root: str, rel: str) -> bool:
    """Returns True if it was a folder. A link is removed, never what it points to."""
    path = _item(root, rel)
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
        return True
    path.unlink()
    return False


def upload(root: str, rel: str, files) -> list:
    """files: werkzeug FileStorage objects. Refuses to replace existing files."""
    parent = resolve(root, rel)
    if not parent.is_dir():
        raise FileError("err_files_not_dir")
    names = []
    for f in files:
        name = check_name(os.path.basename((f.filename or "").replace("\\", "/")))
        if os.path.lexists(parent / name):
            raise FileError("err_files_exists", name=name)
        names.append((f, name))
    done = []
    for f, name in names:
        tmp = parent / f".{name}.portal-upload"
        f.save(tmp)
        _owner_like(tmp, parent)
        os.replace(tmp, parent / name)
        done.append(name)
    return done
