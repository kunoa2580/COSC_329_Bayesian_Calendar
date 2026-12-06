from datetime import datetime, time, timedelta
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Vancouver")


def session_uid(exam_uid, day):
    return str(uuid5(NAMESPACE_URL, "cosc329/" + exam_uid + "/" + day.isoformat()))


def focus_topic(names, hard, secure):
    best = min(range(len(names)), key=lambda i: (secure[i], -hard[i]))
    return names[best]


def available_slot(day, deadline, minutes, entries, own_uid, now, requested_start=None):
    start = requested_start or datetime.combine(day, time(9), ZONE)
    end = min(datetime.combine(day, time(21), ZONE), deadline)
    duration = timedelta(minutes=minutes)
    busy = [
        event for event in entries
        if event["kind"] != "rest"
        and not (event["uid"] == own_uid and event["kind"] == "study" and event["start"] > now)
    ]
    while start + duration <= end:
        if start >= now and not any(start < e["end"] and e["start"] < start + duration for e in busy):
            return start
        if requested_start is not None:
            return None
        start += timedelta(minutes=30)
    return None


def choose_feasible(rows, day, deadline, entries, own_uid, now, requested_start=None):
    best = 0
    for index, row in enumerate(rows):
        row["start"] = None
        row["fits"] = True
        if row["minutes"]:
            row["start"] = available_slot(day, deadline, row["minutes"], entries, own_uid, now, requested_start)
            row["fits"] = row["start"] is not None
        if row["fits"] and row["eu"] > rows[best]["eu"]:
            best = index
    return best
