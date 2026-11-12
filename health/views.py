import logging
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .models import Food, Exercise, FoodCategory, ExerciseCategory, FoodLog, ExerciseLog, FoodRating, ExerciseRating
from .tasks import update_food_rating, update_exercise_rating

logger = logging.getLogger(__name__)


def _dispatch_rating_update(task, item_id):
    """Kirim agregasi rating ke Celery. Jika broker/worker tidak dapat dihubungi, rating yang sudah tersimpan
    tetap dihitung langsung (sinkron) agar pengguna tidak mendapat error 500."""
    try:
        task.delay(item_id)
    except Exception:  # noqa: BLE001 - kegagalan broker apa pun
        logger.exception("Gagal mengirim task %s ke broker, dihitung langsung", task.name)
        task(item_id)


def index(request):
    top_food_categories = FoodCategory.objects.all()[:6]
    top_exercise_categories = ExerciseCategory.objects.all()[:6]
    featured_foods = Food.objects.select_related("category").order_by("-total_logged")[:8]
    featured_exercises = Exercise.objects.select_related("category").order_by("-total_logged")[:8]
    top_rated_foods = Food.objects.order_by("-total_rating").select_related("category")[:6]
    top_exercises = Exercise.objects.order_by("-total_logged").select_related("category")[:6]

    personalized_food_recs = []
    personalized_exercise_recs = []
    if request.user.is_authenticated:
        try:
            from recommender.utils import get_user_food_recommendations, get_user_exercise_recommendations
            personalized_food_recs = get_user_food_recommendations(request.user, max_results=6)
            personalized_exercise_recs = get_user_exercise_recommendations(request.user, max_results=6)
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")

    return render(request, "index.html", {
        "top_food_categories": top_food_categories,
        "top_exercise_categories": top_exercise_categories,
        "featured_foods": featured_foods,
        "featured_exercises": featured_exercises,
        "top_rated_foods": top_rated_foods,
        "top_exercises": top_exercises,
        "personalized_food_recs": personalized_food_recs,
        "personalized_exercise_recs": personalized_exercise_recs,
    })


def _parse_number(raw, cast, low, high):
    """Ubah input form menjadi angka dan pastikan berada di rentang [low, high].
    Mengembalikan None jika input kosong, bukan angka, NaN/inf, atau di luar rentang."""
    try:
        value = cast(raw)
    except (TypeError, ValueError):
        return None
    if value != value or value in (float("inf"), float("-inf")):  # NaN / tak hingga
        return None
    return value if low <= value <= high else None


def _valid_id(raw):
    return raw if raw and str(raw).isdigit() else None


def food_catalog(request):
    category_id = _valid_id(request.GET.get("category"))
    search = request.GET.get("search", "")
    meal_time = request.GET.get("meal_time", "")
    page_number = request.GET.get("page", 1)

    foods = Food.objects.select_related("category").all()

    if category_id:
        foods = foods.filter(category_id=category_id)
    if search:
        foods = foods.filter(name__icontains=search)
    if meal_time:
        foods = foods.filter(meal_time=meal_time)

    paginator = Paginator(foods, 12)
    page_obj = paginator.get_page(page_number)
    categories = FoodCategory.objects.all()

    return render(request, "health/food_catalog.html", {
        "page_obj": page_obj,
        "categories": categories,
        "search": search,
        "selected_category": category_id,
        "selected_meal_time": meal_time,
        # hanya tampilkan pilihan waktu makan yang memang ada di katalog (dataset resep tidak memiliki atribut ini)
        "meal_times": [c for c in Food.MEAL_TIME_CHOICES
                       if c[0] != "any" and Food.objects.filter(meal_time=c[0]).exists()],
    })


def food_detail(request, slug):
    food = get_object_or_404(Food, slug=slug)
    user_rating = None
    is_logged = False

    if request.user.is_authenticated:
        user_rating = FoodRating.objects.filter(user=request.user, food=food).first()
        is_logged = FoodLog.objects.filter(user=request.user, food=food).exists()

    similar_foods = []
    try:
        from recommender.recommendation import get_similar_foods
        similar_ids_scores = get_similar_foods(food, max_results=6)
        similar_food_ids = [fid for fid, _ in similar_ids_scores]
        similar_foods_qs = Food.objects.filter(id__in=similar_food_ids).select_related("category")
        score_map = {fid: score for fid, score in similar_ids_scores}
        similar_foods = sorted(similar_foods_qs, key=lambda f: score_map.get(f.id, 0), reverse=True)
    except Exception as e:
        logger.error(f"Error getting similar foods: {e}")

    reviews = FoodRating.objects.filter(food=food).select_related("user").order_by("-created_at")[:10]

    return render(request, "health/food_detail.html", {
        "food": food,
        "user_rating": user_rating,
        "is_logged": is_logged,
        "similar_foods": similar_foods,
        "reviews": reviews,
    })


def exercise_catalog(request):
    category_id = _valid_id(request.GET.get("category"))
    search = request.GET.get("search", "")
    level = request.GET.get("level", "")
    page_number = request.GET.get("page", 1)

    exercises = Exercise.objects.select_related("category").all()

    if category_id:
        exercises = exercises.filter(category_id=category_id)
    if search:
        exercises = exercises.filter(name__icontains=search)
    if level:
        exercises = exercises.filter(level=level)

    paginator = Paginator(exercises, 12)
    page_obj = paginator.get_page(page_number)
    categories = ExerciseCategory.objects.all()

    return render(request, "health/exercise_catalog.html", {
        "page_obj": page_obj,
        "categories": categories,
        "search": search,
        "selected_category": category_id,
        "selected_level": level,
    })


