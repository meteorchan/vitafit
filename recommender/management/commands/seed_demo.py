"""
Akun demo untuk tangkapan layar (BUKAN bagian dari kohort evaluasi):
  rina@vitafit.id  - vegetarian, beginner, goal weight_loss, punya riwayat log
  baru@vitafit.id  - tanpa riwayat (cold-start), goal muscle_gain, intermediate
  vegan@vitafit.id - tanpa riwayat, vegan, beginner (uji filter diet)
  admin@vitafit.id - staf/superuser
Password dibaca dari argumen agar tidak tertulis di kode.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Buat akun demo dan staf"

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True)
        parser.add_argument("--admin-password", required=True)

    def handle(self, *args, **o):
        from accounts.models import User
        from health.models import Food, Exercise, FoodLog, ExerciseLog, FoodRating

        def mk(email, **kw):
            u, new = User.objects.get_or_create(email=email, defaults=kw)
            if new:
                u.set_password(o["admin_password"] if kw.get("is_staff") else o["password"])
                u.save()
            return u, new

        rina, new = mk("rina@vitafit.id", first_name="Rina", last_name="Putri", goal="weight_loss",
                       dietary_preference="vegetarian", fitness_level="beginner", age=22, weight_kg=55, height_cm=160)
        if new:
            t = datetime(2026, 11, 1, 7, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
            for name, s in [("Avocado Toast", 1), ("Buddha Bowl", 1), ("Berry Green Smoothie", 1.5), ("Lentil Soup", 1)]:
                log = FoodLog.objects.create(user=rina, food=Food.objects.get(name=name), servings=s)
                FoodLog.objects.filter(id=log.id).update(logged_at=t, created_at=t); t += timedelta(hours=5)
            for name, d in [("Morning Yoga Flow", 30), ("Swimming Laps", 20)]:
                e = Exercise.objects.get(name=name)
                log = ExerciseLog.objects.create(user=rina, exercise=e, duration_minutes=d,
                                                 calories_burned=int(e.calories_burned * d / e.duration_minutes))
                ExerciseLog.objects.filter(id=log.id).update(logged_at=t, created_at=t); t += timedelta(hours=5)
            FoodRating.objects.create(user=rina, food=Food.objects.get(name="Avocado Toast"), rating=5,
                                      review="Sarapan favorit, cepat dibuat.")
        mk("baru@vitafit.id", first_name="Pengguna", last_name="Baru", goal="muscle_gain", fitness_level="intermediate")
        mk("vegan@vitafit.id", first_name="Vina", last_name="Vegan", goal="muscle_gain",
           dietary_preference="vegan", fitness_level="beginner")
        mk("admin@vitafit.id", first_name="Admin", last_name="VitaFit", is_staff=True, is_superuser=True)
        self.stdout.write(self.style.SUCCESS("Akun demo siap."))
