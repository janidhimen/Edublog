# BBA Study Desk: web pilot

A question-and-answer site for one class: Third Year BBA, Semester 6, **DSE-3 Investment and Portfolio Management**
(VNSGU syllabus effective from 2025-26). It is not an official university service.

- **Teaching:** explains the five units and works numericals with exact calculators (risk and return, two-asset
  Markowitz, CAPM, Single Index, Sharpe/Treynor/Jensen, NAV and loads, SIP, RSI, MACD).
- **Classroom style:** a student can start a class on any syllabus topic. The assistant teaches one idea at a time, asks a
  question, waits, and responds to the reply. "Listen" reads an answer aloud with the device's built-in voice.
- **Circulars:** checks https://www.vnsgu.ac.in/circulars daily and has the AI read each PDF, scans included.
  Students see a circular only after staff approve its notes at `/admin`.
- **Unknowns:** the assistant is told to refer students to the office rather than guess. Those questions are listed at `/admin`.

## Run it

Needs Python 3.10 or later.

```bash
cd pilot
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # then fill in the values
uvicorn app.main:app      # students: http://localhost:8000   staff: http://localhost:8000/admin
```

AI sign-in: on your own computer use `ant auth login`   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
On a hosted server set `ANTHROPIC_API_KEY`. Usage is billed to that account; the limits in `.env` cap questions per day.

## Before students use it

1. Replace every "NOT PROVIDED YET" in `content/department.md`.
2. Open `/admin`, fetch the circulars, compare each note with its PDF, and approve the correct ones.
3. Have a finance teacher check a set of real exam questions.
4. Host it over HTTPS with one server process and a permanent disk for `DATA_DIR`. Staff and class codes must not travel over plain HTTP.

To teach another paper, edit `content/syllabus.json` and the first paragraph of `RULES` in `app/tutor.py`.

## Tests

```bash
pip install -r requirements-dev.txt && python -m pytest
```

The tests use prepared AI replies, so they need no key and cost nothing. They do not measure answer quality.
