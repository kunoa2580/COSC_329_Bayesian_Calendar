"""Small localhost UI. Calendar access lives in calendar_api; all inference is in model."""

import json
import os
from datetime import date, datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from uuid import uuid4

from backend import calendar_api as calendar
from model.bayesian import CONCEPTS, decide
from model.planning import ZONE, choose_feasible, focus_topic, session_uid

ROOT = Path(__file__).resolve().parents[1]
# Compose publishes the web port only on the host loopback interface.
IN_CONTAINER = os.environ.get("PLANNER_CONTAINER") == "1"
ADDRESS = ("0.0.0.0" if IN_CONTAINER else "127.0.0.1", 8787)


def public_event(item):
    return {"uid": item["uid"], "kind": item["kind"], "title": item["title"], "totalDays": item["totalDays"],
            "start": item["start"].astimezone(ZONE).isoformat(),
            "end": item["end"].astimezone(ZONE).isoformat()}


def bits(value):
    if not isinstance(value, list) or len(value) != len(CONCEPTS) or any(type(x) != int or x not in (0, 1) for x in value):
        raise ValueError("Choose difficulty and mastery for all four concepts.")
    return value


def exam_input(data):
    title = data["title"].strip()
    if not title or len(title) > 80:
        raise ValueError("Enter an exam name of 1–80 characters.")
    start = datetime.fromisoformat(data["examStart"])
    # Browser sends a wall time explicitly labelled as Vancouver time.
    if start.tzinfo is not None:
        raise ValueError("Enter the exam in local Vancouver time.")
    return title, start.replace(tzinfo=ZONE)


def study_start(value, day, deadline, now):
    if value is None or value == "":
        return None  # Automatic scheduling.
    try:
        clock = time.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Enter the study start time as HH:MM in Vancouver time.")
    if value != clock.strftime("%H:%M") or not time(9) <= clock < time(21):
        raise ValueError("Choose a study start between 09:00 and 20:59 in Vancouver time.")
    start = datetime.combine(day, clock, ZONE)
    if start < now or start >= deadline:
        raise ValueError("Choose a study start in the future and before the exam.")
    return start


