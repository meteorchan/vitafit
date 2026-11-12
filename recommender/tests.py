import json
import os
import tempfile
from datetime import datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from health.models import Food, FoodCategory, Exercise, FoodLog, ExerciseLog
from . import recommendation as rec
from .constraints import food_allowed, allowed_levels, allowed_food_ids, HIGH_PROTEIN_MIN_G
from .evaluation import (Case, _score, _random_expected, build_cases, popularity_from_train,
                         recommend_popular, evaluate, split_logs)
from .recommendation import (get_food_combined_feature, calculate_food_recommendations,
                             calculate_exercise_recommendations, get_similar_foods, get_similar_exercises)
from .utils import get_user_food_recommendations, get_user_exercise_recommendations

T0 = datetime(2026, 10, 1, 7, 0, tzinfo=ZoneInfo("Asia/Jakarta"))


def make_user(email, **kw):
    u = User(email=email, **kw)
    u.set_password("RahasiaKuat#1")
    u.save()
    return u


def log_food(user, slug, i):
    log = FoodLog.objects.create(user=user, food=Food.objects.get(slug=slug))
    FoodLog.objects.filter(id=log.id).update(logged_at=T0 + timedelta(days=i))


def log_ex(user, slug, i):
    e = Exercise.objects.get(slug=slug)
    log = ExerciseLog.objects.create(user=user, exercise=e, duration_minutes=e.duration_minutes,
                                     calories_burned=e.calories_burned)
    ExerciseLog.objects.filter(id=log.id).update(logged_at=T0 + timedelta(days=i))


class BaseRecommenderTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        call_command("train_recommender", stdout=StringIO())

    def setUp(self):
        rec.clear_model_cache()


# ─────────────────────────── algoritma CBF ───────────────────────────
class AlgoritmaTest(BaseRecommenderTest):
    def test_pembobotan_combined_feature(self):
        food = Food.objects.select_related("category").get(slug="avocado-toast")
        teks = get_food_combined_feature(food)
        self.assertEqual(teks.count(food.category.name), 3)
        self.assertEqual(teks.count(food.description), 2)

    def test_bobot_dapat_dikonfigurasi(self):
        food = Food.objects.select_related("category").get(slug="avocado-toast")
        teks = get_food_combined_feature(food, {**rec.DEFAULT_FOOD_WEIGHTS, "goal_tags": 3})
        self.assertEqual(teks.count(food.goal_tags), 3)

    def test_rekomendasi_tidak_memuat_item_yang_sudah_dilog_dan_terurut(self):
        logged = list(Food.objects.select_related("category").filter(slug__in=["avocado-toast", "buddha-bowl"]))
        hasil = calculate_food_recommendations(logged, max_results=6)
        ids = [i for i, _ in hasil]
        self.assertEqual(len(hasil), 6)
        self.assertFalse({f.id for f in logged} & set(ids))
        self.assertEqual([s for _, s in hasil], sorted([s for _, s in hasil], reverse=True))

    def test_allowed_ids_membatasi_hasil(self):
        logged = list(Food.objects.select_related("category").filter(slug="avocado-toast"))
        izin = set(Food.objects.filter(slug__in=["chia-pudding", "lentil-soup"]).values_list("id", flat=True))
        hasil = calculate_food_recommendations(logged, max_results=6, allowed_ids=izin)
        self.assertEqual({i for i, _ in hasil}, izin)

    def test_input_kosong_menghasilkan_list_kosong(self):
        self.assertEqual(calculate_food_recommendations([]), [])
        self.assertEqual(calculate_exercise_recommendations([]), [])

    def test_item_serupa_makanan_dan_olahraga(self):
        for item, fn in ((Food.objects.get(slug="buddha-bowl"), get_similar_foods),
                         (Exercise.objects.get(slug="interval-running"), get_similar_exercises)):
            sim = fn(item, max_results=6)
            self.assertLessEqual(len(sim), 6)
            self.assertNotIn(item.id, [i for i, _ in sim])
            self.assertTrue(all(s >= rec.SIMILAR_MIN_THRESHOLD for _, s in sim))
            self.assertEqual([s for _, s in sim], sorted([s for _, s in sim], reverse=True))

    def test_item_serupa_id_tidak_ada(self):
        self.assertEqual(rec._similar_items(999999, rec.get_food_tfidf_matrix(), 0.2, 6), [])


