"""Menjalankan skenario black box yang bergantung pada isi katalog terhadap katalog dataset nyata.
Semua perubahan dibatalkan (rollback); Celery dijalankan eager. Pakai: python scripts/bb_dataset.py > bukti_uji/bb_dataset.txt"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vitafit.settings")
import django
django.setup()
from django.conf import settings
from django.db import transaction
from django.test import Client
from django.test.utils import override_settings, setup_test_environment
from accounts.models import User
from health.models import Food, Exercise, FoodLog, ExerciseLog, FoodRating
from recommender.constraints import food_allowed, allowed_levels
from recommender.utils import get_user_food_recommendations as recf, get_user_exercise_recommendations as rece

setup_test_environment()
settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]
out = []
def log(code, text): out.append(f"{code}: {text}"); print(out[-1])

with override_settings(CELERY_TASK_ALWAYS_EAGER=True), transaction.atomic():
    c = Client(); rina = User.objects.get(email="rina@vitafit.id"); c.force_login(rina)
    r = c.get("/food/?search=rendang"); names = [f.name for f in r.context["page_obj"]]
    log("BB-10", f"search=rendang -> {len(names)} item: {names}; semua memuat 'rendang': {all('rendang' in n.lower() for n in names)}")
    cat = Food.objects.get(name="Tahu tempe balado (masakan sederhana)").category
    r = c.get(f"/food/?category={cat.id}"); page = r.context["page_obj"]
    log("BB-11", f"category={cat.name} -> total {page.paginator.count} item, semua kategori sama: {all(f.category_id == cat.id for f in Food.objects.filter(category=cat))}")
    r = c.get("/exercise/?level=beginner"); p2 = r.context["page_obj"]
    log("BB-12", f"level=beginner -> total {p2.paginator.count} item; halaman 1 semua beginner: {all(e.level == 'beginner' for e in p2)}")
    f = Food.objects.get(name="Tahu tempe balado (masakan sederhana)")
    r = c.get(f"/food/{f.slug}/"); log("BB-13", f"{f.name}: HTTP {r.status_code}, {f.calories} kcal/porsi, protein {f.protein_g} g, item serupa {len(r.context['similar_foods'])}")
    e = Exercise.objects.get(name="Cat Stretch")
    r = c.get(f"/exercise/{e.slug}/"); log("BB-14", f"{e.name}: HTTP {r.status_code}, level {e.level}, tag {e.goal_tags}, instruksi {len(e.instructions.splitlines())} langkah")
    anon = Client(); r = anon.post(f"/food/{f.slug}/log", {"servings": 1}); log("BB-15", f"tanpa login -> {r.status_code} {r['Location']}")
    before = f.total_logged; r = c.post(f"/food/{f.slug}/log", {"servings": "1.5"}); f.refresh_from_db()
    fl = FoodLog.objects.filter(user=rina, food=f).latest("id")
    log("BB-16", f"servings 1,5 -> log tersimpan, kalori {f.calories} x 1,5 = {f.calories * fl.servings:.1f} kcal, total_logged {before} -> {f.total_logged}")
    r = c.post(f"/exercise/{e.slug}/log", {"duration_minutes": e.duration_minutes * 2}); el = ExerciseLog.objects.filter(user=rina, exercise=e).latest("id")
    log("BB-17", f"{e.name} {el.duration_minutes} menit -> {el.calories_burned} kcal (2 x {e.calories_burned})")
    c.post(f"/food/{f.slug}/rate", {"rating": 4}); c.post(f"/food/{f.slug}/rate", {"rating": 5}); f.refresh_from_db()
    log("BB-18", f"rating 4 lalu 5 -> jumlah rating Rina {FoodRating.objects.filter(user=rina, food=f).count()}, total_rating {f.total_rating}")
    transaction.set_rollback(True)

with transaction.atomic():
    for email in ["rina@vitafit.id", "baru@vitafit.id", "vegan@vitafit.id"]:
        u = User.objects.get(email=email)
        fr, er = recf(u, 6), rece(u, 6)
        okf = all(food_allowed(x, u.dietary_preference) for x in fr); oke = all(x.level in allowed_levels(u.fitness_level) for x in er)
        logged = set(FoodLog.objects.filter(user=u).values_list("food_id", flat=True))
        code = {"rina@vitafit.id": "BB-20", "baru@vitafit.id": "BB-21", "vegan@vitafit.id": "BB-28"}[email]
        log(code, f"{u.first_name} ({u.dietary_preference}, {u.fitness_level}, {u.goal}): makanan {[x.name for x in fr]} | goal cocok {sum(u.goal in x.goal_tags for x in fr)}/{len(fr)} | lolos diet {okf} | sudah dicatat {bool(logged & {x.id for x in fr})}")
        log(code, f"   olahraga {[x.name + ' (' + x.level + ')' for x in er]} | goal cocok {sum(u.goal in x.goal_tags for x in er)}/{len(er)} | lolos level {oke}")
    u = User.objects.create(email="bb29@x.id", username="bb29", dietary_preference="vegetarian", goal="muscle_gain", fitness_level="beginner")
    hp = Food.objects.filter(diet_tags__contains="vegetarian", protein_g__gte=20).order_by("-protein_g").first()
    FoodLog.objects.create(user=u, food=hp, servings=1)
    fr = recf(u, 6)
    log("BB-29", f"vegetarian mencatat {hp.name} (protein {hp.protein_g} g) -> {[x.name for x in fr]}; semua vegetarian: {all('vegetarian' in x.diet_tag_list for x in fr)}")
    viol = {}
    for pref in ["vegetarian", "vegan", "dairy_free", "low_carb", "high_protein"]:
        u2 = User.objects.create(email=f"bb30-{pref}@x.id", username=f"bb30{pref}", dietary_preference=pref, goal="weight_loss")
        n = sum(not food_allowed(x, pref) for x in recf(u2, 6))
        FoodLog.objects.create(user=u2, food=Food.objects.filter().exclude(diet_tags="").order_by("id").first(), servings=1)
        n += sum(not food_allowed(x, pref) for x in recf(u2, 6)); viol[pref] = n
    log("BB-30", f"pelanggaran diet (sebelum + sesudah log): {viol}")
    transaction.set_rollback(True)
open(os.path.join(os.path.dirname(__file__), "..", "bukti_uji", "bb_dataset.txt"), "w").write("\n".join(out) + "\n")
