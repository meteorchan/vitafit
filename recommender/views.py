from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import render

from .metrics import generate_report, COHORTS, cohort_users
from .evaluation import evaluate


def _cohort(request):
    c = request.GET.get("cohort", "sim")
    return c if c in COHORTS else "sim"


@staff_member_required
def metrics_dashboard(request):
    return render(request, "recommender/metrics_dashboard.html",
                  {"cohort": _cohort(request), "cohorts": COHORTS})


@staff_member_required
def get_metrics_data(request):
    return JsonResponse(generate_report(_cohort(request)))


@staff_member_required
def get_user_metrics(request, user_id):
    from accounts.models import User
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)
    data = {"user_id": user.id, "username": user.username}
    for dom in ("food", "exercise"):
        r = evaluate(dom, [user], ks=(3, 5, 10))
        data[dom] = {"per_k": r["per_k"], "detail": r["per_user"][0] if r["per_user"] else None,
                     "evaluated": r["n_scored"] == 1}
    return JsonResponse(data)
