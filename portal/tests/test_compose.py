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
