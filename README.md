# ChoreCal

[![web-app](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/web-app.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/web-app.yml)
[![rotation-service](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/rotation-service.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/rotation-service.yml)
[![calendar-service](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/calendar-service.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/calendar-service.yml)

## Description 

Created so you can stop beefing with your roommates about why the trash has been piled to the brim for two weeks.

One person makes a household / event and shares the link. Add chores and how often they happen. Everyone adds their name and the days they're free. Hit "Generate schedule" and the app splits everything up evenly and conveniently. Each person gets a Google Calendar link for their chores to easily add to their Google Calendars.
Each household gets a code which they can use to reaccess the scheduler, to regenerate their schedules. This code / link to the scheduler is automatically added into their google calendar events.

## Docker Hub images

- web-app: https://hub.docker.com/r/khidirahmed/web-app
- rotation-service: https://hub.docker.com/r/khidirahmed/rotation-service
- calendar-service: https://hub.docker.com/r/khidirahmed/calendar-service

## Team

- [Alissa Wu](https://github.com/alissawu)
- [Pope Cruz](https://github.com/pope-cruz)
- [Khidir Ahmed](https://github.com/khidirahmed)
- [Adil Inayat](https://github.com/ai2652-png)
 
## What's in here
 
- `web-app/`: the site (pages, forms, database code) 
- `rotation-service/`: `POST /assign` picks who does what and when. 
- `calendar-service/`: makes the Google Calendar links.
- MongoDB: stores the households, roommates, chores, and schedules.

## Services

### web-app

The Flask app lets users manage households, roommates, and chores, then generates schedules and Google Calendar links using the other services.

- Port: `5050` on the host (`5000` inside the container)
- Environment variables: `MONGO_URI`, `ROTATION_URL`, `CALENDAR_URL`; optional `SECRET_KEY` (defaults to `dev`)
- Code: `app.py` (routes), `db.py` (MongoDB operations), `services.py` (calls to the other services)

**Run it with the rest of the app** from the repo root:

```bash
docker compose up --build web-app
```

**Test it:**

```bash
cd web-app
python -m pytest
```

### rotation-service

Algorithmically assigns roommates to which chores they have to do on which day.
Each chore is spread evenly across the week (2 times a week is Monday and Thursday), and each slot goes to the roommate who is free that day and has the fewest chores so far, with ties going alphabetically. Slots nobody is free for come back as `unassigned` so the web app can warn that they are not assigned. 

- Port: `5001`
- Environment variables: none
- Code: `app.py` (routes), `scheduler.py` (`spread_slots`, `assign`), `validation.py` (request checks)

**Run it with the rest of the app** from the repo root:

```bash
docker compose up --build rotation-service
```

**Run it on its own:**

```bash
cd rotation-service
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then check it with `curl localhost:5001/health`, which returns `{"status": "ok"}`.

**Test it:**

```bash
cd rotation-service
python -m pytest --cov=. --cov-report=term-missing
```

CI runs the same tests and fails the build if coverage drops below 80%.

**API**

`GET /health` returns `{"status": "ok"}`.

`POST /assign` takes roommates and chores and returns the schedule:

```bash
curl -X POST localhost:5001/assign \
  -H "Content-Type: application/json" \
  -d '{
    "roommates": [
      {"name": "alissa", "free_days": ["mon", "thu"]},
      {"name": "khidir", "free_days": ["mon", "wed"]}
    ],
    "chores": [
      {"name": "trash", "times_per_week": 2, "start_date": "2026-12-15", "end_date": "2027-05-15"},
      {"name": "dishes", "times_per_week": 3, "start_date": "2026-12-15", "end_date": "2027-05-15"}
    ]
  }'
```

```json
{
  "assignments": [
    {"chore": "trash", "day": "mon", "person": "alissa", "start_date": "2026-12-15", "end_date": "2027-05-15"},
    {"chore": "trash", "day": "thu", "person": "alissa", "start_date": "2026-12-15", "end_date": "2027-05-15"},
    {"chore": "dishes", "day": "mon", "person": "khidir", "start_date": "2026-12-15", "end_date": "2027-05-15"},
    {"chore": "dishes", "day": "wed", "person": "khidir", "start_date": "2026-12-15", "end_date": "2027-05-15"}
  ],
  "unassigned": [
    {"chore": "dishes", "day": "fri", "start_date": "2026-12-15", "end_date": "2027-05-15"}
  ]
}
```

Days are `mon` through `sun`, and dates are `YYYY-MM-DD`. Each chore's dates are copied onto its slots unchanged.

How often a chore happens decides its days:

| times per week | days |
|---|---|
| 1 | mon |
| 2 | mon, thu |
| 3 | mon, wed, fri |
| 4 | mon, tue, thu, sat |
| 5 | mon, tue, wed, fri, sat |
| 6 | mon to sat |
| 7 | every day |

Bad requests get a `400` with an `error` message, for example `{"error": "chores[0]: 'times_per_week' must be a whole number from 1 to 7"}`. That happens when:

- the body is missing or is not valid JSON
- `roommates` or `chores` is not a list
- a roommate has no name, a duplicate name, or a day that is not `mon` to `sun`
- a chore has no name, `times_per_week` is not a whole number from 1 to 7, a date is not `YYYY-MM-DD`, or `end_date` is before `start_date`

An empty `roommates` list is allowed and returns every slot as `unassigned`.

### calendar-service

Generates recurring Google Calendar links from the assignments returned by the rotation service. Links are grouped by roommate, and each calendar event includes the household editing URL.

- Port: `5002`
- Environment variables: none
- Code: `app.py` (routes), `gcal.py` (calendar links and recurrence rules), `validation.py` (request checks)

**Run it with the rest of the app** from the repo root:

```bash
docker compose up --build calendar-service
```

**Run it on its own:**

```bash
cd calendar-service
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then check it with `curl localhost:5002/health`, which returns `{"status": "ok"}`.

**Test it:**

```bash
cd calendar-service
python -m pytest --cov=. --cov-report=term-missing
```

CI runs the same tests and fails the build if coverage drops below 80%.

**API**

`GET /health` returns `{"status": "ok"}`.

`POST /links` takes assignments and a household editing URL:

```bash
curl -X POST localhost:5002/links \
  -H "Content-Type: application/json" \
  -d '{
    "assignments": [
      {
        "person": "alice",
        "chore": "trash",
        "day": "mon",
        "start_date": "2026-12-14",
        "end_date": "2027-01-31"
      }
    ],
    "edit_url": "https://example.com/h/abc123"
  }'
```

Example response with a shortened calendar URL:

```json
{
  "links": {
    "alice": [
      {
        "chore": "trash",
        "day": "mon",
        "url": "https://calendar.google.com/calendar/render?..."
      }
    ]
  }
}
```

Events are generated as recurring all-day events, starting on the first matching weekday on or after the start date.

Bad requests get a `400` with an `error` message. That happens when:

- the body is missing or is not valid JSON
- `assignments` is not a list
- an assignment contains missing or invalid fields
- a weekday or date is invalid
- the end date is before the start date
- `edit_url` is missing or empty

An empty assignments list is allowed and returns `{"links": {}}`.


## Setup and Run

For a local build and run:

```bash
cp .env.example .env
docker compose up --build
```

Open `http://localhost:5050`.

Live deployment: [http://162.243.68.71:5050](http://162.243.68.71:5050).

To pull and run Docker Hub images on a server, set `DOCKERHUB_USERNAME` in `.env`, then run:

```bash
docker compose pull web-app rotation-service calendar-service
docker compose up -d --remove-orphans
docker compose ps
```
 
## Environment variables

- `MONGO_URI`: MongoDB connection string. The Compose default is `mongodb://mongo:27017/chorecal`.
- `ROTATION_URL`: rotation service URL. The Compose default is `http://rotation-service:5001`.
- `CALENDAR_URL`: calendar service URL. The Compose default is `http://calendar-service:5002`.
- `DOCKERHUB_USERNAME`: username used for the three application image names.

## Starter Data

No seed data is required; the database starts empty. From the home page, create a household, add roommates and chores, then click **Generate schedule**.

For example, create a household and add these roommates with their available days:

| Roommate | Free days |
|---|---|
| Aaron | mon, tue, thu |
| Bob | tue, wed, fri |
| Charlie | mon, fri, sun |

Add these chores with their weekly frequency and date range:

| Chore | Times per week | Start date | End date |
|---|---:|---|---|
| Take out trash | 2 | 2026-12-16 | 2027-01-31 |
| Wash dishes | 3 | 2026-12-16 | 2027-01-31 |

After adding them, click **Generate schedule** to assign the chores to roommates on their free days.

## Example Configuration Files

[.env.example](.env.example) contains the Docker Compose environment template:

```dotenv
MONGO_URI=mongodb://mongo:27017/chorecal
ROTATION_URL=http://rotation-service:5001
CALENDAR_URL=http://calendar-service:5002
DOCKERHUB_USERNAME=your-dockerhub-username
```
 
