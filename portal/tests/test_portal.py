import io
import zipfile

from conftest import DOCKER, PASSWORD, RCON, ROOT, csrf, wait_job


def post(c, url, body):
    return c.post(url, json=body, headers={"X-CSRF-Token": c.token})


def test_first_run_setup_then_login(app):
    from zportal import config, security
    (config.DATA / "auth.json").unlink(missing_ok=True)
    c = app.test_client()
    assert c.get("/").headers["Location"].endswith("/setup")
    tok = csrf(c, "/setup")
    r = c.post("/setup", data={"password": "short", "password2": "short", "csrf": tok})
    assert "10" in r.get_data(as_text=True)
    r = c.post("/setup", data={"password": PASSWORD, "password2": PASSWORD, "csrf": tok})
    assert r.status_code == 302 and security.is_setup()
    assert c.get("/").status_code == 200


def test_pages_render_in_both_languages(client):
    for lang, word in (("en", "Dashboard"), ("es", "Panel")):
        client.set_cookie("lang", lang)
        for path in ("/", "/players", "/mods", "/server", "/world", "/console", "/files", "/backups", "/problems", "/versions", "/restarts"):
            r = client.get(path)
            assert r.status_code == 200, (lang, path)
        assert word in client.get("/").get_data(as_text=True)
    client.set_cookie("lang", "en")


def test_discovery_reads_container_settings(client):
    from zportal import server
    info = server.info(0)
    assert info["name"] == "TestServer" and info["rcon_password"] == "rconpass" and info["self_managed_mods"]


def test_csrf_required(client):
    r = client.post("/api/action", json={"act": "save"})
    assert r.status_code == 400


def test_actions(client):
    assert post(client, "/api/action", {"act": "save"}).get_json()["ok"]
    assert post(client, "/api/action", {"act": "message", "text": "Hola"}).get_json()["ok"]
    assert any(c.startswith('servermsg "Hola"') for c in RCON.commands)
    assert not post(client, "/api/action", {"act": "kick", "user": 'x"; quit'}).get_json()["ok"]


def test_players_tracking(client):
    from zportal import players
    RCON.players = ["Domel", "Survivor_92"]
    players.poll()
    snap = players.snapshot()
    names = [p["name"] for p in snap["online"]]
    assert names and set(names) == {"Domel", "Survivor_92"}
    allp = {p["name"]: p for p in snap["all"]}
    assert allp["Domel"]["role"] == "admin" and allp["Griefer_X"]["banned"]
    RCON.players = ["Domel"]
    players.poll()
    snap = players.snapshot()
    assert [p["name"] for p in snap["online"]] == ["Domel"]
    s92 = {p["name"]: p for p in snap["all"]}["Survivor_92"]
    assert s92["sessions"] == 1 and not s92["online"]
    assert "Survivor_92" in client.get("/players").get_data(as_text=True)


def test_options_change_and_undo(client):
    r = post(client, "/api/option", {"file": "server", "key": "PVP", "value": "false"}).get_json()
    assert r["ok"] and r["pending"] == 1
    ini = (ROOT / "zomboid/Server/TestServer.ini").read_text()
    assert "PVP=false" in ini
    assert not post(client, "/api/option", {"file": "server", "key": "RCONPassword", "value": "x"}).get_json()["ok"]
    assert not post(client, "/api/option", {"file": "server", "key": "MaxPlayers", "value": "lots"}).get_json()["ok"]
    r = post(client, "/api/option", {"file": "world", "key": "ZombieLore.Speed", "value": "1"}).get_json()
    assert r["ok"]
    assert "Speed = 1," in (ROOT / "zomboid/Server/TestServer_SandboxVars.lua").read_text()
    assert post(client, "/api/options/undo", {}).get_json()["ok"]
    assert "PVP=true" in (ROOT / "zomboid/Server/TestServer.ini").read_text()
    assert "Speed = 2," in (ROOT / "zomboid/Server/TestServer_SandboxVars.lua").read_text()


