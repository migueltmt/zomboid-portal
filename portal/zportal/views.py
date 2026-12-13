"""Pages and the small JSON API the pages use."""
import re
import shutil

from flask import Blueprint, abort, g, jsonify, redirect, render_template, request, send_file, session, url_for

from . import (activity, changelog, backups, config, control, dockerapi, files, gameversion, i18n, jobs, logs, mods, options, problems, restarts,
               players, resources, security, server, store, updates)

bp = Blueprint("views", __name__)
SAFE_USER = re.compile(r"^[^\s\"';|&$`\\]{1,64}$")


def T(key, **kw):
    return i18n.t(g.lang, key, **kw)


def ok(**kw):
    return jsonify(ok=True, **kw)


def fail(key, code=400, **kw):
    return jsonify(ok=False, error=T(key, **kw)), code


def start_job(name_key, fn, **params):
    try:
        jobs.start(name_key, fn, g.lang, **params)
        return ok(job=True)
    except jobs.Busy:
        return fail("err_busy", 409)


def status_data():
    st = dockerapi.state()
    rcon_ok = server.online() if st.get("running") is not False else False
    up = None
    if st.get("running") and st.get("started"):
        up = int((store.now() - st["started"]).total_seconds())
    return {"docker": st, "rcon": rcon_ok, "uptime": up,
            "state": "online" if rcon_ok else ("starting" if st.get("running") else
                                               ("stopped" if st.get("running") is False else "unknown"))}


# --------------------------------------------------------------------------- setup and login
@bp.route("/setup", methods=["GET", "POST"])
def setup():
    if security.is_setup():
        return redirect(url_for("views.login"))
    error = ""
    if request.method == "POST":
        pw, pw2 = request.form.get("password", ""), request.form.get("password2", "")
        if len(pw) < security.MIN_PASSWORD:
            error = T("setup_short", n=security.MIN_PASSWORD)
        elif pw != pw2:
            error = T("setup_mismatch")
        else:
            security.set_password(pw)
            store.write_json(config.DATA / "settings.json", {**store.read_json(config.DATA / "settings.json", {}),
                                                            "lang": g.lang})
            security.start_session()
            return redirect(url_for("views.dashboard"))
    return render_template("setup.html", error=error)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if not security.is_setup():
        return redirect(url_for("views.setup"))
    error = ""
    if request.method == "POST":
        locked = security.locked_minutes()
        if locked:
            error = T("login_locked", n=locked)
        elif security.check_password(request.form.get("password", "")):
            security.locked_minutes("ok")
            security.start_session()
            return redirect(url_for("views.dashboard"))
        else:
            left = security.tries_left() - 1
            security.locked_minutes("fail")
            import time
            time.sleep(1)
            error = T("login_wrong") + (" " + T("login_left", n=left) if 0 < left < 3 else
                                        (" " + T("login_locked", n=security.LOCK_MINUTES) if left <= 0 else ""))
    return render_template("login.html", error=error)


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("views.login"))


@bp.post("/lang/<code>")
def set_lang(code):
    resp = redirect(request.referrer or url_for("views.dashboard"))
    if code in i18n.LANGS:
        resp.set_cookie("lang", code, max_age=3600 * 24 * 365, samesite="Lax", httponly=True)
    return resp


# --------------------------------------------------------------------------- pages
@bp.route("/")
@security.login_required
def dashboard():
    snap = players.snapshot()
    sched = backups.load_schedule()
    nxt = backups.next_run(sched)
    last = next((b for b in backups.all_backups()), None)
    return render_template("dashboard.html", page="dashboard", st=status_data(), snap=snap, srv=server.info(),
                           res=resources.settings(), game=gameversion.settings(), upd=updates.latest(fetch=False),
                           activity=[i18n.activity_view(g.lang, a) for a in activity.recent(7)], next_backup=nxt, last_backup=last, sched=sched,
                           pending=sum(len(v) for v in options.pending().values()) + (1 if mods.state().get("pending") else 0))


@bp.route("/players")
@security.login_required
def players_page():
    return render_template("players.html", page="players", snap=players.snapshot())


@bp.route("/mods")
@security.login_required
def mods_page():
    data = mods.state()
    return render_template("mods.html", page="mods", data=data, srv=server.info(),
                           build=server.build_version())