def exercise_detail(request, slug):
    exercise = get_object_or_404(Exercise, slug=slug)
    user_rating = None
    is_logged = False

    if request.user.is_authenticated:
        user_rating = ExerciseRating.objects.filter(user=request.user, exercise=exercise).first()
        is_logged = ExerciseLog.objects.filter(user=request.user, exercise=exercise).exists()

    similar_exercises = []
    try:
        from recommender.recommendation import get_similar_exercises
        similar_ids_scores = get_similar_exercises(exercise, max_results=6)
        similar_ex_ids = [eid for eid, _ in similar_ids_scores]
        similar_qs = Exercise.objects.filter(id__in=similar_ex_ids).select_related("category")
        score_map = {eid: score for eid, score in similar_ids_scores}
        similar_exercises = sorted(similar_qs, key=lambda e: score_map.get(e.id, 0), reverse=True)
    except Exception as e:
        logger.error(f"Error getting similar exercises: {e}")

    reviews = ExerciseRating.objects.filter(exercise=exercise).select_related("user").order_by("-created_at")[:10]

    return render(request, "health/exercise_detail.html", {
        "exercise": exercise,
        "user_rating": user_rating,
        "is_logged": is_logged,
        "similar_exercises": similar_exercises,
        "reviews": reviews,
    })


@login_required
@require_POST
def log_food(request, slug):
    food = get_object_or_404(Food, slug=slug)
    servings = _parse_number(request.POST.get("servings", 1.0), float, 0.25, 20)
    if servings is None:
        messages.error(request, "Jumlah serving harus berupa angka antara 0,25 dan 20.")
        return redirect("food_detail", slug=slug)
    FoodLog.objects.create(user=request.user, food=food, servings=servings)
    food.total_logged += 1
    food.save(update_fields=["total_logged"])
    messages.success(request, f"'{food.name}' added to your food log!")
    return redirect("food_detail", slug=slug)


@login_required
@require_POST
def log_exercise(request, slug):
    exercise = get_object_or_404(Exercise, slug=slug)
    duration = _parse_number(request.POST.get("duration_minutes", exercise.duration_minutes), int, 1, 600)
    if duration is None:
        messages.error(request, "Durasi harus berupa angka bulat antara 1 dan 600 menit.")
        return redirect("exercise_detail", slug=slug)
    calories = int(exercise.calories_burned * (duration / max(exercise.duration_minutes, 1)))
    ExerciseLog.objects.create(
        user=request.user,
        exercise=exercise,
        duration_minutes=duration,
        calories_burned=calories,
    )
    exercise.total_logged += 1
    exercise.total_duration += duration
    exercise.save(update_fields=["total_logged", "total_duration"])
    messages.success(request, f"'{exercise.name}' logged for {duration} minutes!")
    return redirect("exercise_detail", slug=slug)


@login_required
@require_POST
def rate_food(request, slug):
    food = get_object_or_404(Food, slug=slug)
    rating_val = _parse_number(request.POST.get("rating"), int, 1, 5)
    review_text = request.POST.get("review", "")[:2000]

    if rating_val is None:
        messages.error(request, "Pilih rating antara 1 sampai 5 bintang.")
    else:
        FoodRating.objects.update_or_create(
            user=request.user,
            food=food,
            defaults={"rating": rating_val, "review": review_text},
        )
        _dispatch_rating_update(update_food_rating, food.id)
        messages.success(request, "Your rating has been saved!")
    return redirect("food_detail", slug=slug)


@login_required
@require_POST
def rate_exercise(request, slug):
    exercise = get_object_or_404(Exercise, slug=slug)
    rating_val = _parse_number(request.POST.get("rating"), int, 1, 5)
    review_text = request.POST.get("review", "")[:2000]

    if rating_val is None:
        messages.error(request, "Pilih rating antara 1 sampai 5 bintang.")
    else:
        ExerciseRating.objects.update_or_create(
            user=request.user,
            exercise=exercise,
            defaults={"rating": rating_val, "review": review_text},
        )
        _dispatch_rating_update(update_exercise_rating, exercise.id)
        messages.success(request, "Your rating has been saved!")
    return redirect("exercise_detail", slug=slug)


@login_required
def my_activity(request):
    # Filter berdasarkan tab aktif
    active_tab = request.GET.get("tab", "food")
    food_page = request.GET.get("food_page", 1)
    exercise_page = request.GET.get("exercise_page", 1)

    all_food_logs = FoodLog.objects.filter(user=request.user).select_related("food__category").order_by("-logged_at")
    all_exercise_logs = ExerciseLog.objects.filter(user=request.user).select_related("exercise__category").order_by("-logged_at")

    # Paginasi 10 item per halaman
    food_paginator = Paginator(all_food_logs, 10)
    exercise_paginator = Paginator(all_exercise_logs, 10)
    food_page_obj = food_paginator.get_page(food_page)
    exercise_page_obj = exercise_paginator.get_page(exercise_page)

    # Statistik total (dari semua log, bukan hanya halaman ini)
    total_calories_consumed = sum(log.total_calories for log in all_food_logs)
    total_calories_burned = sum(log.calories_burned for log in all_exercise_logs)
    total_exercise_minutes = sum(log.duration_minutes for log in all_exercise_logs)

    return render(request, "my_activity/activity.html", {
        "food_logs": food_page_obj,
        "exercise_logs": exercise_page_obj,
        "food_page_obj": food_page_obj,
        "exercise_page_obj": exercise_page_obj,
        "total_calories_consumed": total_calories_consumed,
        "total_calories_burned": total_calories_burned,
        "total_exercise_minutes": total_exercise_minutes,
        "active_tab": active_tab,
    })
