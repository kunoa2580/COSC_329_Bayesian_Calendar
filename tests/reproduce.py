"""Reproduce the report tables from the Final Rest Day app. Run with the planner stopped."""
import csv
import sys
from datetime import datetime, timedelta
from math import isclose
from pathlib import Path

from backend import calendar_api
import run
from model.bayesian import ACTIONS, decide
from model.planning import ZONE
from backend.server import run_action

OUT = Path(__file__).resolve().parents[1] / "reproduced"
TWO = [1, 1, 0, 0]
SECURE = [0, 0, 1, 1]


def scenarios():
    for n in range(5):
        yield f"hard_{n}", [1]*n + [0]*(4-n), SECURE, 1, 1, 14, 0, 8, n
    yield "worked", TWO, SECURE, 3, 4, 10, 2, 8, 2
    yield "penalty_4", TWO, SECURE, 3, 4, 10, 2, 4, 3
    yield "first_day", TWO, SECURE, 3, 4, 10, 10, 8, 2
    yield "all_secure", TWO, [1]*4, 1, 1, 14, 0, 8, 0
    yield "higher_stress", TWO, SECURE, 5, 5, 14, 0, 8, 2
    yield "struggling", [1]*4, [0]*4, 4, 5, 14, 0, 8, 4
    yield "advanced", [0]*4, [1]*4, 3, 1, 14, 0, 8, 0


def model_cases():
    with (OUT / "decisions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("case hard secure overall cram total_days days_left penalty action minutes p_large_gap p_pass p_high_stress expected_utility selected_if_free".split())
        for name, hard, secure, current, cram, total, days, penalty, expected in scenarios():
            rows, best = decide(hard, secure, current, cram, total, days, penalty)
            assert best == expected and len(rows) == 5
            for i, row in enumerate(rows):
                trace = row["trace"]
                gap = trace["gap_high"]
                for key, parts in [("p_pass", "pass_by_gap"), ("p_stress", "stress_by_gap")]:
                    small, large = trace[parts]
                    assert isclose(row[key], (1-gap)*small + gap*large, abs_tol=1e-10)
                assert isclose(row["eu"], 10*row["p_pass"] - penalty*row["p_stress"], abs_tol=1e-10)
                w.writerow([name, " ".join(map(str, hard)), " ".join(map(str, secure)),
                            current, cram, total, days, penalty, row["name"], row["minutes"], gap,
                            *[round(row[k], 10) for k in ("p_pass", "p_stress", "eu")], int(i == best)])
    print("Passed 12 scenarios and 60 action calculations.")


def calendar_cases():
    # Use the same application service and temporary Radicale calendar as run.py.
    now = datetime.now(ZONE)
    day = (now.date() + timedelta(days=14)).isoformat()
    exam = run_action("exam", dict(title="Course exam", examStart=day+"T17:00", totalDays=14), now)["uid"]
    ids = set()
    cases = [(i, "", i) for i in range(5)] + [(4, "16:00", 2), (4, "16:30", 1), (4, "16:45", 0)]
    with (OUT / "calendar.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("hard_count requested_start unconstrained selected saved_title start_local end_local minutes_reserved same_plan_uid event_count".split())
        for n, clock, expected in cases:
            data = dict(exam=exam, totalDays=14, day=day, hard=[1]*n+[0]*(4-n),
                        secure=SECURE, stress=1, cram=1, cost=8, studyStart=clock)
            before = calendar_api.events()
            preview = run_action("preview", data, now)
            assert before == calendar_api.events() and preview["best"] == expected
            result = run_action("apply", dict(data, previewedAction=expected), now)
            assert result["best"] == expected and result["preferred"] == n
            events = calendar_api.events()
            assert len(events) == 2 and any(e["uid"] == exam for e in events)
            item = next(e for e in events if e["uid"] != exam)
            ids.add(item["uid"])
            assert len(ids) == 1 and item["title"].startswith(ACTIONS[expected])
            start, end = (item[k].astimezone(ZONE) for k in ("start", "end"))
            assert start.date().isoformat() == day
            minutes = result["rows"][expected]["minutes"]
            if minutes:
                assert item["kind"] == "study" and start.strftime("%H:%M") == (clock or "09:00")
                assert end-start == timedelta(minutes=minutes)
                times = [x.strftime("%H:%M") for x in (start, end)]
            else:
                raw = calendar_api.request("GET", calendar_api.COLLECTION+item["uid"]+".ics")
                assert item["kind"] == "rest" and b"TRANSP:TRANSPARENT" in raw and b"DTSTART;VALUE=DATE:" in raw
                assert end == start + timedelta(days=1)
                times = ["all day", "next midnight"]
            w.writerow([n, clock or "automatic", ACTIONS[n], ACTIONS[expected], item["title"],
                        *times, minutes, len(ids) == 1, len(events)])
    print("Passed 8 preview, apply and calendar readback cases.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 1:
        raise SystemExit("Use python -m tests.reproduce with assertions enabled and no arguments.")
    OUT.mkdir(exist_ok=True)
    model_cases()
    # Replace only the interactive callback in this process. The normal launcher
    # still creates, authenticates and shuts down its temporary CalDAV service.
    run.serve = calendar_cases
    run.main()
    print("Tables written to", OUT)