# ─────────────────────────── model hilang / stale ───────────────────────────
class ModelStaleTest(BaseRecommenderTest):
    def test_pickle_hilang_dilatih_otomatis(self):
        os.remove(rec.FOOD_TFIDF_PATH)
        rec.clear_model_cache()
        matrix, _v, ids = rec.get_food_tfidf_matrix()
        self.assertEqual(matrix.shape[0], Food.objects.count())
        self.assertTrue(os.path.exists(rec.FOOD_TFIDF_PATH))

    def test_item_baru_membuat_model_stale_lalu_dilatih_ulang(self):
        rec.get_food_tfidf_matrix()
        baru = Food.objects.create(name="Tempe Bakar", slug="tempe-bakar", category=FoodCategory.objects.first(),
                                   description="Grilled tempeh with sweet soy sauce", ingredients="tempeh, soy sauce",
                                   meal_time="lunch", calories=200, protein_g=19, diet_tags="vegan,vegetarian",
                                   goal_tags="muscle_gain")
        _m, _v, ids = rec.get_food_tfidf_matrix()
        self.assertIn(baru.id, ids)
        self.assertLessEqual(len(get_similar_foods(baru)), 6)   # sebelumnya: selalu kosong sampai train ulang

    def test_perubahan_isi_item_terdeteksi(self):
        sig_lama = rec.catalog_signature(Food)
        f = Food.objects.get(slug="lentil-soup")
        f.description = "Red lentil soup with turmeric and spinach"
        f.save()
        self.assertNotEqual(sig_lama, rec.catalog_signature(Food))

    def test_command_train_recommender(self):
        out = StringIO()
        call_command("train_recommender", stdout=out)
        self.assertIn("12 makanan, 10 olahraga", out.getvalue())


