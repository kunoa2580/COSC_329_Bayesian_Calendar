"""Local Radicale adapter. The planner reads and writes one dedicated collection."""

import base64
import os
import xml.etree.ElementTree as ET
from datetime import datetime, time, timezone
from model.planning import ZONE
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID

from icalendar import Calendar, Event

BASE = "http://127.0.0.1:5233/student/"
COLLECTION = "study-planner/"
NS = {"d": "DAV:", "c": "urn:ietf:params:xml:ns:caldav"}


def request(method, path, body=None, headers=None):
    token = base64.b64encode(("student:" + os.environ["PLANNER_TOKEN"]).encode()).decode()
    fields = {"Authorization": "Basic " + token}
    fields.update(headers or {})
    req = Request(BASE + path, data=body, headers=fields, method=method)
    with urlopen(req, timeout=5) as response:
        return response.read()


def initialize():
    xml_header = {"Content-Type": "application/xml", "Depth": "0"}
    request("PROPFIND", "", headers=xml_header)
    try:
        request("PROPFIND", COLLECTION, headers=xml_header)
    except HTTPError as error:
        if error.code != 404:
            raise
        body = b'''<c:mkcalendar xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:d="DAV:">
        <d:set><d:prop><d:displayname>COSC Study Planner</d:displayname>
        </d:prop></d:set></c:mkcalendar>'''
        request("MKCALENDAR", COLLECTION, body, xml_header)


def events():
    body = b'''<c:calendar-query xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:d="DAV:">
      <d:prop><d:getetag/><c:calendar-data/></d:prop>
      <c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"/>
      </c:comp-filter></c:filter></c:calendar-query>'''
    xml = request("REPORT", COLLECTION, body, {"Depth": "1", "Content-Type": "application/xml"})
    result = []
    for response in ET.fromstring(xml).findall("d:response", NS):
        data = response.find(".//c:calendar-data", NS)
        if data is None:
            continue
        for item in Calendar.from_ical(data.text).walk("VEVENT"):
            start, end = item.decoded("DTSTART"), item.decoded("DTEND")
            if not isinstance(start, datetime):
                start = datetime.combine(start, time.min, ZONE)
                end = datetime.combine(end, time.min, ZONE)
            result.append({"uid": str(item["UID"]), "title": str(item["SUMMARY"]),
                           "totalDays": (int(item["X-PREP-DAYS"]) if "X-PREP-DAYS" in item else None),
                           "kind": str(item.get("X-PLANNER-KIND", "busy")),
                           "start": start, "end": end,
                           "etag": response.findtext(".//d:getetag", namespaces=NS)})
    return sorted(result, key=lambda item: item["start"])


def save(uid, title, kind, start, end, now, existing=None, total_days=None):
    # Only application-generated UUIDs can name writable resources.
    uid = str(UUID(uid))
    item = Event()
    if kind == "rest":
        # DATE values make this an all-day event. TRANSPARENT keeps the time free.
        start, end = start.date(), end.date()
        item.add("transp", "TRANSPARENT")
    else:
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    for key, value in [("uid", uid), ("summary", title), ("dtstart", start),
                       ("dtend", end), ("dtstamp", now.astimezone(timezone.utc)),
                       ("x-planner-kind", kind)]:
        item.add(key, value)
    if total_days is not None:
        item.add("X-PREP-DAYS", str(total_days))
    calendar = Calendar()
    calendar.add("version", "2.0")
    calendar.add("prodid", "-//COSC 329//Study Planner//EN")
    calendar.add_component(item)
    headers = {"Content-Type": "text/calendar; charset=utf-8"}
    if existing:
        headers["If-Match"] = existing["etag"]
    else:
        headers["If-None-Match"] = "*"
    request("PUT", COLLECTION + uid + ".ics", calendar.to_ical(), headers)
