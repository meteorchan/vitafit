from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from health.models import Food, Exercise, FoodLog, ExerciseLog
from .recommendation import (get_food_combined_feature, calculate_food_recommendations,
                             calculate_exercise_recommendations, get_similar_foods)
from .utils import get_user_food_recommendations, get_user_exercise_recommendations
from .metrics import FoodRecommendationMetrics


class RecommenderTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        call_command("train_recommender", verbosity=0)
        cls.user = User(email="rec@vitafit.id", goal="muscle_gain", fitness_level="intermediate")
        cls.user.set_password("RahasiaKuat#1")
        cls.user.save()

    def test_pembobotan_combined_feature(self):
        food = Food.objects.select_related("category").get(slug="avocado-toast")
        teks = get_food_combined_feature(food)
        self.assertEqual(teks.count(food.category.name), 3)
        self.assertEqual(teks.count(food.description), 2)

    def test_rekomendasi_tidak_memuat_item_yang_sudah_dilog(self):
        logged = list(Food.objects.select_related("category").filter(slug__in=["avocado-toast", "buddha-bowl"]))
        rec = calculate_food_recommendations(logged, max_results=6)
        ids = [i for i, _ in rec]
        self.assertEqual(len(rec), 6)
        self.assertFalse({f.id for f in logged} & set(ids))
        self.assertEqual([s for _, s in rec], sorted([s for _, s in rec], reverse=True))

    def test_input_kosong_menghasilkan_list_kosong(self):
        self.assertEqual(calculate_food_recommendations([]), [])
        self.assertEqual(calculate_exercise_recommendations([]), [])

    def test_cold_start_berdasarkan_goal_dan_level(self):
        foods = get_user_food_recommendations(self.user, max_results=6)
        self.assertTrue(all("muscle_gain" in f.goal_tags for f in foods))
        exs = get_user_exercise_recommendations(self.user, max_results=6)
        self.assertTrue(all("muscle_gain" in e.goal_tags and e.level == "intermediate" for e in exs))

    def test_rekomendasi_berubah_setelah_log(self):
        sebelum = [f.id for f in get_user_food_recommendations(self.user, 6)]
        FoodLog.objects.create(user=self.user, food=Food.objects.get(slug="chia-pudding"))
        sesudah = [f.id for f in get_user_food_recommendations(self.user, 6)]
        self.assertNotEqual(sebelum, sesudah)
        self.assertNotIn(Food.objects.get(slug="chia-pudding").id, sesudah)

    def test_item_serupa_maksimal_6_dan_tanpa_dirinya(self):
        food = Food.objects.get(slug="buddha-bowl")
        sim = get_similar_foods(food, max_results=6)
        self.assertLessEqual(len(sim), 6)
        self.assertNotIn(food.id, [i for i, _ in sim])

    def test_metrik_butuh_minimal_2_log(self):
        m = FoodRecommendationMetrics()
        self.assertIsNone(m.calculate_precision_at_k(self.user))
        self.assertEqual(m.calculate_f1_score(0, 0), 0)
        self.assertAlmostEqual(m.calculate_f1_score(0.1, 0.5), 2 * 0.05 / 0.6)

    def test_dashboard_metrik_hanya_staf(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("metrics_dashboard")).status_code, 302)
        staf = User(email="staf@vitafit.id", is_staff=True); staf.set_password("x"); staf.save()
        self.client.force_login(staf)
        self.assertEqual(self.client.get(reverse("metrics_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("metrics_data")).status_code, 200)
