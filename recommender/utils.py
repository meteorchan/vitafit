"""
High-level recommendation helpers used by health views.

Revisi November 2026:
- Preferensi diet (makanan) dan level kebugaran (olahraga) menjadi filter wajib.
- Cold-start TIDAK pernah melonggarkan filter diet maupun level. Jika item yang cocok dengan goal kurang dari
  jumlah yang diminta, sisa slot diisi item lain yang tetap lolos filter diet/level (goal dilonggarkan).
  Jika tetap kurang, sistem menampilkan lebih sedikit item daripada menampilkan item yang tidak aman.
"""
import logging
from typing import List

from health.models import Food, Exercise
from .constraints import allowed_food_ids, allowed_exercise_ids, allowed_levels, diet_q, _tag_q

logger = logging.getLogger(__name__)


def _cold_start(qs_constrained, goal, max_results):
    primary = list(qs_constrained.filter(_tag_q("goal_tags", goal)).order_by("-total_logged", "id")[:max_results])
    if len(primary) < max_results:
        taken = [i.id for i in primary]
        filler = qs_constrained.exclude(id__in=taken).order_by("-total_logged", "id")[: max_results - len(primary)]
        primary.extend(filler)
    return primary


def get_user_food_recommendations(user, max_results: int = 8) -> List[Food]:
    from .recommendation import calculate_food_recommendations

    logged_foods = list(Food.objects.filter(logs__user=user).distinct().select_related("category"))
    if not logged_foods:
        goal = getattr(user, "goal", "weight_loss")
        qs = Food.objects.filter(diet_q(getattr(user, "dietary_preference", "none"))).select_related("category")
        return _cold_start(qs, goal, max_results)

    pairs = calculate_food_recommendations(logged_foods, user=user, max_results=max_results,
                                           allowed_ids=allowed_food_ids(user))
    score = dict(pairs)
    return sorted(Food.objects.filter(id__in=score).select_related("category"), key=lambda f: (-score[f.id], f.id))


def get_user_exercise_recommendations(user, max_results: int = 8) -> List[Exercise]:
    from .recommendation import calculate_exercise_recommendations

    logged = list(Exercise.objects.filter(logs__user=user).distinct().select_related("category"))
    if not logged:
        goal = getattr(user, "goal", "weight_loss")
        levels = allowed_levels(getattr(user, "fitness_level", "beginner"))
        qs = Exercise.objects.filter(level__in=levels).select_related("category")
        return _cold_start(qs, goal, max_results)

    pairs = calculate_exercise_recommendations(logged, user=user, max_results=max_results,
                                               allowed_ids=allowed_exercise_ids(user))
    score = dict(pairs)
    return sorted(Exercise.objects.filter(id__in=score).select_related("category"), key=lambda e: (-score[e.id], e.id))
