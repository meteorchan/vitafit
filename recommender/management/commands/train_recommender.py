"""
Train (or retrain) the TF-IDF recommendation models for foods and exercises.
Usage: python manage.py train_recommender
"""
import os
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = "Train TF-IDF recommendation models for food and exercise"

    def handle(self, *args, **options):
        import joblib
        from health.models import Food, Exercise
        from recommender.recommendation import (
            get_food_combined_feature,
            get_exercise_combined_feature,
            _calculate_tfidf,
            PICKLE_DIR,
            FOOD_TFIDF_PATH, FOOD_VECTORIZER_PATH, FOOD_IDS_PATH,
            EX_TFIDF_PATH, EX_VECTORIZER_PATH, EX_IDS_PATH,
        )

        os.makedirs(PICKLE_DIR, exist_ok=True)

        # ── Food model ────────────────────────────────────────────────────────
        self.stdout.write("Training food recommender...")
        foods = Food.objects.select_related("category").order_by("id").all()
        food_count = foods.count()
        if food_count == 0:
            self.stdout.write(self.style.WARNING("  No foods found. Run: python manage.py seed_data"))
        else:
            food_ids, features = [], []
            for f in foods:
                food_ids.append(f.id)
                features.append(get_food_combined_feature(f))

            matrix, vectorizer = _calculate_tfidf(features)
            joblib.dump(matrix, FOOD_TFIDF_PATH)
            joblib.dump(vectorizer, FOOD_VECTORIZER_PATH)
            joblib.dump(food_ids, FOOD_IDS_PATH)
            self.stdout.write(self.style.SUCCESS(f"  Food model trained on {food_count} items."))

        # ── Exercise model ────────────────────────────────────────────────────
        self.stdout.write("Training exercise recommender...")
        exercises = Exercise.objects.select_related("category").order_by("id").all()
        ex_count = exercises.count()
        if ex_count == 0:
            self.stdout.write(self.style.WARNING("  No exercises found. Run: python manage.py seed_data"))
        else:
            ex_ids, features = [], []
            for e in exercises:
                ex_ids.append(e.id)
                features.append(get_exercise_combined_feature(e))

            matrix, vectorizer = _calculate_tfidf(features)
            joblib.dump(matrix, EX_TFIDF_PATH)
            joblib.dump(vectorizer, EX_VECTORIZER_PATH)
            joblib.dump(ex_ids, EX_IDS_PATH)
            self.stdout.write(self.style.SUCCESS(f"  Exercise model trained on {ex_count} items."))

        self.stdout.write(self.style.SUCCESS("Recommender training complete!"))
