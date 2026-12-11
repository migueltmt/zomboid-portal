"""Safe stop / start / restart of the game server."""
from . import activity, dockerapi, server


def _announce(text):
    try:
        server.rcon("servermsg " + server.quote(text), timeout=5)
    except server.RconError:
        pass


def stop(log) -> str:
    dockerapi.forget()
    if dockerapi.state().get("running") is False:
        log("job_already_stopped")
        return "job_already_stopped"
    _announce("The server is shutting down in a few seconds.")
    try:
        log("job_saving")
        server.rcon("save", timeout=180)
        log("job_saved")
    except server.RconError as exc:
        log("job_save_failed", error=str(exc))
    log("job_stopping")
    dockerapi.stop(120)
    if not dockerapi.wait_running(False, 90):
        raise dockerapi.DockerError("the container did not stop in time")
    activity.add("server", "act_stopped")
    log("job_stopped")
    return "job_stopped"


def start(log) -> str:
    dockerapi.forget()
    if dockerapi.state().get("running"):
        log("job_already_running")
        return "job_already_running"
    log("job_starting")
    dockerapi.start()
    if not dockerapi.wait_running(True, 60):
        raise dockerapi.DockerError("the container did not start")
    activity.add("server", "act_started")
    from . import options
    options.clear_pending()  # whatever was waiting for a restart is now applied
    log("job_started")
    return "job_started"


def restart(log) -> str:
    if dockerapi.state().get("available"):
        stop(log)
        start(log)
        activity.add("restart", "act_restarted")
        return "job_restarted"
    # Without Docker access: ask the server to quit; Docker brings it back (restart: unless-stopped).
    log("job_restart_rcon")
    _announce("The server restarts in a few seconds.")
    server.rcon("save", timeout=180)
    try:
        server.rcon("quit", timeout=15)
    except server.RconError:
        pass
    activity.add("restart", "act_restarted")
    return "job_restarted"
