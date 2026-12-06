"""Start a private loopback CalDAV server, then open the planner. Ctrl+C stops both."""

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


def main():
    check = "--check" in sys.argv
    os.environ["PLANNER_TOKEN"] = secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        storage = folder / "calendar"
        (folder / "users").write_text("student:" + os.environ["PLANNER_TOKEN"] + "\n")
        config = folder / "radicale.ini"
        config.write_text(f"""[server]
hosts = 127.0.0.1:5233
[auth]
type = htpasswd
htpasswd_filename = {folder / 'users'}
htpasswd_encryption = plain
[rights]
type = owner_only
[storage]
filesystem_folder = {storage}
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
            if check:
                from tests.verify import check_stack
                check_stack()
            else:
                serve()
        except KeyboardInterrupt:
            pass
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait()


if __name__ == "__main__":
    main()
