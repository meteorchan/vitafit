"""
Recommendation evaluation metrics.
Mirrors smart-library's recommender/metrics.py adapted for Food and Exercise.
"""
import numpy as np
from django.db.models import Count

from health.models import Food, Exercise, FoodLog, ExerciseLog, FoodRating, ExerciseRating
from .recommendation import calculate_food_recommendations, calculate_exercise_recommendations


class FoodRecommendationMetrics:
    def __init__(self):
        self.results = {}

    def calculate_precision_at_k(self, user, k=10):
        logs = FoodLog.objects.filter(user=user).select_related("food").order_by("created_at", "id")
        if logs.count() < 2:
            return None

        split = int(logs.count() * 0.8)
        train_logs = logs[:split]
        test_logs = logs[split:]
        if not test_logs:
            return None

        train_foods = [log.food for log in train_logs]
        test_food_ids = {log.food_id for log in test_logs}

        recommendations = calculate_food_recommendations(train_foods, max_results=k)
        recommended_ids = [fid for fid, _ in recommendations]
        hits = len(set(recommended_ids) & test_food_ids)
        return hits / k if k > 0 else 0

    def calculate_recall_at_k(self, user, k=10):
        logs = FoodLog.objects.filter(user=user).select_related("food").order_by("created_at", "id")
        if logs.count() < 2:
            return None

        split = int(logs.count() * 0.8)
        train_logs = logs[:split]
        test_logs = logs[split:]
        if not test_logs:
            return None

        train_foods = [log.food for log in train_logs]
        test_food_ids = {log.food_id for log in test_logs}

        recommendations = calculate_food_recommendations(train_foods, max_results=k)
        recommended_ids = [fid for fid, _ in recommendations]
        hits = len(set(recommended_ids) & test_food_ids)
        return hits / len(test_food_ids) if test_food_ids else 0

    def calculate_f1_score(self, precision, recall):
        if precision is None or recall is None:
            return None
        if precision + recall == 0:
            return 0
        return 2 * (precision * recall) / (precision + recall)

    def calculate_diversity(self, user, k=10):
        """Category diversity of recommendations."""
        logged_foods = list(Food.objects.filter(logs__user=user).distinct().select_related("category"))
        if not logged_foods:
            return None
        recommendations = calculate_food_recommendations(logged_foods, max_results=k)
        food_ids = [fid for fid, _ in recommendations]
        foods = Food.objects.filter(id__in=food_ids).select_related("category")
        categories = {f.category_id for f in foods}
        return len(categories) / k if k > 0 else 0

    def calculate_novelty(self, user):
        """Recommends items user hasn't interacted with."""
        logged_ids = set(FoodLog.objects.filter(user=user).values_list("food_id", flat=True))
        logged_foods = list(Food.objects.filter(id__in=logged_ids).select_related("category"))
        if not logged_foods:
            return None
        recommendations = calculate_food_recommendations(logged_foods, max_results=10)
        rec_ids = {fid for fid, _ in recommendations}
        novel = rec_ids - logged_ids
        return len(novel) / len(rec_ids) if rec_ids else 0

    def generate_full_report(self):
        from accounts.models import User
        users = User.objects.filter(food_logs__isnull=False).distinct()[:20]
        precisions, recalls, f1s, diversities, novelties = [], [], [], [], []

        for user in users:
            p = self.calculate_precision_at_k(user, k=10)
            r = self.calculate_recall_at_k(user, k=10)
            f = self.calculate_f1_score(p, r)
            d = self.calculate_diversity(user, k=10)
            n = self.calculate_novelty(user)
            if p is not None: precisions.append(p)
            if r is not None: recalls.append(r)
            if f is not None: f1s.append(f)
            if d is not None: diversities.append(d)
            if n is not None: novelties.append(n)

        def safe_avg(lst):
            return round(float(np.mean(lst)), 4) if lst else None

        return {
            "food_metrics": {
                "avg_precision_at_10": safe_avg(precisions),
                "avg_recall_at_10": safe_avg(recalls),
                "avg_f1_score": safe_avg(f1s),
                "avg_diversity": safe_avg(diversities),
                "avg_novelty": safe_avg(novelties),
                "users_evaluated": len(precisions),
            }
        }


class ExerciseRecommendationMetrics:
    def __init__(self):
        self.results = {}

    def calculate_precision_at_k(self, user, k=10):
        logs = ExerciseLog.objects.filter(user=user).select_related("exercise").order_by("created_at", "id")
        if logs.count() < 2:
            return None

        split = int(logs.count() * 0.8)
        train_logs = logs[:split]
        test_logs = logs[split:]
        if not test_logs:
            return None

        train_exercises = [log.exercise for log in train_logs]
        test_ex_ids = {log.exercise_id for log in test_logs}

        recommendations = calculate_exercise_recommendations(train_exercises, max_results=k)
        recommended_ids = [eid for eid, _ in recommendations]
        hits = len(set(recommended_ids) & test_ex_ids)
        return hits / k if k > 0 else 0

    def calculate_recall_at_k(self, user, k=10):
        logs = ExerciseLog.objects.filter(user=user).select_related("exercise").order_by("created_at", "id")
        if logs.count() < 2:
            return None

        split = int(logs.count() * 0.8)
        train_logs = logs[:split]
        test_logs = logs[split:]
        if not test_logs:
            return None

        train_exercises = [log.exercise for log in train_logs]
        test_ex_ids = {log.exercise_id for log in test_logs}

        recommendations = calculate_exercise_recommendations(train_exercises, max_results=k)
        recommended_ids = [eid for eid, _ in recommendations]
        hits = len(set(recommended_ids) & test_ex_ids)
        return hits / len(test_ex_ids) if test_ex_ids else 0

    def calculate_f1_score(self, precision, recall):
        if precision is None or recall is None:
            return None
        if precision + recall == 0:
            return 0
        return 2 * (precision * recall) / (precision + recall)

    def generate_full_report(self):
        from accounts.models import User
        users = User.objects.filter(exercise_logs__isnull=False).distinct()[:20]
        precisions, recalls, f1s = [], [], []

        for user in users:
            p = self.calculate_precision_at_k(user, k=10)
            r = self.calculate_recall_at_k(user, k=10)
            f = self.calculate_f1_score(p, r)
            if p is not None: precisions.append(p)
            if r is not None: recalls.append(r)
            if f is not None: f1s.append(f)

        def safe_avg(lst):
            return round(float(np.mean(lst)), 4) if lst else None

        return {
            "exercise_metrics": {
                "avg_precision_at_10": safe_avg(precisions),
                "avg_recall_at_10": safe_avg(recalls),
                "avg_f1_score": safe_avg(f1s),
                "users_evaluated": len(precisions),
            }
        }
