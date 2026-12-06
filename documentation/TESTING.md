# Test cases and results

[Project report](REPORT.md) · [Setup](../README.md) · [Original assertions](../tests/verify.py) · [Reproduction script](../tests/reproduce.py)

## Recorded run

The December 6, 2026 run used Linux, Python 3.12, pgmpy 1.0.0, Radicale 3.5.4, icalendar 6.3.1 and pandas 2.2.3. Both commands completed with exit status zero. The original assertions passed. The additional run checked 12 scenarios with five actions each and eight writes to a temporary Radicale calendar.

The criteria are agreement with reference calculations, correct selection among feasible actions and correct calendar state after a write. All students and calendar entries are simulated. There are no observed exam labels from which to estimate predictive accuracy.

## Reproduce with Docker

From the repository root, run the following commands with Docker Desktop running. The checks use a fresh calendar. The [Docker workflow](../.github/workflows/docker.yml) also compares both regenerated tables with the submitted CSVs.

```sh
docker compose build
docker compose run --rm planner python run.py --check
docker compose run --rm planner python -m tests.reproduce
```

## Reproduce directly with Python

Follow the [installation instructions](../README.md), stop the running planner and leave Python assertions enabled. Run these commands from the project root.

```bash
.venv/bin/python run.py --check
.venv/bin/python -m tests.reproduce
diff tests/evidence/decisions.csv reproduced/decisions.csv
diff tests/evidence/calendar.csv reproduced/calendar.csv
```

The first command should print five model passes and a CalDAV pass after the server logs. The second should report 60 action calculations and eight calendar cases. Both comparisons should produce no differences on the recorded setup. On Windows, use the virtual environment’s Windows Python path and compare the two pairs of CSVs in an editor. If numerical libraries differ, compare probabilities and scores numerically and check the same winners. Dates and generated event identifiers are intentionally excluded from the CSVs so the tests can run on another day.

## Inputs and evidence

- [Model parameters](MODEL.md) and [bayesian.py](../model/bayesian.py) contain the complete handcrafted tables. No files need to be downloaded separately.
- [decisions.csv](../tests/evidence/decisions.csv) records each input, duration, gap probability, both query results, expected utility and whether the action wins with free time. Each four-bit field follows Bayes nets, Inference, Utility, Decision trees. A 1 means hard or secure in its respective field. The CSV stores numerical outputs to at most ten decimal places.
- [calendar.csv](../tests/evidence/calendar.csv) records the unconstrained winner, selected action, saved title and local interval, minutes reserved, identifier consistency and event count. The script reads back each entry from the service. The next midnight is the exclusive end of an all-day rest event.
- [verify.py](../tests/verify.py) contains all original fixtures, reference scores, invalid inputs and assertions. [reproduce.py](../tests/reproduce.py) adds the report comparisons and records their outputs. It uses the original launcher with a test callback in place of opening the interface. The application code and probability tables are unchanged.

## Original model checks

All rows passed. The five-by-five reference matrix is also printed in the [report](REPORT.md).

| Test | Input and acceptance criterion |
|---|---|
| Network | Build at exam day. Require ten nodes and ten conditional distributions. The model checks parent sets and normalization. Each of the 250 high-stress probabilities must lie in [0, 1] and its two states must sum to one. |
| Difficulty | Set secure to 0011, both stress ratings to 1, penalty to 8 and days left to 0 of 14. Use 0000, 1000, 1100, 1110 and 1111 for difficulty. Compare all 25 scores using an absolute tolerance of 0.00000001. Require rest, quiz, review, mock and intensive in that order. |
| Date boundaries | For (total, remaining), require (10,10) to give 0, (10,2) and (20,4) to give 0.8, and (10,0) and (0,0) to give 1. Reject (0,1), (3,4), (−1,0) and (14,−1). |
| Hand calculation | Use hard 1100, secure 0011, stress 3 and 4, penalty 8 and two days left of ten. Require review to give 0.778920 for passing, 0.490905 for high stress and 3.861960 for utility. Changing the window to four days must change its passing estimate. |
| Stress grid | Keep that profile and iterate over every pair in {1, 2, 3, 4, 5}². For all five actions compare both queries to the weighted sum using 0.54 and 0.46. This gives 250 marginal comparisons. Raising either rating by one, where possible, must increase review’s stress estimate. |

