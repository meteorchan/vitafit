import os, random, django, json, time
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vitafit.settings_local")
django.setup()
from accounts.models import User
from health.models import Food, Exercise, FoodLog, ExerciseLog, FoodRating, ExerciseRating
from health.tasks import update_food_rating, update_exercise_rating

random.seed(42)
GOALS = ["weight_loss", "muscle_gain", "endurance", "flexibility", "energy", "stress_relief"]
LEVELS = ["beginner", "intermediate", "advanced"]
foods = list(Food.objects.all())
exs = list(Exercise.objects.all())

# akun demo & staf
if not User.objects.filter(email="tanisa@vitafit.id").exists():
    u = User(email="tanisa@vitafit.id", first_name="Tanisa", last_name="K", goal="weight_loss",
             dietary_preference="vegetarian", fitness_level="beginner", age=22, weight_kg=55, height_cm=160)
    u.set_password("VitaFit#2026"); u.save()
if not User.objects.filter(email="admin@vitafit.id").exists():
    a = User(email="admin@vitafit.id", first_name="Admin", last_name="VitaFit", is_staff=True, is_superuser=True)
    a.set_password("Admin#2026"); a.save()
if not User.objects.filter(email="baru@vitafit.id").exists():
    b = User(email="baru@vitafit.id", first_name="Pengguna", last_name="Baru", goal="muscle_gain", fitness_level="intermediate")
    b.set_password("VitaFit#2026"); b.save()

for i in range(1, 21):
    email = f"user{i:02d}@sim.vitafit.id"
    if User.objects.filter(email=email).exists():
        continue
    g = GOALS[(i - 1) % 6]; lv = LEVELS[(i - 1) % 3]
    u = User(email=email, first_name=f"Simulasi{i:02d}", goal=g, fitness_level=lv)
    u.set_password("Sim#2026pass"); u.save()
    fg = [f for f in foods if g in f.goal_tags] or foods
    eg = [e for e in exs if g in e.goal_tags] or exs
    for _ in range(10):
        f = random.choice(fg) if random.random() < 0.8 else random.choice(foods)
        FoodLog.objects.create(user=u, food=f, servings=random.choice([1, 1, 1.5, 2]))
        f.total_logged += 1; f.save(update_fields=["total_logged"])
    for _ in range(8):
        e = random.choice(eg) if random.random() < 0.8 else random.choice(exs)
        d = random.choice([15, 20, 30, 45])
        ExerciseLog.objects.create(user=u, exercise=e, duration_minutes=d,
                                   calories_burned=int(e.calories_burned * d / max(e.duration_minutes, 1)))
        e.total_logged += 1; e.total_duration += d; e.save(update_fields=["total_logged", "total_duration"])
    for f in random.sample(fg, min(3, len(fg))):
        FoodRating.objects.update_or_create(user=u, food=f, defaults={"rating": random.choice([3, 4, 4, 5, 5]),
                                            "review": random.choice(["Enak dan mengenyangkan", "Cocok untuk sarapan", "Rasanya pas", ""])})
        update_food_rating(f.id)
    for e in random.sample(eg, min(2, len(eg))):
        ExerciseRating.objects.update_or_create(user=u, exercise=e, defaults={"rating": random.choice([3, 4, 5]), "review": ""})
        update_exercise_rating(e.id)

# log untuk akun demo
t = User.objects.get(email="tanisa@vitafit.id")
if not FoodLog.objects.filter(user=t).exists():
    for name, s in [("Avocado Toast", 1), ("Buddha Bowl", 1), ("Berry Green Smoothie", 1.5), ("Lentil Soup", 1)]:
        f = Food.objects.get(name=name); FoodLog.objects.create(user=t, food=f, servings=s)
        f.total_logged += 1; f.save(update_fields=["total_logged"])
    for name, d in [("Morning Yoga Flow", 30), ("Swimming Laps", 20)]:
        e = Exercise.objects.get(name=name)
        ExerciseLog.objects.create(user=t, exercise=e, duration_minutes=d, calories_burned=int(e.calories_burned * d / e.duration_minutes))
        e.total_logged += 1; e.total_duration += d; e.save(update_fields=["total_logged", "total_duration"])
    f = Food.objects.get(name="Avocado Toast")
    FoodRating.objects.update_or_create(user=t, food=f, defaults={"rating": 5, "review": "Sarapan favorit, cepat dibuat."})
    update_food_rating(f.id)

from recommender.metrics import FoodRecommendationMetrics, ExerciseRecommendationMetrics
rep = {**FoodRecommendationMetrics().generate_full_report(), **ExerciseRecommendationMetrics().generate_full_report()}
print(json.dumps(rep, indent=2))

# metrik per pengguna (untuk tabel)
fm, em = FoodRecommendationMetrics(), ExerciseRecommendationMetrics()
rows = []
for u in User.objects.filter(email__endswith="sim.vitafit.id").order_by("email"):
    fp = fm.calculate_precision_at_k(u, 10); fr = fm.calculate_recall_at_k(u, 10)
    ep = em.calculate_precision_at_k(u, 10); er = em.calculate_recall_at_k(u, 10)
    rows.append([u.first_name, u.goal, u.fitness_level, fp, fr, fm.calculate_f1_score(fp, fr),
                 fm.calculate_diversity(u, 10), fm.calculate_novelty(u), ep, er, em.calculate_f1_score(ep, er)])
json.dump({"report": rep, "rows": rows}, open("/home/claude/ta/metrics.json", "w"), indent=1)
for r in rows: print(r)
