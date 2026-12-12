import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fakes import FakeDocker, FakeRcon, make_world  # noqa: E402

ROOT = Path(tempfile.mkdtemp(prefix="zp-test-"))
RCON = FakeRcon()
DOCKER = FakeDocker(str(ROOT / "docker.sock"))
make_world(ROOT / "zomboid", port=RCON.port)
os.environ.update(PZ_DATA_DIR=str(ROOT / "zomboid"), PORTAL_DATA_DIR=str(ROOT / "data"), BACKUP_DIR=str(ROOT / "backups"),
                  DOCKER_HOST=f"unix://{ROOT / 'docker.sock'}", PORTAL_BACKGROUND="0", TZ="America/New_York")

from zportal import create_app  # noqa: E402

PASSWORD = "a-good-long-password"


def csrf(client, path="/login"):
    import re
    html = client.get(path).get_data(as_text=True)
    m = re.search(r'name="csrf"\s+(?:content|value)="([^"]+)"', html) or re.search(r'value="([^"]+)" name="csrf"', html)
    return m.group(1)


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture
def client(app):
    c = app.test_client()
    from zportal import security
    if not security.is_setup():
        security.set_password(PASSWORD)
        time.sleep(0.01)
    security.FAILS_FILE.unlink(missing_ok=True)  # an earlier test may have used up the wrong-password attempts
    tok = csrf(c, "/login")
    r = c.post("/login", data={"password": PASSWORD, "csrf": tok})
    assert r.status_code == 302, r.get_data(as_text=True)[:300]
    c.token = csrf(c, "/")
    return c


def wait_job(client, seconds=20):
    for _ in range(seconds * 10):
        j = client.get("/api/job").get_json()
        if j.get("state") != "running":
            return j
        time.sleep(0.1)
    raise AssertionError("job did not finish")
