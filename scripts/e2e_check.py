"""
Uji end-to-end lewat HTTP terhadap server yang sedang berjalan (granian/runserver) dengan
PostgreSQL + Redis + Celery worker sungguhan. Dipanggil oleh scripts/integration_test.sh.

Alur: login -> kirim rating lewat form (POST + CSRF) -> task Celery dikirim ke Redis -> worker menghitung
Avg(rating) -> kolom total_rating di PostgreSQL berubah. Skrip mencetak kondisi sebelum/sesudah.
"""
import os
import re
import sys
import time

import django
import requests

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ["E2E_EMAIL"], os.environ["E2E_PASSWORD"]
SLUG = os.environ.get("E2E_FOOD", "resep-1345-sayur-asem")
RATING = int(os.environ.get("E2E_RATING", "4"))

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vitafit.settings")
django.setup()
from health.models import Food, FoodRating  # noqa: E402


def csrf(session, url):
    r = session.get(url, timeout=10)
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)
    return m.group(1) if m else session.cookies.get("csrftoken")


s = requests.Session()
token = csrf(s, f"{BASE}/sign-in/")
r = s.post(f"{BASE}/sign-in/", data={"csrfmiddlewaretoken": token, "email": EMAIL, "password": PASSWORD},
           headers={"Referer": f"{BASE}/sign-in/"}, allow_redirects=False, timeout=10)
print(f"[1] login -> HTTP {r.status_code} Location={r.headers.get('Location')}")
assert r.status_code == 302, "login gagal"

food = Food.objects.get(slug=SLUG)
before = food.total_rating
n_ratings_before = FoodRating.objects.filter(food=food).count()
print(f"[2] SEBELUM: {food.name} total_rating={before} jumlah_rating={n_ratings_before}")

token = csrf(s, f"{BASE}/food/{SLUG}/")
t0 = time.perf_counter()
r = s.post(f"{BASE}/food/{SLUG}/rate", data={"csrfmiddlewaretoken": token, "rating": RATING, "review": "uji e2e"},
           headers={"Referer": f"{BASE}/food/{SLUG}/"}, allow_redirects=False, timeout=10)
t_resp = (time.perf_counter() - t0) * 1000
print(f"[3] POST rating={RATING} -> HTTP {r.status_code} dalam {t_resp:.1f} ms (respons tidak menunggu worker)")

deadline = time.time() + 30
expected = None
while time.time() < deadline:
    from django.db.models import Avg
    expected = round(FoodRating.objects.filter(food=food).aggregate(a=Avg("rating"))["a"] or 0, 2)
    food.refresh_from_db()
    if food.total_rating == expected and FoodRating.objects.filter(food=food).count() >= n_ratings_before:
        break
    time.sleep(0.2)
t_done = (time.perf_counter() - t0) * 1000
print(f"[4] SESUDAH: total_rating={food.total_rating} (Avg di DB={expected}) jumlah_rating="
      f"{FoodRating.objects.filter(food=food).count()} | diperbarui worker dalam ±{t_done:.0f} ms sejak POST")
ok = food.total_rating == expected
print("HASIL E2E:", "LULUS" if ok else "GAGAL")
sys.exit(0 if ok else 1)
