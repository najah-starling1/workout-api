# Workout Tracker API

## Description

A backend API for a personal-trainer workout app, built with **Flask**, **SQLAlchemy** and **Marshmallow**.
Trainers can create workouts and reusable exercises, then add exercises to a workout with
reps, sets or a duration. A single workout shows all of its exercises, and a single exercise shows
all the workouts it appears in.

**Models**
- `Exercise`: name, category, equipment_needed
- `Workout`: date, duration_minutes, notes
- `WorkoutExercise` (join table): workout_id, exercise_id, reps, sets, duration_seconds

**Relationships**
- A workout has many exercises through `WorkoutExercise`, and an exercise has many workouts through it.
- Deleting a workout or an exercise also deletes its `WorkoutExercise` rows.

**Validations**
- *Table constraints:* unique and non-empty exercise name, workout duration greater than 0,
  reps/sets/duration_seconds not negative, and an exercise can only be added once per workout.
- *Model validations:* exercise name not empty, category must be valid, duration must be a positive
  whole number, reps/sets/duration_seconds not negative.
- *Schema validations:* required fields, category must be one of `strength`, `cardio`, `flexibility`,
  `balance`, duration at least 1, date format `YYYY-MM-DD`, and at least one of reps, sets or
  duration_seconds is needed when adding an exercise to a workout.

## Installation

```bash
pipenv install
pipenv shell
cd server
export FLASK_APP=app.py
flask db upgrade     # creates the tables (the migration is already included)
python seed.py       # adds example exercises and workouts (safe to run again)
```

> If you change a model, run `flask db migrate -m "message"` and then `flask db upgrade`.

## Run

```bash
cd server
flask run --port 5555
```

(or `python app.py`). The API runs at **http://localhost:5555**.

Run the tests with `pytest` inside `server/`.

## Endpoints

| Method | Endpoint | Description | Success | Errors |
|--------|----------|-------------|---------|--------|
| GET | `/workouts` | List all workouts | 200 | |
| GET | `/workouts/<id>` | One workout with its exercises, including reps, sets and duration | 200 | 404 |
| POST | `/workouts` | Create a workout. Body: `date`, `duration_minutes`, optional `notes` | 201 | 400 |
| DELETE | `/workouts/<id>` | Delete a workout and its workout_exercises | 204 | 404 |
| GET | `/exercises` | List all exercises | 200 | |
| GET | `/exercises/<id>` | One exercise with the workouts it appears in | 200 | 404 |
| POST | `/exercises` | Create an exercise. Body: `name`, `category`, optional `equipment_needed` | 201 | 400, 409 (name taken) |
| DELETE | `/exercises/<id>` | Delete an exercise and its workout_exercises | 204 | 404 |
| POST | `/workouts/<workout_id>/exercises/<exercise_id>/workout_exercises` | Add an exercise to a workout. Body: `reps`, `sets` and/or `duration_seconds` | 201 | 400, 404, 409 (already added) |

Errors look like `{"errors": [...]}` (400, 409) or `{"error": "..."}` (404).

### Examples

```bash
# create a workout
curl -X POST localhost:5555/workouts -H "Content-Type: application/json" \
  -d '{"date": "2026-02-01", "duration_minutes": 40, "notes": "Upper body"}'

# create an exercise
curl -X POST localhost:5555/exercises -H "Content-Type: application/json" \
  -d '{"name": "Bench Press", "category": "strength", "equipment_needed": true}'

# add exercise 1 to workout 1
curl -X POST localhost:5555/workouts/1/exercises/1/workout_exercises \
  -H "Content-Type: application/json" -d '{"reps": 10, "sets": 4}'

# view the workout with its exercises
curl localhost:5555/workouts/1
```
