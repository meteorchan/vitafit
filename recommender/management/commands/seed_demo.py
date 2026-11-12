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
            def pick(model, *names):          # katalog dataset nyata, atau katalog contoh (seed_data) untuk pengujian
                for n in names:
                    obj = model.objects.filter(name=n).first()
                    if obj:
                        return obj
                raise model.DoesNotExist(f"tidak ada item: {names}")
            t = datetime(2026, 11, 1, 7, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
            foods = [(pick(Food, "Tahu tempe balado (masakan sederhana)", "Avocado Toast"), 1),
                     (pick(Food, "Pepes Tahu Daun Kunyit", "Buddha Bowl"), 1),
                     (pick(Food, "Sayur Asem", "Berry Green Smoothie"), 1.5),
                     (pick(Food, "Nasi Kuning (Rice Cooker)", "Lentil Soup"), 1)]
            for food, s in foods:
                log = FoodLog.objects.create(user=rina, food=food, servings=s)
                FoodLog.objects.filter(id=log.id).update(logged_at=t, created_at=t); t += timedelta(hours=5)
            for e, d in [(pick(Exercise, "Cat Stretch", "Morning Yoga Flow"), 30),
                         (pick(Exercise, "Walking, Treadmill", "Swimming Laps"), 20)]:
                log = ExerciseLog.objects.create(user=rina, exercise=e, duration_minutes=d,
                                                 calories_burned=int(e.calories_burned * d / e.duration_minutes))
                ExerciseLog.objects.filter(id=log.id).update(logged_at=t, created_at=t); t += timedelta(hours=5)
            FoodRating.objects.create(user=rina, food=foods[0][0], rating=5, review="Favorit, cepat dibuat.")
        mk("baru@vitafit.id", first_name="Pengguna", last_name="Baru", goal="muscle_gain", fitness_level="intermediate")
        mk("vegan@vitafit.id", first_name="Vina", last_name="Vegan", goal="muscle_gain",
           dietary_preference="vegan", fitness_level="beginner")
        mk("admin@vitafit.id", first_name="Admin", last_name="VitaFit", is_staff=True, is_superuser=True)
        self.stdout.write(self.style.SUCCESS("Akun demo siap."))
