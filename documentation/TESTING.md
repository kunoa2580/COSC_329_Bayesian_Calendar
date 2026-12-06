# Test cases and results

[Project report](REPORT.md) · [Setup](../README.md) · [Model checks](../tests/verify.py) · [Reproduction script](../tests/reproduce.py)

## Recorded run

The December 6, 2026 run used Linux, Python 3.12, pgmpy 1.0.0, Radicale 3.5.4, icalendar 6.3.1 and pandas 2.2.3. The model passed the reference checks and all 60 action calculations across 12 scenarios. All five recommended actions appeared in the temporary calendar.

The main criteria are agreement with reference probabilities and expected utilities, and selection of the expected action. The inputs are simulated. Predictive accuracy would require observed exam outcomes.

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

The first command checks the model without starting a calendar. It prints the five difficulty winners and ends with `Model checks passed.` The second command generates both CSVs and reports the model and calendar results. Both file comparisons should produce no output. On Windows, use the virtual environment’s Windows Python path and compare the CSVs in an editor.

## Inputs and evidence

- [Model parameters](MODEL.md) and [bayesian.py](../model/bayesian.py) contain the complete handcrafted tables. No files need to be downloaded separately.
- [decisions.csv](../tests/evidence/decisions.csv) records each input, duration, gap probability, both query results, expected utility and whether the action wins with free time. Each four-bit field follows Bayes nets, Inference, Utility, Decision trees. A 1 means hard or secure in its respective field. The CSV stores numerical outputs to at most ten decimal places.
- [calendar.csv](../tests/evidence/calendar.csv) records the expected action and whether it appeared in the calendar.
- [verify.py](../tests/verify.py) contains the reference scores and model assertions. [reproduce.py](../tests/reproduce.py) defines the scenarios and writes both result files.

## Model checks

All rows passed. The five-by-five reference matrix is also printed in the [report](REPORT.md).

| Test | Input and acceptance criterion |
|---|---|
| Network | Build at exam day. Require ten nodes and ten conditional distributions. The model checks parent sets and normalization. Each of the 250 high-stress probabilities must lie in [0, 1] and its two states must sum to one. |
| Difficulty | Set secure to 0011, both stress ratings to 1, penalty to 8 and days left to 0 of 14. Use 0000, 1000, 1100, 1110 and 1111 for difficulty. Compare all 25 scores using an absolute tolerance of 0.00000001. Require rest, quiz, review, mock and intensive in that order. |
| Date boundaries | For (total, remaining), require (10,10) to give 0, (10,2) and (20,4) to give 0.8, and (10,0) and (0,0) to give 1. Reject (0,1), (3,4), (−1,0) and (14,−1). |
| Hand calculation | Use hard 1100, secure 0011, stress 3 and 4, penalty 8 and two days left of ten. Require review to give 0.778920 for passing, 0.490905 for high stress and 3.861960 for utility. Changing the window to four days must change its passing estimate. |
| Stress grid | Keep that profile and iterate over every pair in {1, 2, 3, 4, 5}². For all five actions compare both queries to the weighted sum using 0.54 and 0.46. This gives 250 marginal comparisons. Raising either rating by one, where possible, must increase review’s stress estimate. |

## Model scenarios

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

## Calendar insertion

Use the five difficulty profiles above with automatic scheduling. The script creates a fresh temporary calendar and an exam 14 days ahead. It plans on exam day, with enough time for any action. Each case expects a different action.

A case passes when the expected action name appears in a saved calendar entry after applying the plan. The script reads the calendar directly. It ignores the rest of the title, timestamps, duration, identifiers and event counts.

| Case | Expected action | Found after saving |
|---|---|---|
| hard_0 | Rest day | Yes |
| hard_1 | Retrieval quiz | Yes |
| hard_2 | Light review | Yes |
| hard_3 | Timed mock exam | Yes |
| hard_4 | Intensive study | Yes |

All five cases passed. The CSV records `True` for each match. A missing action produces `False` and fails the test.

## Manual interface check

Follow the [README demonstration](../README.md). Compare the winning row with the calculation in **Model guide**, allowing for display rounding. Select **Apply to calendar** and confirm that the recommended action appears in **Local calendar**.