# ─────────────────────────── filter diet & level ───────────────────────────
class FilterDietLevelTest(BaseRecommenderTest):
    def test_aturan_diet_per_item(self):
        salmon = Food.objects.get(slug="grilled-salmon-with-broccoli")
        yogurt = Food.objects.get(slug="greek-yogurt-parfait")
        oats = Food.objects.get(slug="overnight-oats")
        self.assertFalse(food_allowed(salmon, "vegetarian"))
        self.assertTrue(food_allowed(yogurt, "vegetarian"))
        self.assertFalse(food_allowed(yogurt, "vegan"))        # mengandung susu
        self.assertFalse(food_allowed(yogurt, "dairy_free"))
        self.assertTrue(food_allowed(oats, "vegan"))
        self.assertTrue(food_allowed(salmon, "high_protein"))
        self.assertFalse(food_allowed(oats, "high_protein"))
        self.assertTrue(food_allowed(salmon, "none"))

    def test_query_diet_sama_dengan_aturan_python(self):
        for pref in ("none", "vegetarian", "vegan", "dairy_free", "low_carb", "high_protein"):
            u = User(dietary_preference=pref)
            expected = {f.id for f in Food.objects.all() if food_allowed(f, pref)}
            self.assertEqual(allowed_food_ids(u), expected, pref)

    def test_level_tidak_pernah_naik(self):
        self.assertEqual(allowed_levels("beginner"), ["beginner"])
        self.assertEqual(allowed_levels("intermediate"), ["beginner", "intermediate"])
        self.assertEqual(allowed_levels("advanced"), ["beginner", "intermediate", "advanced"])
        self.assertEqual(allowed_levels("tidak-dikenal"), ["beginner"])

    def test_cold_start_vegan_tidak_dapat_item_hewani(self):
        u = make_user("vegan@x.id", goal="muscle_gain", dietary_preference="vegan", fitness_level="beginner")
        foods = get_user_food_recommendations(u, 6)
        self.assertTrue(foods)
        self.assertTrue(all("vegan" in f.diet_tags for f in foods))

    def test_rekomendasi_personal_vegetarian_tanpa_daging_ikan(self):
        u = make_user("veg@x.id", goal="muscle_gain", dietary_preference="vegetarian")
        log_food(u, "egg-white-omelette", 0)          # profil mirip menu protein tinggi
        foods = get_user_food_recommendations(u, 6)
        slugs = {f.slug for f in foods}
        self.assertFalse(slugs & {"grilled-salmon-with-broccoli", "turkey-lettuce-wraps", "tuna-nicoise-salad"})
        self.assertTrue(all(food_allowed(f, "vegetarian") for f in foods))

    def test_semua_preferensi_diet_tidak_ada_pelanggaran(self):
        for pref in ("vegetarian", "vegan", "dairy_free", "low_carb", "high_protein"):
            u = make_user(f"{pref}@x.id", goal="weight_loss", dietary_preference=pref)
            for f in get_user_food_recommendations(u, 6):
                self.assertTrue(food_allowed(f, pref), (pref, f.name))
            log_food(u, Food.objects.filter(id__in=allowed_food_ids(u)).first().slug, 0)
            for f in get_user_food_recommendations(u, 6):
                self.assertTrue(food_allowed(f, pref), (pref, f.name))

    def test_cold_start_olahraga_tidak_melonggarkan_level(self):
        u = make_user("pemula@x.id", goal="muscle_gain", fitness_level="beginner")
        exs = get_user_exercise_recommendations(u, 6)
        self.assertTrue(all(e.level == "beginner" for e in exs))
        self.assertLessEqual(len(exs), Exercise.objects.filter(level="beginner").count())

    def test_cold_start_utamakan_goal_lalu_isi_item_aman(self):
        u = make_user("otot@x.id", goal="muscle_gain", fitness_level="intermediate")
        exs = get_user_exercise_recommendations(u, 6)
        n_goal = sum(1 for e in exs if "muscle_gain" in e.goal_tags)
        self.assertTrue(all("muscle_gain" in e.goal_tags for e in exs[:n_goal]))
        self.assertTrue(all(e.level in ("beginner", "intermediate") for e in exs))

    def test_personal_olahraga_pemula_tidak_dapat_level_tinggi(self):
        u = make_user("pemula2@x.id", goal="endurance", fitness_level="beginner")
        log_ex(u, "swimming-laps", 0)
        exs = get_user_exercise_recommendations(u, 6)
        self.assertTrue(exs)
        self.assertTrue(all(e.level == "beginner" for e in exs))

    def test_rekomendasi_berubah_setelah_log(self):
        u = make_user("ubah@x.id", goal="muscle_gain", fitness_level="intermediate")
        sebelum = [f.id for f in get_user_food_recommendations(u, 6)]
        log_food(u, "chia-pudding", 0)
        sesudah = [f.id for f in get_user_food_recommendations(u, 6)]
        self.assertNotEqual(sebelum, sesudah)
        self.assertNotIn(Food.objects.get(slug="chia-pudding").id, sesudah)


