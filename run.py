import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError

from backend import calendar_api
from backend.server import serve


def with_calendar(action, log_level="info"):
    os.environ["PLANNER_TOKEN"] = secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "users").write_text("student:" + os.environ["PLANNER_TOKEN"] + "\n")
        config = folder / "radicale.ini"
        config.write_text(f"""[server]
hosts = 127.0.0.1:5233
[logging]
level = {log_level}
[auth]
type = htpasswd
htpasswd_filename = {folder / 'users'}
htpasswd_encryption = plain
[rights]
type = owner_only
[storage]
filesystem_folder = {folder / 'calendar'}
""")
        child = subprocess.Popen([sys.executable, "-m", "radicale", "--config", str(config)])
        try:
            for attempt in range(50):
                if child.poll() is not None:
                    raise RuntimeError("Radicale stopped. Check its message above and port 5233.")
                try:
                    calendar_api.initialize()
                    break
                except URLError:
                    if attempt == 49:
                        raise
                    time.sleep(0.15)
            action()
        except KeyboardInterrupt:
            pass
        finally:
            child.terminate()
            child.wait()


if __name__ == "__main__":
    if "--check" in sys.argv:
        if not __debug__:
            raise SystemExit("Run checks with Python assertions enabled.")
        from tests.verify import check_model
        check_model()
    else:
        with_calendar(serve)
