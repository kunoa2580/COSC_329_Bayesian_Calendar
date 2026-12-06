# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

Given an exam date, a student’s topic ratings and a free time window, the planner recommends one action for the selected day. It compares five actions by their expected benefit for passing the exam and their risk of high cramming stress. The student can inspect the calculation before saving the recommendation to a local calendar.

**Start with the [project report](REPORT.md)** for the design, results and discussion. The [model guide](MODEL.md) gives every probability table. The [test record](TESTING.md) lists the inputs, acceptance criteria and results. [Sources and AI assistance](AI-USAGE.md) documents attribution.

## Run with Docker Desktop

Start Docker Desktop in Linux container mode. Open a terminal in the folder containing `compose.yaml`. Docker installs Python and the dependencies inside the image. The first build needs internet access and can take several minutes.

```sh
docker compose up --build
```

Wait for “Study Planner is ready” and open [http://127.0.0.1:8787](http://127.0.0.1:8787). Keep the terminal open. The planner and Radicale share one container. Only the web interface is published, on this computer. The calendar starts empty each time.

- **Stop** with Ctrl+C. Run `docker compose down` to remove the stopped container and its network.
- **Start again** with `docker compose up`. Include `--build` after changing code or dependencies.
- **Test** with `docker compose run --rm planner python run.py --check`. This uses a separate temporary calendar and leaves your running demo untouched.
- **Reproduce the report** with `docker compose run --rm planner python reproduce.py`. To keep the generated CSVs, omit `--rm`, give the container a name with `--name planner-results` before `planner`, then run `docker cp planner-results:/app/reproduced .` and `docker rm planner-results`.

If port 8787 is busy, stop any other copy of the planner first. The image uses CPU inference and requires no GPU. Continue with the [demonstration](#demonstrate-a-decision-and-the-rest-day-fix) below.

## Run directly with Python

Clone the [repository](https://github.com/kunoa2580/COSC_329_Bayesian_Calendar) or extract its ZIP. Open a terminal in the directory containing `run.py`. Use a writable folder, Python 3 with virtual environment support, a browser and internet access for the first package installation. Python 3.11 is a suitable starting point. The recorded tests used Python 3.12 on Linux.

On macOS or Linux with Bash, run

```bash
bash Start.command
```

The launcher builds `.venv` and installs [requirements.txt](requirements.txt). It starts Radicale on port 5233 and opens [the planner](http://127.0.0.1:8787) on port 8787. Open that address manually if needed. Leave the terminal running. Ctrl+C stops both services and discards this session’s calendar.

For a manual setup, run the following from the same directory. The pandas constraint matches the major version used for testing.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt "pandas<3"
.venv/bin/python run.py
```

On Windows, use PowerShell with Python 3.11 installed. These are equivalent setup commands for the supplied Python files. Windows needs the time zone database if it is unavailable locally. This installation path has not been verified on Windows.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt "pandas<3" tzdata
.\.venv\Scripts\python.exe run.py
```

No API key, personal calendar account or external dataset is required. If startup fails, check whether another copy occupies either port. All times use America/Vancouver.

## Demonstrate a decision and the rest-day fix

1. Save an exam **14 days from today at 17:00**. Select the exam date as the planning day. Leave the exact start empty and use a fresh calendar.
2. Load **Two hard** and select **Generate study plan**. The recommendation is light review of Bayes nets, 09:00–10:00, with expected utility 3.8880. Open **Model guide** to inspect the calculation.
3. Choose **Apply to calendar** and open **Local calendar**. Check the review and exam entries.
4. Return to **Current Topic Mastery**, load **All easy**, and generate and apply the new plan. The hourly review disappears. Rest appears above the grid, the hour is available again, and the exam stays in place.
5. Try **Four hard**. Automatic scheduling gives five hours of study. With an exact start of 16:00, one hour of review fits. At 16:45, only rest fits. Use the comparison table to distinguish an unavailable action from a low score.

## Project and bug status

The individual project implements the four concept ratings, Bayesian inference, five-action comparison, calendar availability check, booking and replanning. The original checks passed. The additional reproduction run checked 60 action calculations and read back eight calendar updates. See [test coverage](TESTING.md) for what was exercised automatically and what to inspect in the browser.

The rest-day scheduling issue is resolved in the supplied release. The tests confirm that rest replaces the previous timed entry and leaves the day available. No assertion failed in the recorded runs. Browser layout and operating-system-specific installation remain manual checks.

The application plans one day per exam at a time. It checks only its temporary local calendar. A browser refresh preserves saved events while the server runs, but the form may need to be filled again. Replanning a timed session that has already started is blocked. Automatic scheduling recomputes availability on apply, so check the saved result if the calendar changed after preview. The probabilities are illustrative estimates.

## How the files implement the project

| Planned feature | Files and responsibility |
|---|---|
| Collect exam, mastery, difficulty and stress inputs | [index.html](index.html), [ui.js](ui.js) and [style.css](style.css) implement the form, presets, comparison and weekly view. |
| Estimate preparation and both outcomes | [model.py](model.py) constructs the network, expands the tables and queries pgmpy. [bayes-net.svg](bayes-net.svg) shows the dependencies. |
| Explain and rank the five actions | [model.py](model.py) calculates expected utility and returns the intermediate values. [MODEL.html](MODEL.html) presents the worked or current calculation. |
| Choose a feasible session and topic | [planning.py](planning.py) checks intervals, ranks feasible actions and selects a focus topic. |
| Save or revise a plan | [server.py](server.py) validates requests and distinguishes preview from apply. [calendar_api.py](calendar_api.py) reads and writes CalDAV events, including transparent rest days. |
| Launch locally | [Start.command](Start.command), [requirements.txt](requirements.txt) and [run.py](run.py) set up dependencies and start both services. |
| Verify and reproduce | [verify.py](verify.py) contains the original assertions. [reproduce.py](reproduce.py) regenerates the submitted [decision](evidence/decisions.csv) and [calendar](evidence/calendar.csv) tables. |

## Run the checks

Stop the planner first. Keep Python assertions enabled.

```bash
bash Start.command --check
.venv/bin/python model.py
.venv/bin/python reproduce.py
```

With a manual installation, use the virtual environment’s Python to run `run.py --check`, `model.py` and `reproduce.py`. The last command writes fresh CSVs under `reproduced/` and leaves the submitted evidence untouched.
