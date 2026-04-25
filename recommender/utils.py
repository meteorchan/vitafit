"""
High-level recommendation helpers used by health views.
Mirrors smart-library's recommender/utils.py.
"""
import logging
from typing import List

from health.models import Food, Exercise, FoodLog, ExerciseLog

logger = logging.getLogger(__name__)


def get_user_food_recommendations(user, max_results: int = 8) -> List[Food]:
    """
    Return a list of recommended Food objects for a user based on their food log history.
    Falls back to goal-based recommendations if no history exists.
    """
    from .recommendation import calculate_food_recommendations

    logged_foods = list(
        Food.objects.filter(logs__user=user)
        .distinct()
        .select_related("category")
    )

    if not logged_foods:
        # Cold-start: recommend by goal tag
        goal = getattr(user, "goal", "weight_loss")
        return list(
            Food.objects.filter(goal_tags__icontains=goal)
            .select_related("category")
            .order_by("-total_logged")[:max_results]
        )

    id_score_pairs = calculate_food_recommendations(logged_foods, user=user, max_results=max_results)
    food_ids = [fid for fid, _ in id_score_pairs]
    foods_qs = Food.objects.filter(id__in=food_ids).select_related("category")
    score_map = {fid: score for fid, score in id_score_pairs}
    return sorted(foods_qs, key=lambda f: score_map.get(f.id, 0), reverse=True)


def get_user_exercise_recommendations(user, max_results: int = 8) -> List[Exercise]:
    """
    Return a list of recommended Exercise objects for a user based on their exercise log history.
    Falls back to goal + level-based recommendations if no history exists.
    """
    from .recommendation import calculate_exercise_recommendations

    logged_exercises = list(
        Exercise.objects.filter(logs__user=user)
        .distinct()
        .select_related("category")
    )

    if not logged_exercises:
        # Cold-start: recommend by goal + fitness level
        goal = getattr(user, "goal", "weight_loss")
        level = getattr(user, "fitness_level", "beginner")
        return list(
            Exercise.objects.filter(goal_tags__icontains=goal, level=level)
            .select_related("category")
            .order_by("-total_logged")[:max_results]
        )

    id_score_pairs = calculate_exercise_recommendations(logged_exercises, user=user, max_results=max_results)
    ex_ids = [eid for eid, _ in id_score_pairs]
    exercises_qs = Exercise.objects.filter(id__in=ex_ids).select_related("category")
    score_map = {eid: score for eid, score in id_score_pairs}
    return sorted(exercises_qs, key=lambda e: score_map.get(e.id, 0), reverse=True)
