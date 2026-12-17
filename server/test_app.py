import os

# Use a temporary in-memory database so the tests never touch app.db
os.environ["DATABASE_URI"] = "sqlite:///:memory:"

import pytest
from sqlalchemy.exc import IntegrityError

from app import app
from models import db, Exercise, Workout, WorkoutExercise


@pytest.fixture
def client():
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def make_workout(client):
    return client.post("/workouts", json={"date": "2026-01-05", "duration_minutes": 45}).get_json()


def make_exercise(client, name="Squat"):
    return client.post("/exercises", json={"name": name, "category": "strength"}).get_json()


# ---- endpoints ----

def test_create_and_list_workouts(client):
    res = client.post("/workouts", json={"date": "2026-01-05", "duration_minutes": 45, "notes": "Legs"})
    assert res.status_code == 201
    assert res.get_json()["notes"] == "Legs"
    assert len(client.get("/workouts").get_json()) == 1


def test_create_and_list_exercises(client):
    res = client.post("/exercises", json={"name": "Squat", "category": "strength", "equipment_needed": True})
    assert res.status_code == 201
    assert client.get("/exercises").get_json()[0]["equipment_needed"] is True


def test_add_exercise_to_workout_and_view_details(client):
    workout, exercise = make_workout(client), make_exercise(client)
    url = f"/workouts/{workout['id']}/exercises/{exercise['id']}/workout_exercises"
    res = client.post(url, json={"reps": 10, "sets": 3})
    assert res.status_code == 201

    detail = client.get(f"/workouts/{workout['id']}").get_json()
    assert detail["workout_exercises"][0]["reps"] == 10
    assert detail["workout_exercises"][0]["exercise"]["name"] == "Squat"

    detail = client.get(f"/exercises/{exercise['id']}").get_json()
    assert detail["workout_exercises"][0]["workout"]["duration_minutes"] == 45


def test_delete_workout_also_deletes_workout_exercises(client):
    workout, exercise = make_workout(client), make_exercise(client)
    client.post(f"/workouts/{workout['id']}/exercises/{exercise['id']}/workout_exercises", json={"reps": 5})
    assert client.delete(f"/workouts/{workout['id']}").status_code == 204
    assert WorkoutExercise.query.count() == 0
    assert Exercise.query.count() == 1  # the exercise itself stays


def test_delete_exercise_also_deletes_workout_exercises(client):
    workout, exercise = make_workout(client), make_exercise(client)
    client.post(f"/workouts/{workout['id']}/exercises/{exercise['id']}/workout_exercises", json={"reps": 5})
    assert client.delete(f"/exercises/{exercise['id']}").status_code == 204
    assert WorkoutExercise.query.count() == 0
    assert Workout.query.count() == 1


def test_not_found(client):
    assert client.get("/workouts/99").status_code == 404
    assert client.get("/exercises/99").status_code == 404
    assert client.delete("/workouts/99").status_code == 404
    assert client.delete("/exercises/99").status_code == 404
    assert client.post("/workouts/99/exercises/99/workout_exercises", json={"reps": 1}).status_code == 404


# ---- schema validations (bad requests return 400) ----

def test_schema_rejects_bad_data(client):
    assert client.post("/workouts", json={"date": "2026-01-05", "duration_minutes": 0}).status_code == 400
    assert client.post("/workouts", json={"duration_minutes": 30}).status_code == 400
    assert client.post("/exercises", json={"name": "Jump", "category": "dancing"}).status_code == 400
    assert client.post("/exercises", json={"name": "", "category": "cardio"}).status_code == 400


def test_schema_requires_reps_sets_or_duration(client):
    workout, exercise = make_workout(client), make_exercise(client)
    url = f"/workouts/{workout['id']}/exercises/{exercise['id']}/workout_exercises"
    assert client.post(url, json={}).status_code == 400
    assert client.post(url, json={"reps": -5}).status_code == 400


def test_duplicate_exercise_name_and_duplicate_link(client):
    workout, exercise = make_workout(client), make_exercise(client)
    assert client.post("/exercises", json={"name": "Squat", "category": "cardio"}).status_code == 409
    url = f"/workouts/{workout['id']}/exercises/{exercise['id']}/workout_exercises"
    assert client.post(url, json={"reps": 5}).status_code == 201
    assert client.post(url, json={"reps": 5}).status_code == 409


# ---- model validations ----

def test_model_validations(client):
    with pytest.raises(ValueError):
        Exercise(name="   ", category="cardio")
    with pytest.raises(ValueError):
        Exercise(name="Jump", category="dancing")
    with pytest.raises(ValueError):
        Workout(duration_minutes=-10)
    with pytest.raises(ValueError):
        WorkoutExercise(reps=-1)


# ---- table constraints (the database itself refuses bad data) ----

def test_table_constraints(client):
    from datetime import date
    db.session.add(Workout(date=date(2026, 1, 1), duration_minutes=30))
    db.session.commit()
    # Bypass the model validation with raw SQL to prove the database enforces it too
    with pytest.raises(IntegrityError):
        db.session.execute(db.text("INSERT INTO workouts (date, duration_minutes) VALUES ('2026-01-02', 0)"))
    db.session.rollback()
    with pytest.raises(IntegrityError):
        db.session.execute(db.text("INSERT INTO exercises (name, category, equipment_needed) VALUES ('', 'cardio', 0)"))
    db.session.rollback()