def _problems_view(force=False):
    """The scan result with every text already translated, for the page and the copy-report button."""
    res = problems.scan(force=force)
    items = []
    for p in res["problems"]:
        mod = p["mod"]
        if mod and mod["known"]:
            who = T("prob_mod_probable", title=mod["title"])
        elif mod:
            who = T("prob_mod_unlisted", title=mod["title"])
        else:
            who = T("prob_no_mod") if p["kind"] not in ("memory", "java", "c_oom", "c_restarts", "c_exit") else ""
        items.append({**p, "title": T("prob_k_" + p["kind"], **p["params"]), "hint": T("prob_h_" + p["kind"]),
                      "who": who, "times": T("prob_times", n=p["count"]),
                      "can_disable": bool(mod and mod["known"] and mod["wid"] and mod["enabled"]),
                      "is_off": bool(mod and mod["known"] and not mod["enabled"])})
    out = {**res, "problems": items}
    out["report"] = problems.report(res, lambda key, **kw: T(key, **kw))
    return out


@bp.route("/problems")
@security.login_required
def problems_page():
    return render_template("problems.html", page="problems", data=_problems_view(force=request.args.get("scan") == "1"))


@bp.route("/restarts")
@security.login_required
def restarts_page():
    s = restarts.load()
    return render_template("restarts.html", page="restarts", sched=s, next_run=restarts.next_time(s),
                           warns=[w for w in restarts.WARN_SECONDS])


@bp.post("/api/restarts/save")
@security.login_required
def api_restarts_save():
    d = request.get_json(silent=True) or {}
    s = restarts.load()
    times = str(d.get("times", s["times"]))[:120]
    days = sorted({int(x) for x in d.get("days", s["days"]) if str(x).isdigit() and 0 <= int(x) <= 6})
    if not backups.parse_times(times):
        return fail("err_times")
    if not days:
        return fail("err_days")
    s.update(enabled=bool(d.get("enabled", s["enabled"])), times=times, days=days,
             announce=bool(d.get("announce", s["announce"])), backup_first=bool(d.get("backup_first", s["backup_first"])))
    s["warned"] = {}
    restarts.save(s)
    nxt = restarts.next_time(s)
    return ok(next=i18n.fmt_when(g.lang, nxt) if nxt else T("restart_sched_off"))


@bp.route("/versions")
@security.login_required
def versions_page():
    return render_template("versions.html", page="versions", versions=changelog.versions(), upd=updates.latest(fetch=False))


@bp.get("/api/problems")
@security.login_required
def api_problems():
    d = _problems_view(force=True)
    return ok(state=d["state"], count=len(d["problems"]))


@bp.route("/server")
@security.login_required
def server_page():
    return render_template("options.html", page="server", which="server", groups=options.SERVER_GROUPS,
                           items=options.items("server"), path=options.path_for("server"),
                           raw=options.read("server"), pending=options.pending().get("server", {}))


@bp.route("/world")
@security.login_required
def world_page():
    return render_template("options.html", page="world", which="world", groups=options.WORLD_GROUPS,
                           items=options.items("world"), path=options.path_for("world"),
                           raw=options.read("world"), pending=options.pending().get("world", {}))


@bp.route("/console")
@security.login_required
def console_page():
    return render_template("console.html", page="console")


@bp.route("/backups")
@security.login_required
def backups_page():
    items = backups.all_backups()
    sched = backups.load_schedule()
    try:
        du = shutil.disk_usage(config.BACKUPS)
        disk = {"free": backups.human(du.free), "pct_free": round(du.free / du.total * 100)}
    except OSError:
        disk = None
    return render_template("backups.html", page="backups", items=items, sched=sched, disk=disk,
                           total=backups.human(sum(b["bytes"] for b in items)), next_run=backups.next_run(sched),
                           st=dockerapi.state())


@bp.route("/backups/download/<name>")
@security.login_required
def backup_download(name):
    try:
        path = backups.path_of(name)
    except ValueError:
        abort(404)
    return send_file(path, as_attachment=True, download_name=path.name, mimetype="application/zip")


