from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import render

from .metrics import FoodRecommendationMetrics, ExerciseRecommendationMetrics


@staff_member_required
def metrics_dashboard(request):
    return render(request, "recommender/metrics_dashboard.html")


@staff_member_required
def get_metrics_data(request):
    try:
        food_metrics = FoodRecommendationMetrics()
        exercise_metrics = ExerciseRecommendationMetrics()
        report = {
            **food_metrics.generate_full_report(),
            **exercise_metrics.generate_full_report(),
        }
        return JsonResponse(report, safe=False)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@staff_member_required
def get_user_metrics(request, user_id):
    from accounts.models import User
    try:
        user = User.objects.get(id=user_id)
        fm = FoodRecommendationMetrics()
        em = ExerciseRecommendationMetrics()

        fp = fm.calculate_precision_at_k(user, k=10)
        fr = fm.calculate_recall_at_k(user, k=10)
        ff = fm.calculate_f1_score(fp, fr)
        fd = fm.calculate_diversity(user, k=10)
        fn = fm.calculate_novelty(user)

        ep = em.calculate_precision_at_k(user, k=10)
        er = em.calculate_recall_at_k(user, k=10)
        ef = em.calculate_f1_score(ep, er)

        return JsonResponse({
            "user_id": user_id,
            "username": user.username,
            "food": {"precision_at_10": fp, "recall_at_10": fr, "f1": ff, "diversity": fd, "novelty": fn},
            "exercise": {"precision_at_10": ep, "recall_at_10": er, "f1": ef},
        })
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
