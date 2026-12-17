#!/usr/bin/env python3
from datetime import date

from app import app
from models import db, Exercise, Workout, WorkoutExercise

with app.app_context():
    # Clear old data first so running the seed again never creates duplicates
    # (join table first, because it points to the other two)
    WorkoutExercise.query.delete()
    Workout.query.delete()
    Exercise.query.delete()

    print("Creating exercises...")
    squat = Exercise(name="Squat", category="strength", equipment_needed=True)
    pushup = Exercise(name="Push-up", category="strength", equipment_needed=False)
    running = Exercise(name="Running", category="cardio", equipment_needed=False)
    yoga = Exercise(name="Yoga Flow", category="flexibility", equipment_needed=False)
    plank = Exercise(name="Plank", category="balance", equipment_needed=False)
    db.session.add_all([squat, pushup, running, yoga, plank])

    print("Creating workouts...")
    leg_day = Workout(date=date(2026, 1, 5), duration_minutes=45, notes="Leg day")
    cardio = Workout(date=date(2026, 1, 7), duration_minutes=30, notes="Easy cardio")
    full_body = Workout(date=date(2026, 1, 9), duration_minutes=60, notes="Full body session")
    db.session.add_all([leg_day, cardio, full_body])
    db.session.commit()  # commit now so every row has an id

    print("Adding exercises to workouts...")
    db.session.add_all([
        WorkoutExercise(workout_id=leg_day.id, exercise_id=squat.id, reps=10, sets=4),
        WorkoutExercise(workout_id=leg_day.id, exercise_id=plank.id, duration_seconds=60, sets=3),
        WorkoutExercise(workout_id=cardio.id, exercise_id=running.id, duration_seconds=1200),
        WorkoutExercise(workout_id=full_body.id, exercise_id=squat.id, reps=8, sets=3),
        WorkoutExercise(workout_id=full_body.id, exercise_id=pushup.id, reps=15, sets=3),
        WorkoutExercise(workout_id=full_body.id, exercise_id=yoga.id, duration_seconds=600),
    ])
    db.session.commit()

    print("Done! Database seeded.")
