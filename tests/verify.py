"""Run 'python run.py --check' with the planner stopped (temporary calendar)."""

from datetime import datetime, time, timedelta
from math import isclose
from uuid import uuid4

from backend import calendar_api as calendar
from model.bayesian import ACTIONS, MINUTES, build_model, decide, preparation_pressure
from model.planning import ZONE
from backend.server import run_action


def check_stack():
    model = build_model(1.0)
    assert len(model.nodes()) == len(model.get_cpds()) == 10
    stress_cpt = model.get_cpds("CramStress")
    assert stress_cpt.variable_card == 2
    for low, high in stress_cpt.get_values().T:
        assert 0 <= high <= 1 and isclose(low + high, 1)
    # Fixed evidence, two secure topics, exam day, both ratings 1/5.
    # Reference EU values from marginalizing over the two states of Gap.
    reference = [
        [7.9130, 7.6310, 6.8400, 5.6700, 3.6050],
        [5.4544, 5.7728, 5.4720, 4.7200, 3.1680],
        [2.6076, 3.6212, 3.8880, 3.6200, 2.6620],
        [-.4980, 1.2740, 2.1600, 2.4200, 2.1100],
        [-3.8624, -1.2688, .2880, 1.1200, 1.5120],
    ]
    secure = [0, 0, 1, 1]
    for count, expected in enumerate(reference):
        hard = [1] * count + [0] * (4 - count)
        rows, best = decide(hard, secure, 1, 1, 14, 0)
        assert len(rows) == 5 and best == count
        for row, score in zip(rows, expected):
            assert isclose(row["eu"], score, abs_tol=1e-8)
        print("Model passed:", hard, ACTIONS[best])

    assert preparation_pressure(10, 10) == 0
    assert preparation_pressure(10, 2) == preparation_pressure(20, 4) == .8
    assert preparation_pressure(10, 0) == preparation_pressure(0, 0) == 1
    for total, left in [(0, 1), (3, 4), (-1, 0), (14, -1)]:
        try:
            preparation_pressure(total, left)
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid preparation window")

    # Reproduce the example, then vary one rating or date at a time.
    inputs = [1,1,0,0]
    base = decide(inputs, secure, 3, 4, 10, 2)[0][2]
    assert isclose(base["p_pass"], .77892) and isclose(base["p_stress"], .490905)
    assert isclose(base["eu"], 3.86196)
    for current in range(1, 6):
        for cram_now in range(1, 6):
            rows, _ = decide(inputs, secure, current, cram_now, 10, 2)
            for row in rows:
                parts = row["trace"]
                for key, outcome in [("pass_by_gap", "p_pass"), ("stress_by_gap", "p_stress")]:
                    small, large = parts[key]
                    assert isclose(.54 * small + .46 * large, row[outcome])
            if current < 5:
                assert rows[2]["p_stress"] < decide(inputs, secure, current+1, cram_now, 10, 2)[0][2]["p_stress"]
            if cram_now < 5:
                assert rows[2]["p_stress"] < decide(inputs, secure, current, cram_now+1, 10, 2)[0][2]["p_stress"]
    assert not isclose(base["p_pass"], decide(inputs, secure, 3, 4, 4, 2)[0][2]["p_pass"])

    now = datetime.now(ZONE)
    day = now.date() + timedelta(days=1)
    start = datetime.combine(day + timedelta(days=2), time(14), ZONE)
    exam_data = {"totalDays": 14, "title": "Demo final", "examStart": start.strftime("%Y-%m-%dT%H:%M")}
    exam = run_action("exam", exam_data, now)["uid"]
    assert run_action("exam", exam_data, now)["uid"] == exam
    assert calendar.events()[0]["totalDays"] == 14
    run_action("window", {"exam": exam, "totalDays": 20}, now)
    assert run_action("state", {}, now)["events"][0]["totalDays"] == 20
    data = {"totalDays": 20, "exam": exam, "day": day.isoformat(), "hard": [1, 1, 1, 1],
            "secure": secure, "stress": 1, "cram": 1, "cost": 8}
    assert run_action("preview", data, now)["best"] == 4
    assert len(calendar.events()) == 1
    session_id = None
    for count in [4, 3, 2, 1]:
        data["hard"] = [1] * count + [0] * (4 - count)
        assert run_action("apply", data, now)["best"] == count
        entries = calendar.events()
        assert len(entries) == 2
        study = next(item for item in entries if item["kind"] == "study")
        if session_id is None:
            session_id = study["uid"]
        assert study["uid"] == session_id
        assert study["title"].startswith(ACTIONS[count])
        assert study["end"] - study["start"] == timedelta(minutes=MINUTES[count])
        run_action("apply", data, now)
        assert len(calendar.events()) == 2
    data["hard"] = [0, 0, 0, 0]
    assert run_action("apply", data, now)["best"] == 0
    run_action("apply", data, now)
    entries = calendar.events()
    assert len(entries) == 2
    rest = next(e for e in entries if e["kind"] == "rest")
    assert rest["uid"] == session_id and rest["start"] == datetime.combine(day, time.min, ZONE)
    assert rest["end"] == rest["start"] + timedelta(days=1)
    ics = calendar.request("GET", calendar.COLLECTION + session_id + ".ics")
    assert b"TRANSP:TRANSPARENT" in ics and b"DTSTART;VALUE=DATE:" in ics
    assert any(e["uid"] == exam for e in entries)
    from model.planning import available_slot
    assert available_slot(day, start, 60, entries, "another-exam", now).hour == 9

    busy = datetime.combine(day, time(9), ZONE)
    calendar.save(str(uuid4()), "Other commitment", "busy", busy, busy + timedelta(hours=11), now)
    data["hard"] = [1, 1, 1, 1]
    result = run_action("apply", data, now)
    assert result["preferred"] == 4 and result["best"] == 2
    assert datetime.fromisoformat(result["rows"][2]["start"]).hour == 20
    assert len(calendar.events()) == 3

    # The same busy day has exactly one hour left at 20:00. At 20:15
    # only a retrieval quiz can finish by closing. Replanning moves the same UID.
    exact = dict(data, studyStart="20:15")
    preview = run_action("preview", exact, now)
    assert preview["best"] == 1 and not preview["rows"][2]["fits"]
    quiz_start = datetime.combine(day, time(20, 15), ZONE)
    assert datetime.fromisoformat(preview["rows"][1]["start"]) == quiz_start
    assert [r["eu"] for r in preview["rows"]] == [r["eu"] for r in result["rows"]]
    run_action("apply", dict(exact, previewedAction=1), now)
    study = next(e for e in calendar.events() if e["kind"] == "study")
    assert study["uid"] == session_id and study["start"] == quiz_start
    assert study["end"] == quiz_start + timedelta(minutes=30)
    assert run_action("preview", dict(data, studyStart="15:15"), now)["best"] == 0
    exam_day = dict(data, day=start.date().isoformat(), studyStart="13:00")
    assert run_action("preview", exam_day, now)["best"] == 2  # Review ends at the exam start.
    for value in ["14:00", "08:30", "21:00", "xx", "10:00:05"]:
        try:
            run_action("preview", dict(exam_day, studyStart=value), now)
        except ValueError:
            continue
        raise AssertionError("Accepted invalid study start " + value)
    calendar.save(str(uuid4()), "New conflict", "busy", quiz_start, study["end"], now)
    try:
        run_action("apply", dict(exact, previewedAction=1), now)
    except ValueError as error:
        assert "availability changed" in str(error)
    else:
        raise AssertionError("Applied a different action without a fresh preview")
    assert any(e["uid"] == session_id for e in calendar.events())
    print("CalDAV passed: automatic and exact starts, rescheduling, deadlines and conflicts.")