def test_mods_lines_b42(client, monkeypatch):
    from zportal import mods
    fake = {"wid": "2875848298", "title": "Better Sorting", "size": 1200000, "updated": 1, "preview": "",
            "mod_ids": ["BetterSorting"], "maps": [], "tags": ["Build 42"], "b42": True}
    monkeypatch.setattr(mods, "lookup", lambda wid: dict(fake, wid=wid))
    r = post(client, "/api/mods/lookup", {"url": "https://steamcommunity.com/sharedfiles/filedetails/?id=2875848298"}).get_json()
    assert r["ok"] and r["mod"]["mod_ids"] == ["BetterSorting"]
    assert post(client, "/api/mods/add", {"wid": "2875848298", "mod_ids": ["BetterSorting"]}).get_json()["ok"]
    assert not post(client, "/api/mods/add", {"wid": "2875848298", "mod_ids": ["BetterSorting"]}).get_json()["ok"]
    lines = mods.lines_for(mods.state())
    assert lines["Mods"] == "\\BetterSorting" and lines["WorkshopItems"] == "2875848298" and lines["Map"] == "Muldraugh, KY"
    assert post(client, "/api/mods/apply", {}).get_json()["ok"]
    j = wait_job(client)
    assert j["state"] == "done", j
    ini = (ROOT / "zomboid/Server/TestServer.ini").read_text()
    assert "Mods=\\BetterSorting" in ini and "WorkshopItems=2875848298" in ini
    assert DOCKER.running


def test_mods_page_survives_steam_text_numbers(client, monkeypatch):
    """Steam sends file_size and times as text; a mod added from a real answer must not break the page."""
    import json as _json
    from zportal import mods, store

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self):
            return _json.dumps({"response": {"publishedfiledetails": [{
                "result": 1, "publishedfileid": "3000000001", "title": "Better Sorting", "file_size": "1200000",
                "time_updated": "1700000000", "consumer_app_id": 108600, "preview_url": "https://x/y.jpg",
                "description": "Mod ID: BetterSorting", "tags": [{"tag": "Build 42"}]}]}}).encode()

    monkeypatch.setattr(mods.urllib.request, "urlopen", lambda *a, **k: Resp())
    assert post(client, "/api/mods/add", {"wid": "3000000001", "mod_ids": ["BetterSorting"]}).get_json()["ok"]
    assert client.get("/mods").status_code == 200
    # a mods.json written by an older portal version with text numbers must also render
    data = store.read_json(mods.FILE, {})
    data["mods"][0]["size"] = "1200000"
    data["mods"][0]["updated"] = "1700000000"
    store.write_json(mods.FILE, data)
    assert client.get("/mods").status_code == 200
    assert client.get("/").status_code == 200


def test_backup_restore_cycle(client):
    world = ROOT / "zomboid/Saves/Multiplayer/TestServer/map/map_1_1.bin"
    world.write_text("world-v1")
    assert post(client, "/api/backups/create", {"note": "test"}).get_json()["ok"]
    assert wait_job(client)["state"] == "done"
    from zportal import backups
    name = next(b["name"] for b in backups.all_backups() if b["kind"] == "manual")
    r = client.get(f"/backups/download/{name}")
    assert r.status_code == 200 and "Saves/Multiplayer/TestServer/map/map_1_1.bin" in zipfile.ZipFile(io.BytesIO(r.data)).namelist()
    world.write_text("world-v2")
    assert not post(client, "/api/backups/restore", {"name": name, "confirm": "no"}).get_json()["ok"]
    assert post(client, "/api/backups/restore", {"name": name, "confirm": "restaurar"}).get_json()["ok"]
    j = wait_job(client)
    assert j["state"] == "done", j
    assert world.read_text() == "world-v1"
    assert any(b["kind"] == "safety" for b in backups.all_backups())
    assert DOCKER.running
    assert client.get("/backups/download/..%2Fdata%2Fauth.json").status_code == 404


def test_stop_and_start(client):
    assert post(client, "/api/action", {"act": "stop"}).get_json()["ok"]
    assert wait_job(client)["state"] == "done" and not DOCKER.running
    assert post(client, "/api/action", {"act": "start"}).get_json()["ok"]
    assert wait_job(client)["state"] == "done" and DOCKER.running


