from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Food, Exercise, FoodLog, ExerciseLog, FoodRating


class HealthFeatureTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        call_command("train_recommender", verbosity=0)
        cls.user = User(email="uji@vitafit.id", first_name="Uji", goal="weight_loss")
        cls.user.set_password("RahasiaKuat#1")
        cls.user.save()

    def test_beranda_tampil(self):
        self.assertEqual(self.client.get(reverse("index")).status_code, 200)

    def test_cari_makanan_salmon(self):
        resp = self.client.get(reverse("food_catalog"), {"search": "Salmon"})
        names = [f.name for f in resp.context["page_obj"]]
        self.assertEqual(names, ["Grilled Salmon with Broccoli"])

    def test_filter_olahraga_beginner(self):
        resp = self.client.get(reverse("exercise_catalog"), {"level": "beginner"})
        self.assertTrue(all(e.level == "beginner" for e in resp.context["page_obj"]))

    def test_detail_makanan_dan_item_serupa(self):
        resp = self.client.get(reverse("food_detail", args=["avocado-toast"]))
        self.assertEqual(resp.status_code, 200)
        self.assertLessEqual(len(resp.context["similar_foods"]), 6)

    def test_detail_olahraga_tampil(self):
        resp = self.client.get(reverse("exercise_detail", args=["morning-yoga-flow"]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Stress Relief")

    def test_katalog_makanan_filter_meal_time(self):
        resp = self.client.get(reverse("food_catalog"), {"meal_time": "breakfast"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(all(f.meal_time == "breakfast" for f in resp.context["page_obj"]))

    def test_slug_tidak_ada_404(self):
        self.assertEqual(self.client.get(reverse("food_detail", args=["tidak-ada"])).status_code, 404)

    def test_log_makanan_tanpa_login_diarahkan(self):
        resp = self.client.post(reverse("log_food", args=["avocado-toast"]), {"servings": 1})
        self.assertIn("/sign-in/", resp["Location"])

    def test_log_makanan_berhasil(self):
        self.client.force_login(self.user)
        before = Food.objects.get(slug="avocado-toast").total_logged
        self.client.post(reverse("log_food", args=["avocado-toast"]), {"servings": 1.5})
        log = FoodLog.objects.get(user=self.user)
        self.assertEqual(log.total_calories, int(log.food.calories * 1.5))
        self.assertEqual(Food.objects.get(slug="avocado-toast").total_logged, before + 1)

    def test_log_olahraga_kalori_proporsional(self):
        self.client.force_login(self.user)
        ex = Exercise.objects.get(slug="morning-yoga-flow")
        self.client.post(reverse("log_exercise", args=[ex.slug]), {"duration_minutes": ex.duration_minutes * 2})
        log = ExerciseLog.objects.get(user=self.user)
        self.assertEqual(log.calories_burned, ex.calories_burned * 2)

    def test_rating_disimpan_dan_agregasi(self):
        self.client.force_login(self.user)
        self.client.post(reverse("rate_food", args=["avocado-toast"]), {"rating": 4, "review": "Enak"})
        self.client.post(reverse("rate_food", args=["avocado-toast"]), {"rating": 5, "review": "Makin enak"})
        self.assertEqual(FoodRating.objects.filter(user=self.user).count(), 1)  # update_or_create
        self.assertEqual(Food.objects.get(slug="avocado-toast").total_rating, 5.0)

    def test_rating_tetap_tersimpan_saat_broker_mati(self):
        from unittest import mock
        self.client.force_login(self.user)
        with mock.patch("health.tasks.update_food_rating.delay", side_effect=ModuleNotFoundError("packaging")):
            resp = self.client.post(reverse("rate_food", args=["avocado-toast"]), {"rating": 3})
        self.assertEqual(resp.status_code, 302)                       # bukan 500
        self.assertEqual(Food.objects.get(slug="avocado-toast").total_rating, 3.0)

    def test_dependensi_transport_redis_terpasang(self):
        import kombu.transport.redis  # noqa: F401  (gagal jika paket 'packaging' tidak ada)

    def test_rating_di_luar_rentang_diabaikan(self):
        self.client.force_login(self.user)
        self.client.post(reverse("rate_food", args=["avocado-toast"]), {"rating": 9})
        self.assertFalse(FoodRating.objects.filter(user=self.user).exists())

    def test_my_activity_statistik(self):
        self.client.force_login(self.user)
        self.client.post(reverse("log_food", args=["avocado-toast"]), {"servings": 1})
        resp = self.client.get(reverse("my_activity"))
        food = Food.objects.get(slug="avocado-toast")
        self.assertEqual(resp.context["total_calories_consumed"], food.calories)

    # ---------- validasi input ----------
    def test_log_serving_negatif_ditolak(self):
        self.client.force_login(self.user)
        self.client.post(reverse("log_food", args=["avocado-toast"]), {"servings": -5})
        self.assertFalse(FoodLog.objects.filter(user=self.user).exists())

    def test_log_serving_bukan_angka_tidak_error(self):
        self.client.force_login(self.user)
        for nilai in ["abc", "nan", "inf", ""]:
            resp = self.client.post(reverse("log_food", args=["avocado-toast"]), {"servings": nilai})
            self.assertEqual(resp.status_code, 302)
        self.assertFalse(FoodLog.objects.filter(user=self.user).exists())

    def test_log_durasi_di_luar_rentang_ditolak(self):
        self.client.force_login(self.user)
        for nilai in [0, -10, 601, "abc"]:
            self.client.post(reverse("log_exercise", args=["morning-yoga-flow"]), {"duration_minutes": nilai})
        self.assertFalse(ExerciseLog.objects.filter(user=self.user).exists())

    def test_rating_bukan_angka_tidak_error(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse("rate_food", args=["avocado-toast"]), {"rating": "x"})
        self.assertEqual(resp.status_code, 302)
        resp = self.client.post(reverse("rate_exercise", args=["morning-yoga-flow"]), {"rating": "x"})
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(FoodRating.objects.filter(user=self.user).exists())

    def test_katalog_kategori_tidak_valid_tidak_error(self):
        self.assertEqual(self.client.get(reverse("food_catalog"), {"category": "abc"}).status_code, 200)
        self.assertEqual(self.client.get(reverse("exercise_catalog"), {"category": "1 OR 1=1"}).status_code, 200)

    def test_log_harus_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("log_food", args=["avocado-toast"])).status_code, 405)

    def test_my_activity_hanya_data_sendiri(self):
        lain = User(email="lain@vitafit.id"); lain.set_password("RahasiaKuat#1"); lain.save()
        FoodLog.objects.create(user=lain, food=Food.objects.get(slug="buddha-bowl"))
        self.client.force_login(self.user)
        resp = self.client.get(reverse("my_activity"))
        self.assertEqual(resp.context["total_calories_consumed"], 0)


class TemplateFilterTest(TestCase):
    def test_filter_nilai_normal_dan_tidak_valid(self):
        from health.templatetags import health_filters as hf
        self.assertEqual(hf.to_int("7"), 7)
        self.assertEqual(hf.to_int("abc"), 0)
        self.assertEqual(hf.macro_percent(25, 100), 25)
        self.assertEqual(hf.macro_percent(5, 0), 0)
        self.assertEqual(list(hf.star_range(3)), [1, 2, 3, 4, 5])
        self.assertEqual(hf.split_tags("vegan, dairy_free"), ["vegan", "dairy_free"])
        self.assertEqual(hf.split_tags(""), [])
        self.assertEqual(hf.calorie_bar_width(400), 50)
        self.assertEqual(hf.calorie_bar_width(5000), 100)
        self.assertEqual(hf.calorie_bar_width("x"), 0)
        self.assertEqual(hf.humanize_tag("stress_relief"), "Stress Relief")


class DatasetImportTest(TestCase):
    """Impor katalog dari dataset publik (resep Indonesia, free-exercise-db)."""

    @classmethod
    def setUpTestData(cls):
        from io import StringIO
        from django.core.management import call_command
        call_command("import_foods", replace=True, stdout=StringIO())
        call_command("import_exercises", replace=True, stdout=StringIO())

    def test_jumlah_dan_pembersihan_resep(self):
        from health.management.commands.import_foods import clean, load, clean_title
        from django.conf import settings
        raw = load(settings.BASE_DIR / "data" / "resep-indonesia" / "data_updated_sampai_1400.json.gz")
        recs, why = clean(raw)
        self.assertEqual(len(raw), 1400)
        self.assertEqual(Food.objects.count(), len(recs))
        self.assertEqual(sum(why.values()) + len(recs), 1400)
        self.assertEqual(clean_title("824. Telur Rebus | ala aku ???"), "Telur Rebus")
        self.assertTrue(all(50 <= f.calories <= 1500 for f in Food.objects.all()))
        self.assertTrue(all(f.fiber_g is None for f in Food.objects.all()))     # serat tidak ada di dataset

    def test_tag_vegetarian_tidak_mengandung_bahan_hewani(self):
        from health.management.commands.import_foods import ANIMAL, _has
        veg = Food.objects.filter(diet_tags__contains="vegetarian")
        self.assertGreater(veg.count(), 10)
        for f in veg:
            self.assertFalse(_has((f.name + " " + f.ingredients).lower(), ANIMAL), f.name)
        for f in Food.objects.filter(diet_tags__contains="vegan"):
            self.assertIn("vegetarian", f.diet_tag_list)
            self.assertNotRegex(f.ingredients, r"(?<![a-z])(telur|telor|susu|keju|madu)(?![a-z])")

    def test_aturan_low_carb_dan_goal(self):
        for f in Food.objects.all():
            share = f.carbs_g * 4 / f.calories
            if "low_carb" in f.diet_tag_list:
                self.assertLessEqual(share, 0.27)
            if "muscle_gain" in f.goal_tags:
                self.assertGreaterEqual(f.protein_g, 19.95)

    def test_pemetaan_olahraga(self):
        from health.models import Exercise
        self.assertEqual(Exercise.objects.count(), 876)
        self.assertEqual(Exercise.objects.filter(level="advanced").count(), 57)   # expert -> advanced
        e = Exercise.objects.get(name="Cat Stretch")
        self.assertEqual((e.level, e.duration_minutes, e.calories_burned), ("beginner", 10, 27))  # 2,3 MET x 70 kg x 10/60
        self.assertIn("flexibility", e.goal_tags)
        self.assertEqual(Exercise.objects.filter(goal_tags="").count(), 0)

    def test_katalog_menyembunyikan_filter_waktu_makan_kosong(self):
        resp = self.client.get(reverse("food_catalog"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["meal_times"], [])
        self.assertNotContains(resp, "<h5>Meal Time</h5>", html=False)
