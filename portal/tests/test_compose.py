"""docker-compose.zimaos.yml must be exactly what install.sh makes from docker-compose.yml."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_zimaos_compose_is_in_sync():
    made = subprocess.run(
        ["bash", "-c", 'source <(sed -n "/^to_folders() {/,/^}/p" install.sh); to_folders /DATA/AppData/zomboid-portal < docker-compose.yml'],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert made == (ROOT / "docker-compose.zimaos.yml").read_text(), \
        "run the command in this test and save its output as docker-compose.zimaos.yml"
    assert "zomboid-data:" not in made and "/DATA/AppData/zomboid-portal/server:/home/steam/Zomboid" in made


import json
import os
import shutil

import pytest

needs_docker = pytest.mark.skipif(shutil.which("docker") is None, reason="docker is not installed")


def _config():
    out = subprocess.run(["docker", "compose", "-f", "docker-compose.yml", "config", "--format", "json"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return json.loads(out)


@needs_docker
def test_only_the_guard_and_the_updater_touch_the_docker_socket():
    svc = _config()["services"]
    with_socket = {n for n, s in svc.items() if any("docker.sock" in (v.get("source") or "") for v in s.get("volumes", []))}
    assert with_socket == {"docker-guard", "updater"}
    assert not svc["updater"].get("ports")                       # nothing is published
    assert set(svc["updater"]["networks"]) == {"updates"} and "updates" in svc["portal"]["networks"]
    assert svc["updater"]["environment"]["WATCHTOWER_HTTP_API_TOKEN"] == svc["portal"]["environment"]["UPDATER_TOKEN"]
    assert svc["portal"]["labels"]["com.centurylinklabs.watchtower.enable"] == "true"   # only the portal may be updated
    assert "--label-enable" in svc["updater"]["command"]


@needs_docker
def test_game_entrypoint_has_no_dollar_signs():
    """ZimaOS cannot import compose files with $ in them, so the start-up logic lives in a script file."""
    text = (ROOT / "docker-compose.yml").read_text()
    assert "$" not in text and "$" not in (ROOT / "docker-compose.zimaos.yml").read_text()
    ep = _config()["services"]["zomboid"]["entrypoint"]
    assert ep[:2] == ["/bin/bash", "-c"] and ".portal/start.sh" in ep[2]


def test_start_wrapper_reads_the_portal_files(tmp_path):
    """Runs the start-up script the portal installs, with a fake game script."""
    script = (ROOT / "portal" / "zportal" / "start.sh").read_text()
    data = tmp_path / "Zomboid"
    (data / ".portal").mkdir(parents=True)
    entry = tmp_path / "entry.sh"
    entry.write_text('#!/bin/bash\necho "MIN=$MIN_MEMORY MAX=$MAX_MEMORY MEM=$MEMORY BRANCH=$STEAMAPPBRANCH FU=$FORCEUPDATE"\n')
    entry.chmod(0o755)
    path = tmp_path / "start.sh"
    path.write_text(script.replace("/home/steam/Zomboid", str(data)).replace("/server/scripts/entry.sh", str(entry)))

    def run(**files):
        for name in ("memory", "branch", "update", "update-once"):
            (data / ".portal" / name).unlink(missing_ok=True)
        for name, text in files.items():
            (data / ".portal" / name.replace("_", "-")).write_text(text)
        out = subprocess.run(["bash", str(path)], capture_output=True, text=True, check=True,
                             env={**os.environ, "MEMORY": "4096m", "FORCEUPDATE": "1"}).stdout
        return dict(p.split("=", 1) for p in out.splitlines()[-1].split())

    d = run()
    assert d == {"MIN": "1024m", "MAX": "4096m", "MEM": "", "BRANCH": "", "FU": "1"}
    d = run(memory="6144m\n", branch="b41multiplayer\n", update="0\n")
    assert (d["MIN"], d["MAX"], d["BRANCH"], d["FU"]) == ("1024m", "6144m", "b41multiplayer", "0")
    assert run(branch="b41multiplayer", update="0", update_once="1")["FU"] == "1"        # a changed branch is always downloaded
    d = run(memory="abc", branch="$(touch /tmp/pwned)")                                    # junk is ignored
    assert d["MAX"] == "4096m" and d["BRANCH"] == ""


def test_portal_installs_the_start_script(app):
    from zportal import config
    f = config.PZ_DATA / ".portal" / "start.sh"
    assert f.read_text() == (ROOT / "portal" / "zportal" / "start.sh").read_text() and os.access(f, os.X_OK)
