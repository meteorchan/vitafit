"""
Train (or retrain) the TF-IDF recommendation models for foods and exercises.
Usage: python manage.py train_recommender
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Train TF-IDF recommendation models for food and exercise"

    def handle(self, *args, **options):
        from recommender.recommendation import train_all, food_weights, exercise_weights

        n_food, n_ex = train_all()
        if n_food == 0 or n_ex == 0:
            self.stdout.write(self.style.WARNING("Katalog kosong. Jalankan: python manage.py import_foods --replace dan import_exercises --replace"))
        self.stdout.write(f"Bobot makanan : {food_weights()}")
        self.stdout.write(f"Bobot olahraga: {exercise_weights()}")
        self.stdout.write(self.style.SUCCESS(f"Model dilatih: {n_food} makanan, {n_ex} olahraga."))