@bp.route("/files")
@security.login_required
def files_page():
    from datetime import datetime
    root = request.args.get("root", "server")
    if root not in files.ROOTS:
        root = "server"
    rel_in, open_in = request.args.get("path", ""), request.args.get("open", "")
    error = None
    try:
        rel = files.clean_rel(rel_in)
        items = files.listing(root, rel)
    except (files.FileError, OSError) as exc:
        error = T(exc.key, **exc.params) if isinstance(exc, files.FileError) else str(exc)
        rel, items = "", []
        try:
            items = files.listing(root, "")
        except (files.FileError, OSError):
            pass
    for it in items:
        it["size_h"] = backups.human(it["size"])
        it["when"] = datetime.fromtimestamp(it["mtime"], config.TZ) if it["mtime"] else None
        it["rel"] = (rel + "/" + it["name"]).strip("/")
    opened = None
    if open_in:
        try:
            orel = files.clean_rel(open_in)
            opened = files.info(root, orel)
            opened.update(rel=orel, size_h=backups.human(opened["size"]))
            if opened["dir"]:
                opened = None
        except (files.FileError, OSError):
            opened = None
    crumbs = []
    acc = ""
    for part in rel.split("/") if rel else []:
        acc = (acc + "/" + part).strip("/")
        crumbs.append((part, acc))
    return render_template("files.html", page="files", root=root, rel=rel, items=items, crumbs=crumbs, opened=opened,
                           parent=rel.rpartition("/")[0], error=error, st=dockerapi.state(),
                           max_upload=backups.human(config.MAX_UPLOAD))


@bp.route("/files/download")
@security.login_required
def files_download():
    try:
        path = files.resolve(request.args.get("root", ""), request.args.get("path", ""))
    except files.FileError:
        abort(404)
    if not path.is_file():
        abort(404)
    return send_file(path, as_attachment=True, download_name=path.name)


@bp.post("/api/files/<op>")
@security.login_required
def api_files(op):
    is_form = op == "upload"
    d = request.form if is_form else (request.get_json(silent=True) or {})
    root, rel = d.get("root", ""), d.get("path", "")
    try:
        if op == "save":
            bak = files.save_text(root, rel, d.get("text", ""))
            activity.add("option", "act_file_saved", file=rel)
            return ok(msg=T("toast_file_saved_bak", bak=bak))
        if op == "mkdir":
            name = files.mkdir(root, rel, d.get("name", ""))
            activity.add("option", "act_folder_created", file=(rel + "/" + name).strip("/"))
            return ok(msg=T("toast_folder_created", name=name))
        if op == "rename":
            new = files.rename(root, rel, d.get("name", ""))
            activity.add("option", "act_file_renamed", file=rel, name=new)
            return ok(msg=T("toast_renamed", name=new))
        if op == "delete":
            files.delete(root, rel)
            activity.add("option", "act_file_deleted", file=rel)
            return ok(msg=T("toast_deleted", name=rel.rpartition("/")[2]))
        if op == "upload":
            done = files.upload(root, rel, request.files.getlist("files"))
            if not done:
                return fail("err_files_none")
            activity.add("option", "act_files_uploaded", n=len(done), file=rel or "/")
            return ok(msg=T("toast_uploaded", n=len(done)))
    except files.FileError as exc:
        return fail(exc.key, **exc.params)
    except OSError as exc:
        return fail("err_files_os", error=exc.strerror or str(exc))
    abort(404)


# --------------------------------------------------------------------------- API
@bp.route("/api/status")
@security.login_required
def api_status():
    snap = players.snapshot()
    st = status_data()
    return ok(state=st["state"], uptime=st["uptime"], online=len(snap["online"]))


@bp.route("/api/resources")
@security.login_required
def api_resources():
    u = resources.usage()
    s = resources.settings()
    return ok(cpu=u["cpu"], mem_mb=u["mem_mb"], host=u["host"], ram_mb=s["ram_mb"], applied_mb=s["applied_mb"],
              pending=s["pending"], cores=s["cores"], cores_now=s["cores_now"], limits=s["limits"])


@bp.post("/api/resources")
@security.login_required
def api_resources_save():
    d = request.get_json(silent=True) or {}
    try:
        ram = d.get("ram_gb")
        cores = d.get("cores")
        r = resources.save(ram_gb=None if ram is None else int(ram), cores=None if cores is None else int(cores))
    except (TypeError, ValueError) as exc:
        lim = resources.limits()
        if str(exc) == "cores":
            return fail("err_res_cores", n=lim["cores"])
        return fail("err_res_ram", lo=lim["min_gb"], hi=lim["max_gb"])
    except dockerapi.DockerError as exc:
        return fail("err_docker", 502, error=str(exc))
    if r["cores_changed"]:
        c = int(cores)
        activity.add("option", "act_cores_all" if c == 0 else "act_cores", n=c)
    if r["ram_changed"]:
        activity.add("option", "act_ram", n=int(ram))
    return ok(ram_changed=r["ram_changed"], cores_changed=r["cores_changed"],
              msg=T("toast_res_cores") if r["cores_changed"] and not r["ram_changed"] else T("toast_res_saved"))


@bp.route("/api/update")
@security.login_required
def api_update_check():
    """Is there a newer portal? (?force=1 asks GitHub again.)"""
    return ok(**updates.latest(force=request.args.get("force") == "1"))


