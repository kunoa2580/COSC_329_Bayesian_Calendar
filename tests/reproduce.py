import csv
import sys
from datetime import datetime, timedelta
from math import isclose
from pathlib import Path

from backend import calendar_api
from run import with_calendar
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
    now = datetime.now(ZONE)
    day = (now.date() + timedelta(days=14)).isoformat()
    exam = run_action("exam", dict(title="Course exam", examStart=day+"T17:00", totalDays=14), now)["uid"]
    with (OUT / "calendar.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "expected_action", "found_in_calendar"])
        for n, expected in enumerate(ACTIONS):
            data = dict(exam=exam, totalDays=14, day=day, hard=[1]*n + [0]*(4-n),
                        secure=SECURE, stress=1, cram=1, cost=8)
            run_action("apply", data, now)
            found = any(expected in event["title"] for event in calendar_api.events())
            writer.writerow([f"hard_{n}", expected, found])
            assert found, f"Missing calendar action: {expected}"
    print("All five expected actions appeared in the calendar.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 1:
        raise SystemExit("Use python -m tests.reproduce with assertions enabled and no arguments.")
    OUT.mkdir(exist_ok=True)
    model_cases()

    with_calendar(calendar_cases, log_level="error")
    print("Tables written to", OUT)
