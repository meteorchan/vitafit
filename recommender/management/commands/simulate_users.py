"""
Generator data pengguna simulasi untuk evaluasi offline.

    python manage.py simulate_users --seed 42 --users 20 --food-logs 10 --exercise-logs 8 --reset

Aturan pembangkitan (lihat Bab III laporan):
- Akun simXX@sim.vitafit.id. Goal bergiliran dari 6 goal, level bergiliran beginner/intermediate/advanced,
  preferensi diet mengikuti DIET_PATTERN (10 none, 4 vegetarian, 2 vegan, 2 dairy_free, 2 low_carb).
- Setiap log memilih item yang LOLOS filter diet (makanan) atau level (olahraga) pengguna:
  peluang 0,8 dari item yang goal_tags-nya memuat goal pengguna, 0,2 dari semua item yang lolos filter.
  Item boleh terpilih berulang (meniru makanan/olahraga yang dilakukan lagi).
- Waktu log dibuat berurutan, satu log per hari mulai 1 Oktober 2026 pukul 07.00, agar split berbasis waktu jelas.
- Data ini adalah data SIMULASI untuk uji teknis, bukan preferensi pengguna nyata.
"""
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.db import transaction

GOALS = ["weight_loss", "muscle_gain", "endurance", "flexibility", "energy", "stress_relief"]
LEVELS = ["beginner", "intermediate", "advanced"]
DIET_PATTERN = ["none", "vegetarian", "none", "vegan", "none", "dairy_free", "none", "low_carb", "none", "vegetarian"] * 2
EMAIL_SUFFIX = "@sim.vitafit.id"
START = datetime(2026, 10, 1, 7, 0, tzinfo=ZoneInfo("Asia/Jakarta"))


def _has_tag(item, tag):
    return tag in {t.strip() for t in (item.goal_tags or "").split(",")}


class Command(BaseCommand):
    help = "Bangkitkan pengguna simulasi dan log aktivitas (deterministik dengan --seed)."

    def add_arguments(self, parser):
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--users", type=int, default=20)
        parser.add_argument("--food-logs", type=int, default=10)
        parser.add_argument("--exercise-logs", type=int, default=8)
        parser.add_argument("--goal-prob", type=float, default=0.8)
        parser.add_argument("--reset", action="store_true", help="hapus pengguna simulasi lama terlebih dahulu")

    @transaction.atomic
    def handle(self, *args, **o):
        from accounts.models import User
        from health.models import Food, Exercise, FoodLog, ExerciseLog
        from recommender.constraints import food_allowed, allowed_levels

        rng = random.Random(o["seed"])
        if o["reset"]:
            User.objects.filter(email__endswith=EMAIL_SUFFIX).delete()

        foods = list(Food.objects.order_by("id"))
        exercises = list(Exercise.objects.order_by("id"))
        created = 0
        for i in range(1, o["users"] + 1):
            email = f"sim{i:02d}{EMAIL_SUFFIX}"
            if User.objects.filter(email=email).exists():
                continue
            goal, level = GOALS[(i - 1) % 6], LEVELS[(i - 1) % 3]
            diet = DIET_PATTERN[(i - 1) % len(DIET_PATTERN)]
            u = User(email=email, first_name=f"Sim{i:02d}", goal=goal, fitness_level=level, dietary_preference=diet)
            u.set_password(f"sim-{o['seed']}-{i}")
            u.save()

            ok_food = [f for f in foods if food_allowed(f, diet)]
            ok_ex = [e for e in exercises if e.level in allowed_levels(level)]
            goal_food = [f for f in ok_food if _has_tag(f, goal)] or ok_food
            goal_ex = [e for e in ok_ex if _has_tag(e, goal)] or ok_ex

            t = START
            for _ in range(o["food_logs"]):
                f = rng.choice(goal_food) if rng.random() < o["goal_prob"] else rng.choice(ok_food)
                log = FoodLog.objects.create(user=u, food=f, servings=rng.choice([1, 1, 1, 1.5, 2]))
                FoodLog.objects.filter(id=log.id).update(logged_at=t, created_at=t)
                t += timedelta(days=1)
            t = START + timedelta(hours=10)
            for _ in range(o["exercise_logs"]):
                e = rng.choice(goal_ex) if rng.random() < o["goal_prob"] else rng.choice(ok_ex)
                d = rng.choice([15, 20, 30, 45])
                log = ExerciseLog.objects.create(user=u, exercise=e, duration_minutes=d,
                                                 calories_burned=int(e.calories_burned * d / max(e.duration_minutes, 1)))
                ExerciseLog.objects.filter(id=log.id).update(logged_at=t, created_at=t)
                t += timedelta(days=1)
            created += 1

        # sinkronkan statistik total_logged dengan isi tabel log
        from django.db.models import Count, Sum
        for f in foods:
            f.total_logged = FoodLog.objects.filter(food=f).count()
            f.save(update_fields=["total_logged"])
        for e in exercises:
            agg = ExerciseLog.objects.filter(exercise=e).aggregate(n=Count("id"), d=Sum("duration_minutes"))
            e.total_logged, e.total_duration = agg["n"], agg["d"] or 0
            e.save(update_fields=["total_logged", "total_duration"])
        self.stdout.write(self.style.SUCCESS(f"{created} pengguna simulasi dibuat (seed={o['seed']})."))