# ─────────────────────────── metrik evaluasi (dihitung manual) ───────────────────────────
class MetrikManualTest(TestCase):
    def test_skor_precision_recall_hit(self):
        # rekomendasi [1,2,3], ground truth {2,9}: 1 hit -> P@3=1/3, R=1/2, Hit=1
        p, r, h = _score([1, 2, 3], {2, 9}, 3)
        self.assertAlmostEqual(p, 1 / 3); self.assertAlmostEqual(r, 0.5); self.assertEqual(h, 1.0)
        self.assertEqual(_score([1, 3], {2}, 3), (0.0, 0.0, 0.0))

    def test_precision_dibagi_k_walau_rekomendasi_lebih_sedikit(self):
        p, r, h = _score([4], {4}, 5)
        self.assertAlmostEqual(p, 0.2); self.assertEqual(r, 1.0)

    def test_nilai_harapan_acak(self):
        # |C|=5, |G|=1, K=3: E[hits]=3*1/5=0,6 -> P=0,2, R=0,6, P(hit)=1-C(4,3)/C(5,3)=0,6
        c = Case(user_id=1, label="x", candidates={1, 2, 3, 4, 5}, ground_truth={5})
        p, r, h = _random_expected(c, 3)
        self.assertAlmostEqual(p, 0.2); self.assertAlmostEqual(r, 0.6); self.assertAlmostEqual(h, 0.6)
        # K melebihi jumlah kandidat: semua kandidat terambil -> pasti kena
        p, r, h = _random_expected(c, 10)
        self.assertAlmostEqual(r, 1.0); self.assertAlmostEqual(h, 1.0); self.assertAlmostEqual(p, 0.1)

    def test_split_80_20(self):
        train, test = split_logs(list(range(10)))
        self.assertEqual(train, list(range(8))); self.assertEqual(test, [8, 9])

    def test_populer_hanya_dari_data_latih(self):
        class It:
            def __init__(self, i): self.id = i
        a = Case(user_id=1, label="a", train=[It(1), It(1), It(2)], candidates={3, 4})
        b = Case(user_id=2, label="b", train=[It(3)], candidates={1, 4})
        pop = popularity_from_train([a, b])
        self.assertEqual(pop, {1: 2, 2: 1, 3: 1})
        self.assertEqual(recommend_popular(a, pop, 2), [3, 4])   # 3 populer di data latih, 4 tidak pernah


class ProtokolEvaluasiTest(BaseRecommenderTest):
    def setUp(self):
        super().setUp()
        self.u = make_user("eval@x.id", goal="weight_loss", dietary_preference="none", fitness_level="advanced")
        # 10 log: 8 latih (5 item), 2 uji = 1 item berulang + 1 item baru
        urut = ["avocado-toast", "buddha-bowl", "lentil-soup", "avocado-toast", "chia-pudding",
                "buddha-bowl", "overnight-oats", "avocado-toast", "lentil-soup", "egg-white-omelette"]
        for i, s in enumerate(urut):
            log_food(self.u, s, i)

    def test_ground_truth_hanya_item_baru(self):
        c = build_cases("food", [self.u])[0]
        self.assertEqual(c.ground_truth, {Food.objects.get(slug="egg-white-omelette").id})
        self.assertEqual(c.repeat_test, 1)
        self.assertEqual(len(c.candidates), Food.objects.count() - 5)
        self.assertFalse(c.candidates & c.train_ids)

    def test_evaluate_menghasilkan_metrik_lengkap_dan_kandidat_sama(self):
        r = evaluate("food", [self.u], ks=(3, 5))
        self.assertEqual(r["n_scored"], 1)
        for k in (3, 5):
            self.assertEqual(set(r["per_k"][k]), {"cbf", "popular", "random"})
        c = build_cases("food", [self.u])[0]
        self.assertTrue(set(r["per_user"][0]["cbf_top5"]) <= c.candidates)

    def test_pengguna_kurang_dari_2_log_dilewati(self):
        u2 = make_user("satu@x.id")
        log_food(u2, "avocado-toast", 0)
        self.assertEqual(build_cases("food", [u2]), [])


