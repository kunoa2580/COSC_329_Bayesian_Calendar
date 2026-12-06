# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

The planner uses a Bayesian network to estimate the chance of passing and the risk of high cramming stress for five actions. It recommends the action with the highest expected utility that fits the calendar. You can inspect the calculation before saving the plan.

[Project report](documentation/REPORT.md) · [Model guide](documentation/MODEL.md) · [Test record](documentation/TESTING.md) · [Sources and AI assistance](documentation/AI-USAGE.md)

## Weekly plan and submission files

| Week | Original milestone | Final project | Files location |
|---|---|---|---|
| 8 | Set up Python, libraries, and the Google Calendar API. | Added Python and Docker setup. The local calendar uses Radicale. | [README.md#run-with-docker-desktop](#run-with-docker-desktop)<br>[run.py](run.py), [requirements.txt](requirements.txt)<br>[Dockerfile](Dockerfile), [compose.yaml](compose.yaml) |
| 9 | Design the Bayesian network and define its CPTs. | Designed a ten-variable network and set its conditional probabilities by hand. | [model/bayesian.py](model/bayesian.py)<br>[documentation/MODEL.md](documentation/MODEL.md)<br>[documentation/bayes-net.svg](documentation/bayes-net.svg) |
| 10 | Implement inference and test student scenarios. | Used pgmpy belief propagation and checked 12 simulated scenarios. | [documentation/TESTING.md](documentation/TESTING.md)<br>[tests/verify.py](tests/verify.py), [tests/reproduce.py](tests/reproduce.py)<br>[tests/evidence/decisions.csv](tests/evidence/decisions.csv) |
| 11 | Define three scheduling actions and calculate expected utility. | Expanded to five actions. The model scores each action, and the planner chooses the highest-scoring one that fits. | [model/bayesian.py](model/bayesian.py), [model/planning.py](model/planning.py)<br>[frontend/model-guide.html](frontend/model-guide.html) |
| 12 | Connect scheduling to Google Calendar and test the system. | Connected the planner to Radicale through CalDAV. The insertion tests found all five expected actions. | [backend/server.py](backend/server.py), [backend/calendar_api.py](backend/calendar_api.py)<br>[frontend/index.html](frontend/index.html), [frontend/ui.js](frontend/ui.js), [frontend/style.css](frontend/style.css)<br>[tests/evidence/calendar.csv](tests/evidence/calendar.csv)<br>[.github/workflows/docker.yml](.github/workflows/docker.yml) |
| 13 | Finish the report and prepare and give the presentation. | Wrote the report and prepared a walkthrough for the presentation. | [documentation/REPORT.md](documentation/REPORT.md)<br>[documentation/REPORT.md#5-discussion-and-improvements](documentation/REPORT.md#5-discussion-and-improvements)<br>[README.md#sample-walkthrough](#sample-walkthrough)<br>[documentation/AI-USAGE.md](documentation/AI-USAGE.md) |

## Open the Docker branch in VS Code

For a fresh checkout, run these commands in PowerShell or Terminal with Git and the VS Code command installed.

```sh
git clone --branch docker https://github.com/kunoa2580/COSC_329_Bayesian_Calendar.git StudyPlanner-Docker
code --new-window StudyPlanner-Docker
```

## Run with Docker Desktop

Start Docker Desktop in Linux container mode. From the folder containing `compose.yaml`, run

```sh
docker compose up --build
```

When you see “Study Planner is ready,” open [http://127.0.0.1:8787](http://127.0.0.1:8787).

- **Stop** with Ctrl+C. Run `docker compose down` to remove the stopped container and its network.
- **Start again** with `docker compose up`. Include `--build` after changing code or dependencies.
- **Test the model** with `docker compose run --rm planner python run.py --check`.
- **Regenerate the test results** with `docker compose run --rm planner python -m tests.reproduce`.

## Run directly with Python

From the `docker` checkout or its extracted ZIP, open a terminal in the folder containing `run.py`. Use Python 3.11 or 3.12 with virtual environment support and internet access for the first install.

On macOS or Linux with Bash, run

```bash
bash scripts/Start.command
```

The launcher creates `.venv`, installs the dependencies, and opens the planner.

For a manual setup, run the following from the same directory.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

On Windows, run these commands in PowerShell with Python 3.11 installed.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

The planner opens at `http://127.0.0.1:8787` and uses Vancouver time. No API key, calendar account, or dataset is required.

## Sample Walkthrough

1. Save an exam 14 days from today at 17:00 Vancouver time. Choose exam day for planning and leave **Study start** blank.
2. Load **Two hard** and generate a plan. Light review wins with expected utility **3.8880**. Open **Model guide** to see how the score was calculated.
3. Generate a plan with **One hard**, **Three hard**, and **Four hard**. The winners are retrieval quiz, timed mock exam, and intensive study, respectively.
4. Load **All easy** and generate a plan. Select **Apply to calendar**, then check that **Rest day** appears in **Local calendar**.

## Project and bug status

The model passed the reference checks and all 60 action calculations across 12 scenarios. The calendar tests found all five expected actions, including Rest day. [Test record](documentation/TESTING.md)

The planner only recommends one action at a time for the selected day. Saved events survive a browser refresh while the server runs. Stopping the server clears the temporary calendar.

No bugs are noticed at this point.

## Project layout and file requirements

| Location | Purpose |
|---|---|
| [model/](model/) | `bayesian.py` defines the network, inference, and utility. `planning.py` picks a feasible action and focus topic. |
| [frontend/](frontend/) | Exam and topic forms, action scores, model calculations, and the weekly calendar. |
| [backend/](backend/) | The web server handles requests. The CalDAV client reads and saves events. |
| [run.py](run.py), [requirements.txt](requirements.txt) | Service startup and Python dependencies. |
| [Dockerfile](Dockerfile), [compose.yaml](compose.yaml) | Container build and local port configuration. |
| [tests/](tests/), [Docker workflow](.github/workflows/docker.yml) | Model checks, calendar insertion checks, and CSV reproduction. |
| [documentation/](documentation/) | Report, model guide and diagram, test criteria, and AI disclosure. |
