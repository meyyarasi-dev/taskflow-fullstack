# TaskFlow Fullstack

A database-backed task management web application with a compact API and responsive interface.

## Features
- Create, filter, complete and delete tasks
- SQLite persistence with parameterized SQL
- REST API and browser interface
- Input validation and status counters

## Version 2 features

Projects, deadlines, task metadata, comments, overdue search, project and completion reporting, foreign-key relationships. Local single-user application.

## Architecture

- `app.py`: HTTP routing, input models, application lifecycle.
- `workspace.py`: domain logic and extended features.
- `test_app.py` and `test_extended.py`: regression and feature integration tests.
- `Dockerfile`: reproducible container setup.

## Version 3 features

Task subtasks, prerequisite graph with cycle detection, ready-task queue, worklogs, date-range summaries and CSV export. Prerequisites inform readiness, not enforced completion.

New modules: `planning.py`, `worklogs.py`. See [architecture and API workflow](ARCHITECTURE.md). Run `python example_client.py` against a running local application.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the API reference. Open the root URL for the task dashboard. Single-user local demo; no account authentication.

## Tests

```bash
python -m unittest discover -v
```

## Scope

This application is intended for local development and demonstration. It is not production-ready. Dependencies have their own licenses.