# ─────────────────────────── endpoint & command ───────────────────────────
class EndpointCommandTest(BaseRecommenderTest):
    def setUp(self):
        super().setUp()
        call_command("simulate_users", seed=42, users=6, reset=True, stdout=StringIO())
        self.staf = make_user("staf@x.id", is_staff=True)

    def test_dashboard_hanya_staf(self):
        biasa = make_user("biasa@x.id")
        self.client.force_login(biasa)
        self.assertEqual(self.client.get(reverse("metrics_dashboard")).status_code, 302)
        self.assertEqual(self.client.get(reverse("metrics_data")).status_code, 302)

    def test_dashboard_menampilkan_label_kohort(self):
        self.client.force_login(self.staf)
        resp = self.client.get(reverse("metrics_dashboard") + "?cohort=all")
        self.assertContains(resp, "Semua akun dengan minimal 2 log")

    def test_data_dashboard_di_cache_dan_berubah_saat_log_baru(self):
        from unittest import mock
        from django.core.cache import cache
        cache.clear()
        self.client.force_login(self.staf)
        url = reverse("metrics_data") + "?cohort=all"
        with mock.patch("recommender.views.generate_report", wraps=__import__("recommender.metrics", fromlist=["x"]).generate_report) as g:
            self.client.get(url); self.client.get(url)
            self.assertEqual(g.call_count, 1)                    # permintaan kedua dari cache
            from health.models import Food as _F, FoodLog as _FL
            _FL.objects.create(user=User.objects.exclude(is_staff=True).first(), food=_F.objects.first(), servings=1)
            self.client.get(url)
            self.assertEqual(g.call_count, 2)                    # data berubah -> dihitung ulang

    def test_endpoint_data_metrik(self):
        self.client.force_login(self.staf)
        data = self.client.get(reverse("metrics_data") + "?cohort=sim").json()
        self.assertEqual(data["cohort"]["key"], "sim")
        self.assertEqual(data["ks"], [3, 5, 10])
        self.assertIn("random", data["food"]["per_k"]["3"])
        self.assertEqual(self.client.get(reverse("metrics_data") + "?cohort=ngawur").json()["cohort"]["key"], "sim")

    def test_endpoint_metrik_per_pengguna(self):
        self.client.force_login(self.staf)
        sim = User.objects.filter(email__endswith="@sim.vitafit.id").first()
        resp = self.client.get(reverse("user_metrics", args=[sim.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("food", resp.json())
        self.assertEqual(self.client.get(reverse("user_metrics", args=[999999])).status_code, 404)

    def test_simulasi_deterministik_dan_patuh_filter(self):
        def snapshot():
            return [(l.user.email, l.food_id) for l in FoodLog.objects.filter(
                user__email__endswith="@sim.vitafit.id").select_related("user").order_by("user__email", "logged_at")]
        a = snapshot()
        call_command("simulate_users", seed=42, users=6, reset=True, stdout=StringIO())
        self.assertEqual(a, snapshot())
        for l in FoodLog.objects.select_related("user", "food").filter(user__email__endswith="@sim.vitafit.id"):
            self.assertTrue(food_allowed(l.food, l.user.dietary_preference))
        for l in ExerciseLog.objects.select_related("user", "exercise").filter(user__email__endswith="@sim.vitafit.id"):
            self.assertIn(l.exercise.level, allowed_levels(l.user.fitness_level))

    def test_command_evaluate_recommender_menulis_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "hasil.json")
            call_command("evaluate_recommender", cohort="sim", output=path, stdout=StringIO())
            data = json.load(open(path))
        self.assertEqual(data["constraints"]["violations"], {"food": 0, "exercise": 0})
        self.assertIn("C_goal x3", data["ablation"]["food"])
        self.assertIn("0.2", data["threshold"]["food"])

    def test_command_seed_demo(self):
        call_command("seed_demo", password="Demo#2026xx", admin_password="Admin#2026xx", stdout=StringIO())
        self.assertTrue(User.objects.get(email="admin@vitafit.id").is_staff)
        self.assertEqual(FoodLog.objects.filter(user__email="rina@vitafit.id").count(), 4)


class EvaluateSeedsTest(BaseRecommenderTest):
    def test_uji_ketahanan_tidak_mengubah_data_utama(self):
        call_command("simulate_users", seed=42, users=6, reset=True, stdout=StringIO())
        sebelum = list(FoodLog.objects.order_by("id").values_list("id", "food_id"))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "seed.json")
            call_command("evaluate_seeds", start=1, end=2, output=path, food_weights='{"goal_tags": 2}', stdout=StringIO())
            data = json.load(open(path))
        self.assertEqual(len(data["rows"]), 2)
        self.assertIn("hit3_cbf_minus_random", data["summary"]["food"])
        self.assertEqual(sebelum, list(FoodLog.objects.order_by("id").values_list("id", "food_id")))