def run_action(operation, data, now):
    entries = calendar.events()
    if operation == "state":
        return {"now": now.isoformat(), "events": [public_event(e) for e in entries]}
    total = data.get("totalDays")
    if type(total) != int or total < 0:
        raise ValueError("Enter the total number of preparation days as a whole number of 0 or more.")
    if operation == "exam":
        title, start = exam_input(data)
        if start <= now:
            raise ValueError("Choose an upcoming exam time.")
        uid = str(uuid4())
        # Identical retries refer to the same exam.
        for item in entries:
            if item["kind"] == "exam" and item["title"] == title and item["start"] == start:
                if item["totalDays"] != total:
                    calendar.save(item["uid"], title, "exam", start, item["end"], now, item, total)
                return {"uid": item["uid"]}
        calendar.save(uid, title, "exam", start, start + timedelta(hours=1), now, total_days=total)
        return {"uid": uid}

    if operation not in ("preview", "apply", "window"):
        raise ValueError("Unknown planner operation.")
    exam_uid = data.get("exam", "")
    if exam_uid:
        matches = [e for e in entries if e["uid"] == exam_uid and e["kind"] == "exam"]
        if not matches:
            raise ValueError("Refresh the calendar and choose an upcoming exam.")
        exam = matches[0]
        if operation == "window":
            calendar.save(exam_uid, exam["title"], "exam", exam["start"], exam["end"], now, exam, total)
            return {"uid": exam_uid}
        title, deadline = exam["title"], exam["start"].astimezone(ZONE)
    else:
        if operation in ("apply", "window"):
            raise ValueError("Save the exam before applying a plan.")
        title, deadline = exam_input(data)
    day = date.fromisoformat(data["day"])
    if deadline <= now or day < now.date() or day > deadline.date():
        raise ValueError("Choose a planning day from today through the exam date.")
    requested_start = study_start(data.get("studyStart"), day, deadline, now)
    hard, secure = bits(data["hard"]), bits(data["secure"])
    current_stress, cost = data["stress"], data["cost"]
    if type(cost) != int or not 1 <= cost <= 10:
        raise ValueError("Choose a stress penalty from 1 to 10.")

    days_left = (deadline.date() - day).days
    rows, preferred = decide(hard, secure, current_stress, data.get("cram"), total, days_left, cost)
    uid = session_uid(exam_uid, day)
    previous = next((e for e in entries if e["uid"] == uid), None)
    if previous and previous["kind"] == "study" and previous["start"] <= now:
        raise ValueError("This day's session has already started. Choose a later planning day.")
    best = choose_feasible(rows, day, deadline, entries, uid, now, requested_start)
    choice = rows[best]
    topic = focus_topic(CONCEPTS, hard, secure)
    message = ""
    if operation == "apply":
        if requested_start and data.get("previewedAction", best) != best:
            raise ValueError("Calendar availability changed. Compare actions again before applying.")
        if best == 0:
            kind = "rest"
            start = datetime.combine(day, time.min, ZONE)
            end = start + timedelta(days=1)
            label = choice["name"] + " · " + title
        else:
            kind = "study"
            start = choice["start"]
            end = start + timedelta(minutes=choice["minutes"])
            label = choice["name"] + " · " + topic + " · " + title
        if previous and previous["kind"] == kind and previous["start"] == start and previous["end"] == end and previous["title"] == label:
            message = "Already on your calendar."
        else:
            calendar.save(uid, label, kind, start, end, now, previous)
            message = "Rest day saved as an all-day event." if best == 0 else "Study session saved to the local calendar."
    for row in rows:
        if row["start"]:
            row["start"] = row["start"].isoformat()
    return {"rows": rows, "best": best, "preferred": preferred, "topic": topic,
            "days": days_left, "message": message}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, kind, body):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Only expose the UI and the two public model references.
        files = {
            "/": ("frontend/index.html", "text/html; charset=utf-8"),
            "/style.css": ("frontend/style.css", "text/css; charset=utf-8"),
            "/ui.js": ("frontend/ui.js", "text/javascript; charset=utf-8"),
            "/model-guide": ("frontend/model-guide.html", "text/html; charset=utf-8"),
            "/MODEL.md": ("documentation/MODEL.md", "text/plain; charset=utf-8"),
            "/documentation/MODEL.md": ("documentation/MODEL.md", "text/plain; charset=utf-8"),
            "/documentation/bayes-net.svg": ("documentation/bayes-net.svg", "image/svg+xml"),
        }
        if self.path not in files:
            self.send_error(404)
            return
        filename, kind = files[self.path]
        self.reply(200, kind, (ROOT / filename).read_bytes())

    def do_POST(self):
        if self.headers.get("Host") not in ("127.0.0.1:8787", "localhost:8787") or self.headers.get("Content-Type") != "application/json":
            self.send_error(403)
            return
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 10000:
                raise ValueError("Request size is out of range.")
            data = json.loads(self.rfile.read(length))
            result = run_action(self.path.removeprefix("/api/"), data, datetime.now(ZONE))
            status = 200
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            status, result = 400, {"error": str(error)}
        except HTTPError as error:
            status, result = 409, {"error": f"Calendar returned HTTP {error.code}. Refresh and retry."}
        except (URLError, TimeoutError) as error:
            status, result = 503, {"error": "Local calendar is unavailable. Restart the planner."}
        except Exception:
            import traceback
            traceback.print_exc()
            status, result = 500, {"error": "Planner error. See the terminal for details."}
        self.reply(status, "application/json", json.dumps(result).encode())


def serve():
    with HTTPServer(ADDRESS, Handler) as server:
        print("Study Planner is ready at http://127.0.0.1:8787", flush=True)
        if not IN_CONTAINER:
            import webbrowser
            webbrowser.open("http://127.0.0.1:8787")
        server.serve_forever()