@bp.post("/api/update")
@security.login_required
def api_update_now():
    if not updates.can_update():
        return fail("err_no_updater")
    if not updates.reachable():
        return fail("err_updater_down", 502)
    try:
        updates.trigger()
    except RuntimeError:
        return fail("err_no_updater")
    activity.add("server", "act_portal_update")
    return ok(msg=T("toast_updating"))


@bp.post("/api/game")
@security.login_required
def api_game_save():
    """Game version (Steam branch) and 'update the game every time it starts'."""
    d = request.get_json(silent=True) or {}
    auto = d.get("auto")
    branch = d.get("branch")
    changed_auto = False
    if auto is not None:
        changed_auto = gameversion.save_auto(bool(auto))
        if changed_auto:
            activity.add("option", "act_game_auto_on" if auto else "act_game_auto_off")
    if branch is None:
        return ok(msg=T("toast_game_saved"))
    branch = str(branch).strip()
    if not gameversion.BRANCH_RE.match(branch):
        return fail("err_game_branch")
    if branch == gameversion.settings()["branch"]:
        return ok(msg=T("toast_game_saved"))

    def fn(log):
        try:
            backups.create("safety", log, note="before-version-change")
        except Exception as exc:  # noqa: BLE001 - a brand new server has nothing to back up yet
            log("job_backup_skipped", error=str(exc))
        gameversion.save_branch(branch)
        activity.add("option", "act_game_branch", name=branch)
        log("job_branch_saved", name=branch)
        return "job_branch_done"
    return start_job("job_name_branch", fn)


@bp.route("/api/job")
@security.login_required
def api_job():
    return jsonify(jobs.status())


@bp.post("/api/action")
@security.login_required
def api_action():
    d = request.get_json(silent=True) or {}
    act, user, text = d.get("act", ""), (d.get("user") or "").strip(), (d.get("text") or "").strip()
    try:
        if act == "save":
            server.rcon("save", timeout=180)
            activity.add("server", "act_saved")
            return ok(msg=T("toast_saved"))
        if act == "message":
            if not text:
                return fail("err_empty_message")
            server.rcon("servermsg " + server.quote(text))
            activity.add("message", "act_message", text=text[:120])
            return ok(msg=T("toast_message_sent"))
        if act in ("stop", "start", "restart"):
            fn = {"stop": control.stop, "start": control.start, "restart": control.restart}[act]
            return start_job("job_name_" + act, fn)
        if act in ("kick", "ban", "unban", "role"):
            if not SAFE_USER.match(user):
                return fail("err_bad_user")
            if act == "kick":
                server.rcon(f"kickuser {server.quote(user)}")
                players.mark_offline(user)
                activity.add("kick", "act_kick", name=user)
                return ok(msg=T("toast_kicked", name=user))
            if act == "ban":
                server.rcon(f"banuser {server.quote(user)}")
                players.mark_offline(user)
                activity.add("ban", "act_ban", name=user)
                return ok(msg=T("toast_banned", name=user))
            if act == "unban":
                server.rcon(f"unbanuser {server.quote(user)}")
                activity.add("ban", "act_unban", name=user)
                return ok(msg=T("toast_unbanned", name=user))
            role = d.get("role", "")
            level = {"admin": "admin", "moderator": "moderator", "player": "none"}.get(role)
            if not level:
                return fail("err_bad_value")
            out = server.rcon(f"setaccesslevel {server.quote(user)} {level}")
            if "unknown" in out.lower() or "usage" in out.lower():
                return fail("err_role_cmd", out=out[:120])
            activity.add("option", "act_role", name=user, role=role)
            return ok(msg=T("toast_role", name=user, role=T("role_" + role)))
        return fail("err_bad_value")
    except server.RconError as exc:
        return fail("err_rcon", 502, error=str(exc))


@bp.post("/api/command")
@security.login_required
def api_command():
    cmd = ((request.get_json(silent=True) or {}).get("cmd") or "").strip()
    if not cmd:
        return fail("err_empty_command")
    try:
        return ok(out=server.rcon(cmd, timeout=30) or "(ok)")
    except server.RconError as exc:
        return fail("err_rcon", 502, error=str(exc))


@bp.route("/api/logs")
@security.login_required
def api_logs():
    return ok(lines=logs.tail())


@bp.post("/api/option")
@security.login_required
def api_option():
    d = request.get_json(silent=True) or {}
    which = d.get("file")
    if which not in ("server", "world"):
        return fail("err_bad_value")
    if not options.path_for(which).exists():
        return fail("err_no_file")
    try:
        value = options.set_value(which, d.get("key", ""), d.get("value", ""))
    except ValueError as exc:
        return fail(str(exc))
    return ok(value=value, pending=len(options.pending().get(which, {})))