def test_schedule(client):
    r = post(client, "/api/backups/schedule", {"enabled": True, "mode": "times", "times": "04:00, 16:30"}).get_json()
    assert r["ok"]
    assert not post(client, "/api/backups/schedule", {"mode": "times", "times": "25:99"}).get_json()["ok"]
    assert post(client, "/api/backups/schedule", {"mode": "interval", "every_hours": 6}).get_json()["ok"]


def test_console_and_logs(client):
    assert "Players connected" in post(client, "/api/command", {"cmd": "players"}).get_json()["out"]
    lines = client.get("/api/logs").get_json()["lines"]
    kinds = {l["type"] for l in lines}
    assert "spam" in kinds and "info" in kinds
    from zportal import logs
    assert logs.classify("ERROR: Lua  f:0 st:9 at Lua(Mod).OnTick > attempted index: x of non-table: null") == "err"
    assert logs.classify("ERROR: General f:0 st:9 > invalid room metaID 5 in cell 1,2 while reading map_meta.bin") == "spam"


def test_resources_monitor_and_limits(client):
    from zportal import config, resources
    j = client.get("/api/resources").get_json()
    assert j["ok"] and j["cpu"] == 25.0 and j["mem_mb"] == 3200
    assert j["ram_mb"] == 4096 and not j["pending"] and j["cores"] == 0 and j["limits"]["cores"] >= 1
    lim = j["limits"]
    # out of range values are refused
    assert not post(client, "/api/resources", {"ram_gb": 1}).get_json()["ok"]
    assert not post(client, "/api/resources", {"cores": lim["cores"] + 1}).get_json()["ok"]
    # cores change at once through docker update
    r = post(client, "/api/resources", {"cores": 1}).get_json()
    assert r["ok"] and r["cores_changed"] and DOCKER.bodies[-1] == {"NanoCpus": 1_000_000_000}
    assert client.get("/api/resources").get_json()["cores_now"] == 1
    # RAM goes to the file the start-up wrapper reads, and waits for a restart
    r = post(client, "/api/resources", {"ram_gb": 2}).get_json()
    assert r["ok"] and r["ram_changed"]
    assert (config.PZ_DATA / ".portal" / "memory").read_text().strip() == "2048m"
    j = client.get("/api/resources").get_json()
    assert j["pending"] and j["ram_mb"] == 2048 and j["applied_mb"] == 4096
    assert post(client, "/api/action", {"act": "restart"}).get_json()["ok"]
    assert wait_job(client)["state"] == "done"
    j = client.get("/api/resources").get_json()
    assert not j["pending"] and j["applied_mb"] == 2048
    # a re-created container lost its CPU limit: the background check puts it back
    DOCKER.nano_cpus = 0
    resources.keep_cores()
    assert DOCKER.nano_cpus == 1_000_000_000
    post(client, "/api/resources", {"cores": 0})
    assert DOCKER.nano_cpus == 0
    assert "Server resources" in client.get("/").get_data(as_text=True)



