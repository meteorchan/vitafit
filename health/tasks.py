import logging
from celery import shared_task
from django.db.models import Avg

logger = logging.getLogger(__name__)


@shared_task
def update_food_rating(food_id):
    from .models import Food, FoodRating
    try:
        food = Food.objects.get(id=food_id)
        avg = FoodRating.objects.filter(food=food).aggregate(avg=Avg("rating"))["avg"]
        food.total_rating = round(avg or 0, 2)
        food.save(update_fields=["total_rating"])
        logger.info(f"Updated food rating for {food.name}: {food.total_rating}")
    except Food.DoesNotExist:
        logger.error(f"Food {food_id} not found")


@shared_task
def update_exercise_rating(exercise_id):
    from .models import Exercise, ExerciseRating
    try:
        exercise = Exercise.objects.get(id=exercise_id)
        avg = ExerciseRating.objects.filter(exercise=exercise).aggregate(avg=Avg("rating"))["avg"]
        exercise.total_rating = round(avg or 0, 2)
        exercise.save(update_fields=["total_rating"])
        logger.info(f"Updated exercise rating for {exercise.name}: {exercise.total_rating}")
    except Exercise.DoesNotExist:
        logger.error(f"Exercise {exercise_id} not found")
