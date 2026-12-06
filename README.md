# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

Given an exam date, a student’s topic ratings and a free time window, the planner recommends one action for the selected day. It compares five actions by their expected benefit for passing the exam and their risk of high cramming stress. The student can inspect the calculation before saving the recommendation to a local calendar.

**Start with the [project report](documentation/REPORT.md)** for the design, results and discussion. The [model guide](documentation/MODEL.md) gives every probability table. The [test record](documentation/TESTING.md) lists the inputs, acceptance criteria and results. [Sources and AI assistance](documentation/AI-USAGE.md) documents attribution.

## Open the Docker branch in VS Code

For a fresh checkout, run these commands in PowerShell or Terminal with Git and the VS Code command installed.

```sh
git clone --branch docker https://github.com/kunoa2580/COSC_329_Bayesian_Calendar.git StudyPlanner-Docker
code --new-window StudyPlanner-Docker
```

If you already have a clone, open it in VS Code, save your work, switch to the `docker` branch and pull its latest changes. Run the commands below from the repository root.

## Run with Docker Desktop

Start Docker Desktop in Linux container mode. Open a terminal in the folder containing `compose.yaml`. Docker installs Python and the dependencies inside the image. The first build needs internet access and can take several minutes.

```sh
docker compose up --build
```

Wait for “Study Planner is ready” and open [http://127.0.0.1:8787](http://127.0.0.1:8787). Keep the terminal open. The planner and Radicale share one container. Only the web interface is published, on this computer. The calendar starts empty each time.

- **Stop** with Ctrl+C. Run `docker compose down` to remove the stopped container and its network.
- **Start again** with `docker compose up`. Include `--build` after changing code or dependencies.
- **Test the model** with `docker compose run --rm planner python run.py --check`. This runs without starting a calendar.
- **Reproduce the report** with `docker compose run --rm planner python -m tests.reproduce`. To keep the generated CSVs, omit `--rm`, give the container a name with `--name planner-results` before `planner`, then run `docker cp planner-results:/app/reproduced .` and `docker rm planner-results`.

If port 8787 is busy, stop any other copy of the planner first. The image uses CPU inference and requires no GPU. Continue with the [demonstration](#demonstrate-a-decision-and-the-rest-day-fix) below.

## Run directly with Python

Use the [Docker branch](https://github.com/kunoa2580/COSC_329_Bayesian_Calendar/tree/docker) or extract its ZIP. Open a terminal in the directory containing `run.py`. Use a writable folder, Python 3 with virtual environment support, a browser and internet access for the first package installation. Python 3.11 is a suitable starting point. The recorded tests used Python 3.12 on Linux.

On macOS or Linux with Bash, run

```bash
bash scripts/Start.command
```

The launcher builds `.venv` and installs [requirements.txt](requirements.txt). It starts Radicale on port 5233 and opens [the planner](http://127.0.0.1:8787) on port 8787. Open that address manually if needed. Leave the terminal running. Ctrl+C stops both services and discards this session’s calendar.

For a manual setup, run the following from the same directory.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

On Windows, use PowerShell with Python 3.11 installed. These are equivalent setup commands for the supplied Python files. Windows needs the time zone database if it is unavailable locally. This installation path has not been verified on Windows.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

No API key, personal calendar account or external dataset is required. If startup fails, check whether another copy occupies either port. All times use America/Vancouver.

## Demonstrate a decision and the rest-day fix

1. Save an exam 14 days from today, late enough for all five actions to fit. Choose exam day for planning and leave the study start blank.
2. Load **Two hard** and generate a plan. Light review wins with expected utility **3.8880**. Open **Model guide** to inspect the probabilities and calculation.
3. Change to **Four hard**. Intensive study now has the highest expected utility. Compare the passing and stress estimates with the previous case.
4. Load **All easy** and generate again. Rest day wins. Choose **Apply to calendar** and confirm that **Rest day** appears in **Local calendar**.

## Project and bug status

The planner collects difficulty and mastery ratings for four topics, runs Bayesian inference, ranks five actions by expected utility and saves the selected action. The [model tests](documentation/TESTING.md) passed, including 25 reference scores, the stress rating grid and 60 action calculations across 12 scenarios.

The Rest Day fix is included. All five expected actions appeared in the local calendar when applied. This check covers saving the recommendation only. Exact times, durations, event replacement and conflict handling are outside its scope.

The application plans one day per exam at a time. It checks only its temporary local calendar. A browser refresh preserves saved events while the server runs, but the form may need to be filled again. Replanning a timed session that has already started is blocked. Automatic scheduling recomputes availability on apply, so check the saved result if the calendar changed after preview. The probabilities are illustrative estimates.

## Project layout and file requirements

The first four rows implement the planner. The remaining files support installation, testing, grading and maintenance. Docker includes the tests so the same image can verify its own results.

| Location | Purpose |
|---|---|
| [run.py](run.py) and [requirements.txt](requirements.txt) | Start and stop the web and calendar services, and specify the Python dependencies. |
| [frontend/](frontend/) | `index.html` defines the form, `ui.js` handles input and calendar display, and `style.css` styles both pages. [model-guide.html](frontend/model-guide.html) shows the calculations for the current plan. |
| [model/](model/) | [bayesian.py](model/bayesian.py) defines the network, probability tables, inference and expected utility. [planning.py](model/planning.py) finds feasible times and chooses the action and focus topic. |
| [backend/](backend/) | [server.py](backend/server.py) serves the interface, validates requests and connects the model to the calendar. [calendar_api.py](backend/calendar_api.py) reads and updates CalDAV events. |
| [documentation/](documentation/) | The app serves the downloadable [model guide](documentation/MODEL.md) and shared [network diagram](documentation/bayes-net.svg). The [report](documentation/REPORT.md), [testing notes](documentation/TESTING.md) and [AI disclosure](documentation/AI-USAGE.md) support the submission and stay outside the image. |
| [tests/](tests/) | [verify.py](tests/verify.py) checks the Bayesian model and utility calculations. [reproduce.py](tests/reproduce.py) regenerates the two reference tables in [tests/evidence/](tests/evidence/). These files support verification. |
| [Dockerfile](Dockerfile), [compose.yaml](compose.yaml), [.dockerignore](.dockerignore) | Build the image, publish the local web port and limit the files sent to Docker. |
| [scripts/Start.command](scripts/Start.command) | Optional Bash launcher for running directly with Python on macOS or Linux. |
| [Docker workflow](.github/workflows/docker.yml) | GitHub Actions builds the image, checks the web routes and compares regenerated results with the reference tables. |
| [.gitignore](.gitignore) | Keeps local environments, caches and regenerated CSVs out of version control. |

The three Python package directories contain `__init__.py` so Python resolves the project modules consistently, including when a dependency also provides a package named `tests`. The root README is the entry point for setup and grading.

## Run the checks directly with Python

Keep Python assertions enabled. Only the reproduction command needs the local planner stopped.

```bash
bash scripts/Start.command --check
.venv/bin/python -m tests.reproduce
```

For a manual installation, use the virtual environment’s Python to run `run.py --check` and `-m tests.reproduce`. The first command checks only the model. The last command checks the model scenarios and calendar insertions, then writes fresh CSVs under `reproduced/` and leaves the submitted evidence untouched.

To see the five difficulty examples without starting a calendar, run `python -m model.bayesian` in the virtual environment.