def test_files_browse_edit_upload_and_stay_inside(client):
    import io as _io
    from zportal import config
    r = client.get("/files")
    assert r.status_code == 200 and "Server/" in r.get_data(as_text=True)
    assert client.get("/files?root=server&path=Server&open=Server/TestServer.ini").status_code == 200
    # escaping the folders is refused, whatever the spelling
    for bad in ("../data/auth.json", "/etc/passwd", "Server/../../data/auth.json", "..%2Fdata"):
        assert client.get(f"/files/download?root=server&path={bad}").status_code == 404, bad
    assert client.get("/files/download?root=nowhere&path=x").status_code == 404
    (config.PZ_DATA / "link-out").symlink_to(config.DATA)
    assert client.get("/files/download?root=server&path=link-out/auth.json").status_code == 404
    assert not post(client, "/api/files/save", {"root": "server", "path": "link-out/auth.json", "text": "x"}).get_json()["ok"]
    assert post(client, "/api/files/delete", {"root": "server", "path": "link-out"}).get_json()["ok"]
    assert (config.DATA / "auth.json").exists()          # deleting the link left its target alone
    # edit keeps a .bak
    ini = config.PZ_DATA / "Server" / "TestServer.ini"
    before = ini.read_text()
    assert post(client, "/api/files/save", {"root": "server", "path": "Server/TestServer.ini", "text": before + "# hi\n"}).get_json()["ok"]
    assert ini.read_text().endswith("# hi\n") and (ini.parent / "TestServer.ini.bak").read_text() == before
    ini.write_text(before)
    # folders, upload, rename, delete
    assert post(client, "/api/files/mkdir", {"root": "server", "path": "", "name": "maps"}).get_json()["ok"]
    assert not post(client, "/api/files/mkdir", {"root": "server", "path": "", "name": "../x"}).get_json()["ok"]
    assert not post(client, "/api/files/mkdir", {"root": "server", "path": "", "name": "maps"}).get_json()["ok"]
    r = client.post("/api/files/upload", data={"root": "server", "path": "maps", "files": (_io.BytesIO(b"hello"), "note.txt")},
                    headers={"X-CSRF-Token": client.token}, content_type="multipart/form-data")
    assert r.get_json()["ok"] and (config.PZ_DATA / "maps" / "note.txt").read_bytes() == b"hello"
    r = client.post("/api/files/upload", data={"root": "server", "path": "maps", "files": (_io.BytesIO(b"x"), "../../evil.txt")},
                    headers={"X-CSRF-Token": client.token}, content_type="multipart/form-data")
    assert r.get_json()["ok"] and (config.PZ_DATA / "maps" / "evil.txt").exists()   # only the base name is used
    assert client.get("/files/download?root=server&path=maps/note.txt").data == b"hello"
    assert post(client, "/api/files/rename", {"root": "server", "path": "maps/note.txt", "name": "readme.txt"}).get_json()["ok"]
    assert not post(client, "/api/files/rename", {"root": "server", "path": "", "name": "x"}).get_json()["ok"]
    assert not post(client, "/api/files/delete", {"root": "server", "path": ""}).get_json()["ok"]
    assert post(client, "/api/files/delete", {"root": "server", "path": "maps"}).get_json()["ok"]
    assert not (config.PZ_DATA / "maps").exists()
    # binary files are not shown as text
    (config.PZ_DATA / "blob.bin").write_bytes(b"\0\1\2" * 10)
    assert "not a text file" in client.get("/files?root=server&open=blob.bin").get_data(as_text=True)
    (config.PZ_DATA / "blob.bin").unlink()
    assert client.get("/files?root=backups").status_code == 200



def test_game_version_branch_and_start_stop_buttons(client):
    from zportal import config, gameversion
    page = client.get("/").get_data(as_text=True)
    assert 'data-act="start"' in page and 'data-act="stop"' in page and "42.22.2" in page
    g = gameversion.settings()
    assert g["branch"] == "public" and g["version"] == "42.22.2" and g["auto"] and not g["pending"]
    # names that are not a plain branch name are refused
    for bad in ("x; rm -rf /", "", "../a", "a" * 41):
        assert not post(client, "/api/game", {"branch": bad}).get_json()["ok"]
    # update-at-start switch
    assert post(client, "/api/game", {"auto": False}).get_json()["ok"]
    assert (config.PZ_DATA / ".portal" / "update").read_text().strip() == "0" and not gameversion.settings()["auto"]
    assert post(client, "/api/game", {"auto": True}).get_json()["ok"] and gameversion.settings()["auto"]
    # changing the branch: a backup first, then the files the start-up wrapper reads
    n = len(list(config.BACKUPS.glob("safety-*.zip")))
    r = post(client, "/api/game", {"branch": "b41multiplayer"}).get_json()
    assert r["ok"] and r["job"] and wait_job(client)["state"] == "done"
    assert len(list(config.BACKUPS.glob("safety-*.zip"))) == n + 1
    d = config.PZ_DATA / ".portal"
    assert (d / "branch").read_text().strip() == "b41multiplayer" and (d / "update-once").exists()
    g = gameversion.settings()
    assert g["pending"] and g["crosses_build"] and g["kind"] == "b41" and g["applied"] == "public"
    assert "b41multiplayer" in client.get("/").get_data(as_text=True)
    # the restart applies it and the one-time update flag is cleared
    assert post(client, "/api/action", {"act": "restart"}).get_json()["ok"] and wait_job(client)["state"] == "done"
    g = gameversion.settings()
    assert not g["pending"] and g["applied"] == "b41multiplayer" and not (d / "update-once").exists()
    # back to stable (same build family as before): no warning
    post(client, "/api/game", {"branch": "public"})
    assert wait_job(client)["state"] == "done" and gameversion.settings()["pending"]


