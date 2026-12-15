# ChoreCal

## Description 

Created so you can stop beefing with your roommates about why the trash has been piled to the brim for two weeks.

One person makes a household / event and shares the link. Add chores and how often they happen. Everyone adds their name and the days they're free. Hit "Generate schedule" and the app splits everything up evenly and conveniently. Each person gets a Google Calendar link for their chores to easily add to their Google Calendars.
Each household gets a code which they can use to reaccess the scheduler, to regenerate their schedules. This code / link to the scheduler is automatically added into their google calendar events.

## Badges (note these don't exist yet)

[![web-app](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/web-app.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/web-app.yml)
[![rotation-service](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/rotation-service.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/rotation-service.yml)
[![calendar-service](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/calendar-service.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-mega-knights/actions/workflows/calendar-service.yml)

## Docker Hub images

- web-app: LINK TBD
- rotation-service: LINK TBD
- calendar-service: LINK TBD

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

### rotation-service

Decides who does which chore on which day. Each chore is spread evenly across the week (2 times a week is Monday and Thursday), and each slot goes to the roommate who is free that day and has the fewest chores so far, with ties going alphabetically. Slots nobody is free for come back as `unassigned` so the web app can warn about them.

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

## Setup and Run
 
TO BE FILLED IN ONCE WE DO THIS PART
 
## Environment variables
 
TO BE FILLED IN ONCE WE HAVE AN ENV FILE

## Starter Data

## Example Configuration Files

 