## Original calendar and validation checks

The fixture selects tomorrow as the planning day and sets the exam two days after that at 14:00. It starts with a 14-day stored window and changes it to 20. Unless varied below, mastery is 0011, the stress ratings are both 1 and the penalty is 8. All rows passed.

| Test | Expected and observed behaviour |
|---|---|
| Exam and preview | Saving the same exam twice returns one identifier. The window update persists. Previewing all hard recommends intensive study and leaves only the exam in the calendar. |
| Replanning | Apply four, three, two and one hard topic in sequence. Check the correct title and durations of 300, 90, 60 and 30 minutes. Reapplying each leaves exactly one plan and one exam. The plan identifier stays fixed. |
| Rest regression | Apply all easy twice after the quiz. The same identifier now holds a date-only event from midnight to the next midnight, marked TRANSPARENT. The exam remains. A different exam can book 09:00 for an hour. |
| Busy interval | Add a commitment from 09:00 to 20:00 and return to all hard. Intensive remains the preferred action. Review fits from 20:00 to 21:00. Three entries remain, including the commitment. |
| Exact time | At 20:15 only the quiz and rest fit. The quiz wins and ends at 20:45. The five scores match automatic mode. Requesting 15:15 inside the commitment gives rest. |
| Exam boundary | On exam day a 13:00 review may end exactly at 14:00. Reject 14:00, 08:30, 21:00, malformed text and a time containing seconds. |
| Conflict after preview | Insert a commitment over the previewed 20:15 quiz. Applying the stale exact-time choice raises an availability error and preserves the old plan. |

## Additional report cases

The reproduction script checks the expected winner and independently recombines the two conditional values returned in the calculation trace for each marginal. It checks the utility arithmetic with Python’s isclose, using an absolute tolerance of 1e−10 and the default relative tolerance. This checks consistency with the model tables. The original fixed reference matrix supplies a separate comparison.

| Case in the CSV | Change or profile | Observed winner | EU |
|---|---|---|---:|
| hard_0 through hard_4 | Original five difficulty profiles | All five expected actions | See report |
| worked | Hand calculation above | Review | 3.86196 |
| penalty_4 | Worked case with penalty 4 | Mock exam | 5.92642 |
| first_day | Worked case with ten days left | Review | 5.78980 |
| all_secure | Two-hard exam-day case with all four secure | Rest | 7.52480 |
| higher_stress | Two-hard exam-day case with both ratings at 5 | Review | 3.07520 |
| struggling | All hard, none secure, ratings 4 and 5, exam day, penalty 8 | Intensive | 0.94670 |
| advanced | All easy, all secure, ratings 3 and 1, exam day, penalty 8 | Rest | 8.14160 |

For the eight calendar cases, the script creates a fresh 17:00 exam 14 days ahead and plans on exam day. First it applies the five difficulty profiles in order. It then keeps all four topics hard and requests 16:00, 16:30 and 16:45. The expected choices are review, quiz and rest. Every preview must preserve the prior calendar. Every apply must produce the expected action, time and duration, keep the exam and reuse one plan identifier. Both rest writes must be date-only and transparent.

## Manual interface checks

These are reproducible visual checks. The automated results above cover model and calendar behaviour. Browser rendering was not separately verified in this run.

1. Follow the [README demonstration](../README.md). Check that the highlighted row agrees with the recommendation and that an unavailable action shows **No slot**.
2. Open **Model guide** after generating a plan. Compare its inputs and utility with the chosen row, allowing for display rounding.
3. Switch from review to rest and apply. Verify that rest appears above the weekly grid and the old timed block disappears. Navigate away and back to check the saved calendar.
4. Refresh the browser while the services run and reopen **Local calendar**. Events should remain. Stop and relaunch the program. The new calendar should be empty.
