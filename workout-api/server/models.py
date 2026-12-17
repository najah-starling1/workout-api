from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import validates
from sqlalchemy.ext.associationproxy import association_proxy

db = SQLAlchemy()

# Allowed exercise categories (used by the model and the schema)
CATEGORIES = ["strength", "cardio", "flexibility", "balance"]


class Exercise(db.Model):
    __tablename__ = "exercises"

    # Table constraints: names must be unique and not empty
    __table_args__ = (
        db.UniqueConstraint("name", name="uq_exercise_name"),
        db.CheckConstraint("length(name) > 0", name="ck_exercise_name_not_empty"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    category = db.Column(db.String, nullable=False)
    equipment_needed = db.Column(db.Boolean, nullable=False, default=False)

    # An exercise has many workout_exercises. Deleting the exercise deletes them too.
    workout_exercises = db.relationship(
        "WorkoutExercise", back_populates="exercise", cascade="all, delete-orphan"
    )
    # An exercise has many workouts through workout_exercises
    workouts = association_proxy("workout_exercises", "workout")

    # Model validations
    @validates("name")
    def validate_name(self, key, value):
        if not value or not value.strip():
            raise ValueError("Exercise name cannot be empty.")
        return value.strip()

    @validates("category")
    def validate_category(self, key, value):
        if value not in CATEGORIES:
            raise ValueError("Category must be one of: " + ", ".join(CATEGORIES))
        return value


class Workout(db.Model):
    __tablename__ = "workouts"

    # Table constraint: a workout must last longer than 0 minutes
    __table_args__ = (
        db.CheckConstraint("duration_minutes > 0", name="ck_workout_duration_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text)

    # A workout has many workout_exercises. Deleting the workout deletes them too.
    workout_exercises = db.relationship(
        "WorkoutExercise", back_populates="workout", cascade="all, delete-orphan"
    )
    # A workout has many exercises through workout_exercises
    exercises = association_proxy("workout_exercises", "exercise")

    # Model validation
    @validates("duration_minutes")
    def validate_duration(self, key, value):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Duration must be a whole number greater than 0.")
        return value


class WorkoutExercise(db.Model):
    __tablename__ = "workout_exercises"

    # Table constraints: no negative numbers, and an exercise can only be added once per workout
    __table_args__ = (
        db.CheckConstraint("reps >= 0", name="ck_we_reps_not_negative"),
        db.CheckConstraint("sets >= 0", name="ck_we_sets_not_negative"),
        db.CheckConstraint("duration_seconds >= 0", name="ck_we_seconds_not_negative"),
        db.UniqueConstraint("workout_id", "exercise_id", name="uq_workout_exercise"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey("workouts.id"), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey("exercises.id"), nullable=False)
    reps = db.Column(db.Integer)
    sets = db.Column(db.Integer)
    duration_seconds = db.Column(db.Integer)

    # A workout_exercise belongs to one workout and one exercise
    workout = db.relationship("Workout", back_populates="workout_exercises")
    exercise = db.relationship("Exercise", back_populates="workout_exercises")

    # Model validation: reps, sets and duration can be empty, but never negative
    @validates("reps", "sets", "duration_seconds")
    def validate_numbers(self, key, value):
        if value is not None and (not isinstance(value, int) or value < 0):
            raise ValueError(f"{key} must be a whole number of 0 or more.")
        return value
