"""Login, first-time setup, CSRF protection, brute-force protection and security headers."""
import fcntl
import functools
import os
import secrets
import time

from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import config, store

AUTH_FILE = config.DATA / "auth.json"
FAILS_FILE = config.DATA / "login_fails.json"
MAX_FAILS, LOCK_MINUTES = 5, 15
MIN_PASSWORD = 10


def secret_key() -> bytes:
    """The key that signs sessions. Made once and shared by every worker process.

    The workers start at the same moment, so the file is created under a lock and written
    in one step: no worker can ever read it half written (that left one worker without a key)."""
    path = config.DATA / "secret.key"
    config.DATA.mkdir(parents=True, exist_ok=True)
    with open(config.DATA / ".secret.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            key = path.read_bytes()
            if len(key) >= 32:
                return key
        except OSError:
            pass
        key = secrets.token_bytes(48)
        tmp = path.with_name("secret.key.tmp")
        with open(tmp, "wb") as fh:
            fh.write(key)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        return key


def is_setup() -> bool:
    return bool(store.read_json(AUTH_FILE, {}).get("hash"))


def set_password(pw: str) -> None:
    store.write_json(AUTH_FILE, {"hash": generate_password_hash(pw), "changed": store.now().isoformat()})
    try:
        AUTH_FILE.chmod(0o600)
    except OSError:
        pass


def check_password(pw: str) -> bool:
    h = store.read_json(AUTH_FILE, {}).get("hash")
    return bool(h) and check_password_hash(h, pw)


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    if request.method != "POST":
        return None
    sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf") or ""
    expected = session.get("csrf") or ""
    if not expected or not secrets.compare_digest(sent, expected):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error="session_expired"), 400
        return redirect(request.path if request.path in ("/login", "/setup") else url_for("views.dashboard"))
    return None


def headers(resp):
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if resp.mimetype in ("text/html", "application/json"):
        resp.headers.setdefault("Cache-Control", "no-store")
    return resp


def locked_minutes(update=None) -> int:
    """Failed logins per address, shared between workers. Returns minutes left of a lock-out."""
    ip = request.remote_addr or "?"
    with open(config.DATA / ".login_fails.lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        data = store.read_json(FAILS_FILE, {})
        now = time.time()
        data = {k: v for k, v in data.items() if now - v.get("last", 0) < LOCK_MINUTES * 60}
        rec = data.get(ip, {"count": 0, "last": 0})
        if update == "fail":
            rec = {"count": rec["count"] + 1, "last": now}
            data[ip] = rec
        elif update == "ok":
            data.pop(ip, None)
        store.write_json(FAILS_FILE, data)
    if rec.get("count", 0) >= MAX_FAILS:
        return max(1, int((rec["last"] + LOCK_MINUTES * 60 - now) / 60) + 1)
    return 0


def tries_left() -> int:
    rec = store.read_json(FAILS_FILE, {}).get(request.remote_addr or "?", {})
    return MAX_FAILS - rec.get("count", 0)


def login_required(view):
    @functools.wraps(view)
    def wrapper(*a, **kw):
        if not is_setup():
            return redirect(url_for("views.setup"))
        if not session.get("ok") or session.get("pwv") != store.read_json(AUTH_FILE, {}).get("changed"):
            if request.path.startswith("/api/"):
                return jsonify(ok=False, error="session_expired"), 401
            return redirect(url_for("views.login"))
        return view(*a, **kw)
    return wrapper


def start_session():
    session.clear()
    session.update(ok=True, csrf=secrets.token_urlsafe(32), pwv=store.read_json(AUTH_FILE, {}).get("changed"))
    session.permanent = True
