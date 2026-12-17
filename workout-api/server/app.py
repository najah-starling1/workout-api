import os

from flask import Flask, jsonify, request
from flask_migrate import Migrate
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from models import db, Exercise, Workout, WorkoutExercise
from schemas import (
    ExerciseSchema, ExerciseDetailSchema,
    WorkoutSchema, WorkoutDetailSchema,
    WorkoutExerciseSchema,
)

app = Flask(__name__)
# DATABASE_URI can be overridden (the tests use this to get a temporary database)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URI", "sqlite:///app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

migrate = Migrate(app, db)
db.init_app(app)


def create_item(model, schema, **extra):
    """Validate the JSON body, save a new row and return it.
    `extra` holds values that come from the URL (like workout_id)."""
    try:
        data = schema.load(request.get_json(silent=True) or {})  # schema validation
        item = model(**data, **extra)                            # model validation
        db.session.add(item)
        db.session.commit()                                      # table constraints
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400
    except ValueError as err:
        return jsonify({"errors": [str(err)]}), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify({"errors": ["That record already exists or breaks a database rule."]}), 409
    return jsonify(schema.dump(item)), 201


def delete_item(model, item_id):
    """Delete a row by id. Its workout_exercises are deleted too (cascade)."""
    item = db.session.get(model, item_id)
    if item is None:
        return jsonify({"error": f"{model.__name__} not found"}), 404
    db.session.delete(item)
    db.session.commit()
    return "", 204


# ---------- Workouts ----------

@app.route("/workouts", methods=["GET"])
def get_workouts():
    workouts = Workout.query.all()
    return jsonify(WorkoutSchema(many=True).dump(workouts)), 200


@app.route("/workouts/<int:workout_id>", methods=["GET"])
def get_workout(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        return jsonify({"error": "Workout not found"}), 404
    return jsonify(WorkoutDetailSchema().dump(workout)), 200


@app.route("/workouts", methods=["POST"])
def create_workout():
    return create_item(Workout, WorkoutSchema())


@app.route("/workouts/<int:workout_id>", methods=["DELETE"])
def delete_workout(workout_id):
    return delete_item(Workout, workout_id)


# ---------- Exercises ----------

@app.route("/exercises", methods=["GET"])
def get_exercises():
    exercises = Exercise.query.all()
    return jsonify(ExerciseSchema(many=True).dump(exercises)), 200


@app.route("/exercises/<int:exercise_id>", methods=["GET"])
def get_exercise(exercise_id):
    exercise = db.session.get(Exercise, exercise_id)
    if exercise is None:
        return jsonify({"error": "Exercise not found"}), 404
    return jsonify(ExerciseDetailSchema().dump(exercise)), 200


@app.route("/exercises", methods=["POST"])
def create_exercise():
    return create_item(Exercise, ExerciseSchema())


@app.route("/exercises/<int:exercise_id>", methods=["DELETE"])
def delete_exercise(exercise_id):
    return delete_item(Exercise, exercise_id)


# ---------- Add an exercise to a workout ----------

@app.route(
    "/workouts/<int:workout_id>/exercises/<int:exercise_id>/workout_exercises",
    methods=["POST"],
)
def add_exercise_to_workout(workout_id, exercise_id):
    if db.session.get(Workout, workout_id) is None:
        return jsonify({"error": "Workout not found"}), 404
    if db.session.get(Exercise, exercise_id) is None:
        return jsonify({"error": "Exercise not found"}), 404
    return create_item(
        WorkoutExercise, WorkoutExerciseSchema(exclude=("workout", "exercise")),
        workout_id=workout_id, exercise_id=exercise_id,
    )


if __name__ == "__main__":
    app.run(port=5555, debug=True)
