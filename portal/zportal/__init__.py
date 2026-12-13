"""zomboid-portal: a web control panel for a Project Zomboid dedicated server."""
import fcntl
import threading
import time
from datetime import timedelta

from flask import Flask, g, request

from . import backups, changelog, restarts, config, gameversion, i18n, jobs, players, problems, resources, security, server, store


def create_app():
    app = Flask(__name__)
    app.secret_key = security.secret_key()
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=12), MAX_CONTENT_LENGTH=8 * 1024 * 1024)

    from .views import bp
    app.register_blueprint(bp)

    @app.before_request
    def _before():
        g.lang = i18n.pick(request)
        if request.path == "/api/files/upload":
            request.max_content_length = config.MAX_UPLOAD   # everything else keeps the small limit
        return security.check_csrf()

    @app.after_request
    def _after(resp):
        return security.headers(resp)

    app.jinja_env.filters["todt"] = i18n._dt
    app.jinja_env.filters["md_inline"] = changelog.inline

    @app.context_processor
    def _globals():
        lang = getattr(g, "lang", "en")
        return {"t": lambda key, **kw: i18n.t(lang, key, **kw), "lang": lang, "langs": i18n.LANGS,
                "csrf_token": security.csrf_token, "server_name": server.info()["name"],
                "version": config.VERSION, "fmt_dur": i18n.fmt_dur, "fmt_when": lambda d: i18n.fmt_when(lang, d),
                "fmt_ago": lambda d: i18n.fmt_ago(lang, d), "fmt_time": i18n.fmt_time,
                "label": lambda item: i18n.label(lang, item), "js_strings": i18n.js_strings(lang),
                "online_count": len(store.read_json(players.FILE, {}).get("online", [])),
                "problems_count": problems.summary(), "next_restart": restarts.next_time()}

    gameversion.install_wrapper()
    if config.BACKGROUND:
        threading.Thread(target=_background, daemon=True).start()
    return app


def _background():
    """Players tracking and scheduled backups. Only one worker process does it."""
    lock = open(config.DATA / ".leader.lock", "a")
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            time.sleep(30)
    last_poll = 0.0
    while True:
        try:
            if time.time() - last_poll >= config.PLAYERS_POLL_SECONDS:
                last_poll = time.time()
                players.poll()
                resources.keep_cores()
            lang = store.read_json(config.DATA / "settings.json", {}).get("lang", "en")
            restarts.skipped_check()
            restarts.tick(lang)
            s = backups.load_schedule()
            nxt = backups.next_run(s)
            if nxt and store.now() >= nxt and not jobs.busy():
                lang = store.read_json(config.DATA / "settings.json", {}).get("lang", "en")
                try:
                    jobs.start("job_name_auto_backup", backups.scheduled_backup, lang)
                    s = backups.load_schedule()
                    s["last_run"] = store.now().isoformat(timespec="seconds")
                    backups.save_schedule(s)
                except jobs.Busy:
                    pass
        except Exception:  # noqa: BLE001 - the background loop must never die
            pass
        time.sleep(3)


app = create_app()
