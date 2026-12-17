from marshmallow import Schema, fields, validate, validates_schema, ValidationError

from models import CATEGORIES


class ExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    category = fields.Str(required=True, validate=validate.OneOf(CATEGORIES))
    equipment_needed = fields.Bool(load_default=False)


class WorkoutSchema(Schema):
    id = fields.Int(dump_only=True)
    date = fields.Date(required=True)  # expects "YYYY-MM-DD"
    duration_minutes = fields.Int(required=True, validate=validate.Range(min=1))
    notes = fields.Str(load_default=None)


class WorkoutExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    workout_id = fields.Int(dump_only=True)
    exercise_id = fields.Int(dump_only=True)
    reps = fields.Int(validate=validate.Range(min=0))
    sets = fields.Int(validate=validate.Range(min=0))
    duration_seconds = fields.Int(validate=validate.Range(min=0))

    # Shown when reading data, ignored when creating
    workout = fields.Nested(WorkoutSchema, dump_only=True)
    exercise = fields.Nested(ExerciseSchema, dump_only=True)

    @validates_schema
    def check_something_was_sent(self, data, **kwargs):
        # An exercise in a workout needs at least reps, sets or a duration
        if not any(key in data for key in ("reps", "sets", "duration_seconds")):
            raise ValidationError("Provide at least one of: reps, sets, duration_seconds.")


class WorkoutDetailSchema(WorkoutSchema):
    """A single workout, including its exercises with reps/sets/duration."""
    workout_exercises = fields.Nested(
        WorkoutExerciseSchema(exclude=("workout",)), many=True, dump_only=True
    )


class ExerciseDetailSchema(ExerciseSchema):
    """A single exercise, including the workouts it appears in."""
    workout_exercises = fields.Nested(
        WorkoutExerciseSchema(exclude=("exercise",)), many=True, dump_only=True
    )