@bp.post("/api/options/undo")
@security.login_required
def api_options_undo():
    which = (request.get_json(silent=True) or {}).get("file")
    n = options.undo(which if which in ("server", "world") else None)
    return ok(msg=T("toast_undone", n=n))


@bp.post("/api/options/raw")
@security.login_required
def api_options_raw():
    d = request.get_json(silent=True) or {}
    if d.get("file") not in ("server", "world"):
        return fail("err_bad_value")
    options.write_raw(d["file"], d.get("text", ""))
    return ok(msg=T("toast_file_saved"))


@bp.post("/api/apply-restart")
@security.login_required
def api_apply_restart():
    def fn(log):
        r = control.restart(log)
        options.clear_pending()
        return r
    return start_job("job_name_restart", fn)


@bp.post("/api/mods/lookup")
@security.login_required
def api_mods_lookup():
    try:
        wid = mods.workshop_id((request.get_json(silent=True) or {}).get("url", ""))
        info = mods.lookup(wid)
    except mods.ModError as exc:
        return fail(str(exc))
    info["installed"] = any(m["wid"] == wid for m in mods.state()["mods"])
    return ok(mod=info)


@bp.post("/api/mods/<op>")
@security.login_required
def api_mods(op):
    d = request.get_json(silent=True) or {}
    wid = str(d.get("wid", ""))
    try:
        if op == "add":
            wid = mods.workshop_id(wid)
            info = mods.lookup(wid)
            mods.add(wid, [m for m in d.get("mod_ids", []) if isinstance(m, str)], info)
            return ok(msg=T("toast_mod_added", title=info["title"]))
        if op == "toggle":
            mods.toggle(wid, bool(d.get("enabled")))
            return ok()
        if op == "move":
            mods.move(wid, -1 if d.get("dir") == "up" else 1)
            return ok()
        if op == "remove":
            mods.remove(wid)
            return ok(msg=T("toast_mod_removed"))
        if op == "check":
            n = mods.check_updates()
            return ok(msg=T("toast_mods_updates", n=n) if n else T("toast_mods_uptodate"))
        if op == "apply":
            return start_job("job_name_mods", mods.apply)
    except mods.ModError as exc:
        return fail(str(exc))
    return fail("err_bad_value")


@bp.post("/api/backups/<op>")
@security.login_required
def api_backups(op):
    d = request.get_json(silent=True) or {}
    try:
        if op == "create":
            note = d.get("note", "")
            return start_job("job_name_backup", lambda log: backups.create("manual", log, note=note))
        if op == "restore":
            if (d.get("confirm") or "").strip().upper() not in ("RESTORE", "RESTAURAR"):
                return fail("err_confirm")
            name = d.get("name", "")
            backups.path_of(name)
            if not dockerapi.state().get("available"):
                return fail("err_no_docker_restore")
            return start_job("job_name_restore", lambda log: backups.restore(name, log))
        if op == "delete":
            if jobs.busy():
                return fail("err_busy", 409)
            backups.path_of(d.get("name", "")).unlink()
            return ok(msg=T("toast_backup_deleted"))
        if op == "schedule":
            s = backups.load_schedule()

            def num(key, lo, hi, cast=int):
                try:
                    return max(lo, min(hi, cast(d.get(key, s[key]))))
                except (TypeError, ValueError):
                    return s[key]
            was = s.get("enabled")
            s.update(enabled=bool(d.get("enabled", s["enabled"])),
                     mode="times" if d.get("mode", s["mode"]) == "times" else "interval",
                     every_hours=num("every_hours", 0.25, 168, float), times=str(d.get("times", s["times"]))[:120],
                     announce=bool(d.get("announce", s["announce"])), keep_auto=num("keep_auto", 0, 1000),
                     keep_manual=num("keep_manual", 0, 1000), keep_safety=num("keep_safety", 0, 1000))
            if s["mode"] == "times" and not backups.parse_times(s["times"]):
                return fail("err_times")
            if s["enabled"] and not was:
                s["anchor"], s["last_run"] = store.now().isoformat(timespec="seconds"), None
            backups.save_schedule(s)
            nxt = backups.next_run(s)
            return ok(next=i18n.fmt_when(g.lang, nxt) if nxt else T("sched_off"))
    except ValueError as exc:
        return fail(str(exc))
    return fail("err_bad_value")
