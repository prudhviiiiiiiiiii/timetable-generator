# Automated Timetable Generator

A full-stack Django application that automatically builds a clash-free class
timetable from teachers, subjects, rooms and sections you enter — built as an
internship project.

## How it works

- **Data model** — Teachers, Subjects, Classrooms, Class Groups (sections) and
  Time Slots are plain Django models, managed through the built-in Django
  admin (no custom forms needed for data entry).
- **Scheduling engine** (`scheduler/generator.py`) — a rule-based greedy
  algorithm. For each section, it places each subject's required periods into
  the first free slot where the class, a qualifying teacher, and a suitable
  room are *all* simultaneously free, respecting each teacher's daily period
  cap and avoiding placing the same subject twice a day where possible. Labs
  are scheduled as consecutive double periods in a lab room automatically.
  Anything that can't be placed is reported on the dashboard instead of
  failing silently.
- **Frontend** — server-rendered Django templates styled like a departure
  board: each generated timetable is literally a grid of "flap" cells, one
  per period.

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py runserver
```

Then visit `http://127.0.0.1:8000/signup/` and create an account — no admin
needed. Every account gets its own private workspace.

## How access works (self-service, multi-tenant)

- Anyone can sign up at `/signup/`.
- Everything a user creates (teachers, subjects, rooms, sections, time slots,
  and the generated timetable) is **private to their account** — other users
  can't see or reach it, even by guessing a URL.
- Inside the app (no Django admin needed) each user manages their own data
  from the nav bar: **Teachers / Subjects / Rooms / Sections / Slots**. Each
  page has an inline "add" form plus a table of what's already there.
- Typical order: add Time Slots → Classrooms → Teachers → Subjects (assign
  qualified teachers) → Sections (assign subjects) → click **Generate
  Timetable** on the dashboard.
- `python manage.py seed_demo_data <username>` optionally loads sample data
  into one user's account for a quick demo, instead of typing it all by hand.
- `python manage.py createsuperuser` still works if you want a Django-admin
  account (`/admin/`) for looking at the database directly, but it's not
  required for normal use.

Then visit:
- `http://127.0.0.1:8000/` — dashboard, click **Generate Timetable**
- `http://127.0.0.1:8000/admin/` — add/edit teachers, subjects, rooms, sections, time slots
- `http://127.0.0.1:8000/class/<id>/` — a section's timetable
- `http://127.0.0.1:8000/teacher/<id>/` — a teacher's personal timetable

## Typical data-entry order

1. **Time Slots** — days/periods/timings (or just run `seed_demo_data`)
2. **Classrooms** — mark labs with `is_lab`
3. **Teachers**
4. **Subjects** — set `periods_per_week`, mark labs, assign qualified teachers
5. **Class Groups** — assign the subjects each section takes
6. Click **Generate Timetable** on the dashboard

## Project structure

```
timetable_project/     Django project settings/urls
scheduler/              the app: models, admin, generator, views, templates
  models.py              Teacher, Subject, Classroom, ClassGroup, TimeSlot, TimetableEntry
  generator.py            the scheduling algorithm
  views.py / urls.py      dashboard + timetable pages
  templates/scheduler/    HTML templates
  management/commands/    seed_demo_data.py
static/css/style.css     design system
```

## Ideas for extending this (good for a viva / demo talking points)

- Swap the greedy algorithm for a constraint solver (e.g. Google OR-Tools) to
  guarantee a solution exists or prove none does.
- Add PDF/Excel export of a section or teacher's timetable.
- Add teacher/student login so each person only sees their own board.
- Add a "regenerate around a fixed slot" mode for manual overrides.