def test_portal_update_check_and_button(client, monkeypatch):
    import http.server
    import threading
    import time
    from zportal import config, store, updates

    class Resp:
        def __init__(self, data):
            self.data = data

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=-1):
            return self.data

    answer = {"v": b"9.9.9\n"}
    monkeypatch.setattr(updates.urllib.request, "urlopen", lambda req, timeout=0: Resp(answer["v"]))
    updates.FILE.unlink(missing_ok=True)
    j = client.get("/api/update").get_json()
    assert j["ok"] and j["latest"] == "9.9.9" and j["available"] and not j["can_update"] and j["current"] == config.VERSION
    assert "9.9.9" in client.get("/").get_data(as_text=True)          # the dashboard shows the cached answer
    # an answer that is not a version number is ignored; the old one stays
    store.write_json(updates.FILE, {"latest": "1.0.0", "epoch": 0})
    answer["v"] = b"<html>oops</html>"
    j = client.get("/api/update?force=1").get_json()
    assert j["latest"] == "1.0.0" and not j["available"] and j["error"]
    # the button needs the updater
    assert not post(client, "/api/update", {}).get_json()["ok"]
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(401); self.end_headers()

        def do_POST(self):
            seen.append((self.path, self.headers.get("Authorization")))
            self.send_response(200); self.end_headers(); self.wfile.write(b"{}")

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(config, "UPDATER_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setattr(config, "UPDATER_TOKEN", "tok-123")
    assert post(client, "/api/update", {}).get_json()["ok"]
    for _ in range(30):
        if seen:
            break
        time.sleep(0.1)
    assert seen == [("/v1/update", "Bearer tok-123")]
    srv.shutdown()
    monkeypatch.setattr(config, "UPDATER_URL", "http://127.0.0.1:1")   # nothing there
    r = post(client, "/api/update", {})
    assert r.status_code == 502 and not r.get_json()["ok"]


def test_version_file_matches_code():
    from pathlib import Path
    from zportal import config
    assert (Path(__file__).resolve().parents[2] / "VERSION").read_text().strip() == config.VERSION


def test_normal_build42_noise_is_hidden_but_real_problems_are_not():
    from zportal import logs
    for line in ("WARN : General f:0 st:1 at XuiSkin$EntityUiStyle.Load > Could not find icon: Build_WallBrick, script = Brick Wall",
                 "ERROR: Sound f:0 st:1 at BrokenFences.addBrokenTiles > Missing ThumpSound for breakable object fencing_01_1",
                 'WARN : Lua f:0 st:1 at Lua(Vanilla).ISCampingMenu.lua > require("Camping/CCampfireSystem") failed',
                 "zombie.core.properties.IsoPropertyType$IsoPropertyTypeNotFoundException: Property Name not found: WindowShape",
                 "ERROR: Lua f:0 st:1 at Lua(Vanilla).handleMannequinZone > ERROR: Mannequin zone missing properties in media/maps"):
        assert logs.classify(line) == "spam", line
    assert logs.classify("ERROR: General f:0 st:1 at GameServer > Roles.getDefaultForAdmin() is null") == "err"
    assert logs.classify("LOG  : Network f:0 st:1> *** SERVER STARTED ****") == "info"
    assert logs.classify("Save failed: disk full") != "spam"


def test_changelog_has_the_current_version():
    from pathlib import Path
    from zportal import config
    text = (Path(__file__).resolve().parents[2] / "CHANGELOG.md").read_text()
    assert f"\n## {config.VERSION}\n" in text


def test_login_lockout(app):
    c = app.test_client()
    for _ in range(5):
        tok = csrf(c, "/login")
        c.post("/login", data={"password": "nope", "csrf": tok})
    tok = csrf(c, "/login")
    r = c.post("/login", data={"password": PASSWORD, "csrf": tok})
    assert r.status_code == 200 and ("15" in r.get_data(as_text=True))


def test_secret_key_same_for_workers_started_together(tmp_path, monkeypatch):
    """Two workers making the key at once must both get the same, full key."""
    import multiprocessing as mp
    from zportal import config
    monkeypatch.setattr(config, "DATA", tmp_path)
    ctx = mp.get_context("fork")
    for _ in range(20):
        (tmp_path / "secret.key").unlink(missing_ok=True)
        q = ctx.Queue()
        procs = [ctx.Process(target=_key_worker, args=(q,)) for _ in range(4)]
        for p in procs:
            p.start()
        keys = [q.get(timeout=10) for _ in procs]
        for p in procs:
            p.join()
        assert len(set(keys)) == 1 and len(keys[0]) >= 32


def _key_worker(q):
    from zportal import security
    q.put(security.secret_key())



REAL_LOG = """LOG  : General      f:0 st:1> version=42.22.2 3d39148846
ERROR: General      f:0 st:5 at Old.thing    > this error is from the start before this one
LOG  : General      f:0 st:130,872,272> version=42.22.2 3d39148846
LOG  : General      f:0 st:130,872,272> AnimNode.Parse threw an exception reading file: /home/steam/pz-dedicated/steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/AnimSets/player-vehicle/aim/damn_aim_down_spear.xml
ERROR: General      f:0 st:130,872,272> AnimNode.Parse> Exception thrown
\tzombie.util.PZXmlParserException: Exception thrown while parsing XML file "steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/animsets/player-vehicle/aim/damn_aim_down.xml"
  Caused by:
    java.io.FileNotFoundException: steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/animsets/player-vehicle/aim/damn_aim_down.xml (No such file or directory) at PZXmlUtil.parseXml(PZXmlUtil.java:56).
LOG  : General      f:0 st:130,872,273> AnimNode.Parse threw an exception reading file: /home/steam/pz-dedicated/steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/AnimSets/player-vehicle/aim/damn_aim_2handed.xml
ERROR: General      f:0 st:130,872,273> AnimNode.Parse> Exception thrown
\tzombie.util.PZXmlParserException: Exception thrown while parsing XML file "steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/animsets/player-vehicle/aim/damn_aim_default.xml"
  Caused by:
    java.io.FileNotFoundException: steamapps/workshop/content/108600/3171167894/mods/damnlib/common/media/animsets/player-vehicle/aim/damn_aim_default.xml (No such file or directory) at PZXmlUtil.parseXml(PZXmlUtil.java:56).
ERROR: Lua          f:0 st:130,942,114 at Lua(Vanilla).handleMannequinZone    > ERROR: Mannequin zone missing properties in media/maps/Muldraugh, KY/objects.lua coords: 13583, 1299, 0
ERROR: General      f:0 st:130,943,181 at Basements.mergeRoomsOntoMetaCell    > duplicate RoomDef.metaID for room at 10707,9484,0
WARN : Sprite       f:0 st:125,937,936 at IsoSpriteManager.AddSprite          > duplicate texture f_bushes_2_18 ignore ID=1061906, use ID=457746
ERROR: Lua          f:0 st:130,950,000 at Lua(Mod).OnTick    > attempted index: x of non-table: null
LOG  : Network      f:0 st:130,960,000> *** SERVER STARTED ****
"""


def test_problems_finds_the_mod_and_ignores_noise(client):
    from zportal import problems, server
    lines = REAL_LOG.splitlines()
    listed = [{"wid": "3171167894", "title": "DAMN Lib", "mod_ids": ["damnlib"], "enabled_ids": ["damnlib"], "enabled": True}]
    # only the last start counts
    start = max(i for i, ln in enumerate(lines) if problems.START_RE.search(ln))
    found = problems.analyze(lines[start:], listed)
    kinds = {(p["kind"], p["mod"]["title"] if p["mod"] else None): p for p in found}
    miss = kinds[("file_missing", "DAMN Lib")]
    assert miss["count"] == 2 and miss["mod"]["known"] and miss["mod"]["wid"] == "3171167894"
    assert "aim/damn_aim_default.xml" in miss["examples"]
    assert ("script", None) in kinds  # a Lua error with no clear mod
    # the normal Build 42 messages and the old start are not reported
    assert len(found) == 2
    # the same folder name is matched to a mod that is in the list by its Mod ID even without a Workshop id
    other = problems.analyze(["ERROR: General f:0 st:1> boom", "  java.io.FileNotFoundException: C:/x/mods/damnlib/media/a.xml (nope)"], listed)
    assert other[0]["mod"]["title"] == "DAMN Lib"


def test_problems_page_and_badge(client, monkeypatch):
    from zportal import problems, server
    path = server.info()["log"]
    original = open(path).read()
    try:
        open(path, "w").write(REAL_LOG)
        problems._cache.update(key=None, v=None)
        r = client.get("/problems?scan=1")
        html = r.get_data(as_text=True)
        assert r.status_code == 200 and "damnlib" in html.lower() or "DAMN" in html
        assert "badge warn" in client.get("/").get_data(as_text=True)
        client.set_cookie("lang", "es")
        assert "Problemas" in client.get("/problems").get_data(as_text=True)
        client.set_cookie("lang", "en")
    finally:
        open(path, "w").write(original)
        problems._cache.update(key=None, v=None)
    left = problems.scan(force=True)["problems"]
    assert not left, left
    assert "badge warn" not in client.get("/").get_data(as_text=True)
    assert "No problems found" in client.get("/problems?scan=1").get_data(as_text=True)


def test_logs_hide_passwords(client):
    from zportal import config, logs, server
    path = server.info()["log"]
    original = open(path).read()
    try:
        open(path, "w").write("LOG  : General f:0 st:1> version=42.22.2 3d39148846\n"
                              "LOG  : General f:0 st:2> ADMINPASSWORD=Sup3rSecretValue created the admin user\n"
                              "LOG  : General f:0 st:3> adminpassword: otherSecret99\n")
        server._info.update(t=0.0, v=None)
        text = str(client.get("/api/logs").get_json())
        assert "Sup3rSecretValue" not in text and "otherSecret99" not in text and "********" in text
    finally:
        open(path, "w").write(original)
        server._info.update(t=0.0, v=None)
    assert logs.mask("password = hunter22 ok") == "password = ******** ok"
    assert "Large Bucket" and logs.classify("ERROR: General f:0 st:5> Sanitizing container name 'Large Bucket', name may not contain whitespaces.") == "spam"


def test_problems_config_checks(client, monkeypatch):
    from zportal import problems, server
    real = server.info
    def fake_info(*a, **k):
        v = dict(real(*a, **k)); v.update(soft_reset=True, name="My Server"); return v
    monkeypatch.setattr(server, "info", fake_info)
    kinds = {p["kind"] for p in problems._config([])}
    assert {"soft_reset", "bad_name"} <= kinds


def test_problems_ignores_missing_optional_folder():
    from zportal import problems
    lines = ["LOG  : General f:0 st:1> version=42.22.2 3d39148846",
             "ERROR: General      f:0 st:157,825,018> AdvancedAnimator$1.visitFileFailed> Exception thrown",
             "\tjava.nio.file.NoSuchFileException: /home/steam/pz-dedicated/steamapps/workshop/content/108600/3852406214/mods/Chopper/common/media/actiongroups at UnixException.translateToIOException(null:-1).",
             "\tStack trace:"]
    assert problems.analyze(lines, []) == []
    lines[2] = lines[2].replace("actiongroups", "animsets/x.xml")
    assert len(problems.analyze(lines, [])) == 1


def test_versions_page_and_changelog_copy(client):
    from pathlib import Path
    from zportal import changelog, config
    root = Path(__file__).resolve().parents[2] / "CHANGELOG.md"
    if root.exists():  # the copy inside the portal must be the same file
        assert root.read_text(encoding="utf-8") == changelog.LOCAL.read_text(encoding="utf-8"), "copy CHANGELOG.md to portal/zportal/changelog.md"
    vs = changelog.versions(fetch=False)
    assert vs[0]["version"] == config.VERSION and vs[0]["state"] == "installed"
    assert any(v["version"] == "1.0.0" for v in vs) and all(v["en"] and v["es"] for v in vs)
    client.set_cookie("lang", "es")
    html = client.get("/versions").get_data(as_text=True)
    assert "Versiones" in html and "Instalada" in html and "<code>" in html
    assert str(changelog.inline("<b>x</b> **y**")) == "&lt;b&gt;x&lt;/b&gt; <b>y</b>"


def test_restart_schedule_and_warnings(client, monkeypatch):
    from datetime import datetime, timedelta
    from zportal import config, restarts, jobs, server, store
    s = restarts.load()
    s.update(enabled=True, times="04:00 16:00", days=[0, 1, 2, 3, 4, 5, 6], announce=True, handled=None, warned={})
    t0 = datetime(2026, 12, 14, 3, 0, tzinfo=config.TZ)
    assert [o.hour for o in restarts.occurrences(s, t0, 3)] == [4, 16, 4]
    s["days"] = [0]  # Mondays only: 2026-12-14 is a Monday
    assert restarts.occurrences(s, t0 + timedelta(hours=2), 1)[0].date() == datetime(2026, 12, 14).date() and \
        restarts.occurrences(s, t0 + timedelta(hours=14), 1)[0].date() == datetime(2026, 12, 21).date()
    s["days"] = [0, 1, 2, 3, 4, 5, 6]
    restarts.save(s)

    said, started = [], []
    clock = {"now": datetime(2026, 12, 14, 3, 29, 50, tzinfo=config.TZ)}
    monkeypatch.setattr(store, "now", lambda: clock["now"])
    monkeypatch.setattr(restarts, "_say", lambda text: said.append(text))
    monkeypatch.setattr(restarts.jobs, "busy", lambda: False)
    monkeypatch.setattr(restarts.jobs, "start", lambda *a, **k: started.append(a[0]))
    for at in ((3, 29, 50), (3, 30, 1), (3, 40, 1), (3, 45, 1), (3, 50, 1), (3, 55, 1), (3, 58, 1), (3, 59, 1), (3, 59, 31), (3, 59, 51)):
        clock["now"] = datetime(2026, 12, 14, *at, tzinfo=config.TZ)
        restarts.tick()
        restarts.tick()  # a second tick never repeats a warning
    got = [w.split("restart in ")[1].split(".")[0] for w in said]
    assert got == ["30 minutes", "20 minutes", "15 minutes", "10 minutes", "5 minutes", "2 minutes", "1 minute", "30 seconds", "10 seconds"], got
    assert not started
    clock["now"] = datetime(2026, 12, 14, 4, 0, 2, tzinfo=config.TZ)
    restarts.tick()
    assert started == ["job_name_auto_restart"]
    restarts.tick()  # the same restart is not started twice
    assert started == ["job_name_auto_restart"] and restarts.load()["handled"].startswith("2026-12-14T04:00")
    # a restart missed by more than the grace time is skipped, not run late
    clock["now"] = datetime(2026, 12, 14, 16, 5, 0, tzinfo=config.TZ)
    restarts.skipped_check(); restarts.tick()
    assert started == ["job_name_auto_restart"] and restarts.load()["last_result"].startswith("skipped")
    # the page and the API
    r = post(client, "/api/restarts/save", {"enabled": True, "times": "05:00", "days": [1, 2], "announce": False})
    assert r.get_json()["ok"] and restarts.load()["days"] == [1, 2]
    assert not post(client, "/api/restarts/save", {"times": "nonsense"}).get_json()["ok"]
    assert not post(client, "/api/restarts/save", {"times": "05:00", "days": []}).get_json()["ok"]
    client.set_cookie("lang", "es")
    assert "Reinicios automáticos" in client.get("/restarts").get_data(as_text=True)
