"""Calendar decisions after model.py has computed the five expected utilities."""

from datetime import datetime, time, timedelta
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Vancouver")


def session_uid(exam_uid, day):
    # One replaceable study session for this exam and planning date.
    return str(uuid5(NAMESPACE_URL, "cosc329/" + exam_uid + "/" + day.isoformat()))


def focus_topic(names, hard, secure):
    # Unmastered first, then hard, then the displayed concept order.
    best = 0
    for i in range(1, len(names)):
        if (secure[i], -hard[i]) < (secure[best], -hard[best]):
            best = i
    return names[best]


def available_slot(day, deadline, minutes, entries, own_uid, now, requested_start=None):
    start = requested_start or datetime.combine(day, time(9), ZONE)
    end = min(datetime.combine(day, time(21), ZONE), deadline)
    duration = timedelta(minutes=minutes)
    while start + duration <= end:
        if start >= now:
            free = True
            for event in entries:
                if event["kind"] == "rest":
                    continue
                if event["uid"] == own_uid and event["kind"] == "study" and event["start"] > now:
                    continue
                if start < event["end"] and event["start"] < start + duration:
                    free = False
                    break
            if free:
                return start
        if requested_start is not None:
            return None  # An exact start allows only this one interval.
        start += timedelta(minutes=30)
    return None


def choose_feasible(rows, day, deadline, entries, own_uid, now, requested_start=None):
    best = 0  # Rest always fits.
    for index, row in enumerate(rows):
        row["start"] = None
        row["fits"] = True
        if row["minutes"]:
            row["start"] = available_slot(day, deadline, row["minutes"], entries, own_uid, now, requested_start)
            row["fits"] = row["start"] is not None
        if row["fits"] and row["eu"] > rows[best]["eu"]:
            best = index
    return best
