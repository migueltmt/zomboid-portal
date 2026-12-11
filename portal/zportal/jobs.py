"""Long tasks (backups, restores, restarts) run in the background, one at a time.
Their progress is kept in a file so every page can show it."""
import fcntl
import threading
import time

from . import config, store

JOB_FILE = config.DATA / "job.json"
JOB_LOCK = config.DATA / ".job.lock"


class Busy(Exception):
    pass


def status() -> dict:
    st = store.read_json(JOB_FILE, {"state": "idle"})
    if st.get("state") in ("done", "error") and time.time() - st.get("finished_epoch", 0) > 600:
        return {"state": "idle"}  # finished long ago: nothing to show
    if st.get("state") == "running":
        try:  # nobody holds the lock: the portal restarted in the middle of the task
            with open(JOB_LOCK, "a") as fd:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(fd, fcntl.LOCK_UN)
            st.update(state="error", result="The task was interrupted (the portal restarted). / La tarea se interrumpió (el portal se reinició).")
            store.write_json(JOB_FILE, st)
        except BlockingIOError:
            pass
    return st


def busy() -> bool:
    return status().get("state") == "running"


def start(name_key: str, fn, lang: str = "en", *, wait_lock: bool = False, **name_params) -> None:
    """Run fn(log) in a thread. log(key, **params) adds a translated progress line."""
    from .i18n import t
    fd = open(JOB_LOCK, "a")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait_lock else fcntl.LOCK_NB))
    except BlockingIOError:
        fd.close()
        raise Busy()
    st = {"state": "running", "name": t(lang, name_key, **name_params), "log": [],
          "started": store.now().strftime("%Y-%m-%d %H:%M:%S")}
    store.write_json(JOB_FILE, st)

    def log(key, **params):
        st["log"].append(f"{store.now():%H:%M:%S}  {t(lang, key, **params)}")
        st["log"] = st["log"][-200:]
        store.write_json(JOB_FILE, st)

    def run():
        try:
            st["result"] = t(lang, fn(log) or "job_done")
            st["state"] = "done"
        except Exception as exc:  # noqa: BLE001 - shown to the user
            st["state"], st["result"] = "error", str(exc)
            log("job_error", error=str(exc))
        finally:
            st["finished"] = store.now().strftime("%Y-%m-%d %H:%M:%S")
            st["finished_epoch"] = time.time()
            store.write_json(JOB_FILE, st)
            fcntl.flock(fd, fcntl.LOCK_UN)
            fd.close()

    threading.Thread(target=run, daemon=True).start()
