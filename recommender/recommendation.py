"""
Content-Based Filtering Recommender (TF-IDF + cosine similarity) untuk Food dan Exercise.

Revisi November 2026:
- Bobot atribut dapat dikonfigurasi (settings.RECOMMENDER_FOOD_WEIGHTS / RECOMMENDER_EXERCISE_WEIGHTS),
  sehingga uji sensitivitas bobot memakai kode yang sama dengan aplikasi.
- Model memiliki "signature" katalog (jumlah item, id terbesar, updated_at terbaru). Jika katalog berubah
  setelah model dilatih (model stale), model dilatih ulang otomatis sebelum dipakai.
- Item serupa hanya menghitung satu baris cosine (item yang dilihat vs semua item), bukan seluruh matriks.
- Rekomendasi personal dapat dibatasi ke himpunan item yang diizinkan (filter diet / level kebugaran).
"""
import logging
import os
from typing import Dict, Iterable, List, Optional

import joblib
import numpy as np
from django.conf import settings
from django.db.models import Count, Max
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

PICKLE_DIR = os.path.join(settings.BASE_DIR, "recommender", "pickles")

FOOD_TFIDF_PATH = os.path.join(PICKLE_DIR, "food_tfidf_matrix.pkl")
FOOD_VECTORIZER_PATH = os.path.join(PICKLE_DIR, "food_tfidf_vectorizer.pkl")
FOOD_IDS_PATH = os.path.join(PICKLE_DIR, "food_ids.pkl")
FOOD_SIG_PATH = os.path.join(PICKLE_DIR, "food_signature.pkl")

EX_TFIDF_PATH = os.path.join(PICKLE_DIR, "exercise_tfidf_matrix.pkl")
EX_VECTORIZER_PATH = os.path.join(PICKLE_DIR, "exercise_tfidf_vectorizer.pkl")
EX_IDS_PATH = os.path.join(PICKLE_DIR, "exercise_ids.pkl")
EX_SIG_PATH = os.path.join(PICKLE_DIR, "exercise_signature.pkl")

# Bobot bawaan = skema yang dipakai sejak versi awal (heuristik, bukan hasil optimasi).
DEFAULT_FOOD_WEIGHTS = {"description": 2, "category": 3, "ingredients": 2, "diet_tags": 1, "goal_tags": 1, "meal_time": 1}
DEFAULT_EXERCISE_WEIGHTS = {"description": 2, "category": 3, "muscles_targeted": 2, "goal_tags": 1, "level": 1, "instructions": 1}

SIMILAR_THRESHOLD = 0.2          # ambang awal item serupa
SIMILAR_MIN_THRESHOLD = 0.05     # batas bawah saat ambang diturunkan


def food_weights() -> Dict[str, int]:
    return {**DEFAULT_FOOD_WEIGHTS, **getattr(settings, "RECOMMENDER_FOOD_WEIGHTS", {})}


def exercise_weights() -> Dict[str, int]:
    return {**DEFAULT_EXERCISE_WEIGHTS, **getattr(settings, "RECOMMENDER_EXERCISE_WEIGHTS", {})}


# ─── Feature extraction ───────────────────────────────────────────────────────

def _repeat(text, n):
    return " ".join([str(text)] * int(n)) if n else ""


def get_food_combined_feature(food, weights: Optional[Dict[str, int]] = None) -> str:
    w = weights or food_weights()
    parts = [
        _repeat(food.description, w["description"]),
        _repeat(food.category.name, w["category"]),
        _repeat(food.ingredients, w["ingredients"]),
        _repeat(food.diet_tags, w["diet_tags"]),
        _repeat(food.goal_tags, w["goal_tags"]),
        _repeat(food.meal_time, w["meal_time"]),
    ]
    return " ".join(p for p in parts if p)


def get_exercise_combined_feature(exercise, weights: Optional[Dict[str, int]] = None) -> str:
    w = weights or exercise_weights()
    parts = [
        _repeat(exercise.description, w["description"]),
        _repeat(exercise.category.name, w["category"]),
        _repeat(exercise.muscles_targeted, w["muscles_targeted"]),
        _repeat(exercise.goal_tags, w["goal_tags"]),
        _repeat(exercise.level, w["level"]),
        _repeat(exercise.instructions, w["instructions"]),
    ]
    return " ".join(p for p in parts if p)


# ─── TF-IDF helpers ───────────────────────────────────────────────────────────

def _build_vectorizer():
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
    from .stopwords_id import STOPWORDS_ID
    stop = sorted(set(ENGLISH_STOP_WORDS) | set(STOPWORDS_ID))   # katalog berbahasa Inggris (olahraga) dan Indonesia (resep)
    return TfidfVectorizer(stop_words=stop, max_features=5000, min_df=1,
                           max_df=0.95, ngram_range=(1, 2), sublinear_tf=True)


def _calculate_tfidf(combined_features: List[str]):
    vectorizer = _build_vectorizer()
    matrix = vectorizer.fit_transform(combined_features)
    return matrix, vectorizer


def catalog_signature(model) -> tuple:
    """Ringkasan murah dari isi katalog untuk mendeteksi model stale."""
    agg = model.objects.aggregate(n=Count("id"), max_id=Max("id"), last=Max("updated_at"))
    last = agg["last"].isoformat() if agg["last"] else None
    return (agg["n"], agg["max_id"], last)


def _train(model, feature_fn, paths):
    matrix_path, vec_path, ids_path, sig_path = paths
    items = model.objects.select_related("category").order_by("id")
    ids, features = [], []
    for it in items:
        ids.append(it.id)
        features.append(feature_fn(it))
    if not ids:
        return None, None, []
    matrix, vectorizer = _calculate_tfidf(features)
    os.makedirs(PICKLE_DIR, exist_ok=True)
    joblib.dump(matrix, matrix_path)
    joblib.dump(vectorizer, vec_path)
    joblib.dump(ids, ids_path)
    joblib.dump(catalog_signature(model), sig_path)
    return matrix, vectorizer, ids


_CACHE: Dict[str, tuple] = {}


def _get_model(name, model, feature_fn, paths):
    """Muat model dari pickle; latih ulang jika file hilang atau signature katalog berubah (stale)."""
    matrix_path, vec_path, ids_path, sig_path = paths
    current = catalog_signature(model)
    cached = _CACHE.get(name)
    if cached and cached[0] == current:
        return cached[1]

    stored = joblib.load(sig_path) if os.path.exists(sig_path) else None
    if all(os.path.exists(p) for p in paths) and stored == current:
        result = (joblib.load(matrix_path), joblib.load(vec_path), joblib.load(ids_path))
    else:
        reason = "tidak ditemukan" if stored is None else "stale (katalog berubah)"
        logger.warning("Model TF-IDF %s %s, melatih ulang otomatis.", name, reason)
        result = _train(model, feature_fn, paths)
    _CACHE[name] = (current, result)
    return result


def clear_model_cache():
    _CACHE.clear()


def get_food_tfidf_matrix():
    from health.models import Food
    return _get_model("food", Food, get_food_combined_feature,
                      (FOOD_TFIDF_PATH, FOOD_VECTORIZER_PATH, FOOD_IDS_PATH, FOOD_SIG_PATH))


def get_exercise_tfidf_matrix():
    from health.models import Exercise
    return _get_model("exercise", Exercise, get_exercise_combined_feature,
                      (EX_TFIDF_PATH, EX_VECTORIZER_PATH, EX_IDS_PATH, EX_SIG_PATH))


def train_all():
    """Dipakai oleh management command train_recommender."""
    from health.models import Food, Exercise
    clear_model_cache()
    f = _train(Food, get_food_combined_feature, (FOOD_TFIDF_PATH, FOOD_VECTORIZER_PATH, FOOD_IDS_PATH, FOOD_SIG_PATH))
    e = _train(Exercise, get_exercise_combined_feature, (EX_TFIDF_PATH, EX_VECTORIZER_PATH, EX_IDS_PATH, EX_SIG_PATH))
    return len(f[2]), len(e[2])


# ─── Similarity functions ─────────────────────────────────────────────────────

def _similar_items(item_id, model_tuple, threshold, max_results):
    matrix, _vectorizer, ids = model_tuple
    if matrix is None or item_id not in ids:
        return []
    idx = ids.index(item_id)
    scores = cosine_similarity(matrix[idx], matrix).flatten()   # hanya satu baris
    for t in (threshold, max(SIMILAR_MIN_THRESHOLD, threshold - 0.1)):
        similar = [(ids[i], float(s)) for i, s in enumerate(scores) if i != idx and s >= t]
        if len(similar) >= max_results:
            break
    similar.sort(key=lambda x: x[1], reverse=True)
    return similar[:max_results]


def get_similar_foods(food, threshold: float = SIMILAR_THRESHOLD, max_results: int = 6) -> List[tuple]:
    return _similar_items(food.id, get_food_tfidf_matrix(), threshold, max_results)


def get_similar_exercises(exercise, threshold: float = SIMILAR_THRESHOLD, max_results: int = 6) -> List[tuple]:
    return _similar_items(exercise.id, get_exercise_tfidf_matrix(), threshold, max_results)


# ─── Personalised recommendations ────────────────────────────────────────────

def rank_by_profile(profile_items: List, model_tuple, feature_fn, max_results: int,
                    allowed_ids: Optional[Iterable[int]] = None) -> List[tuple]:
    """Ranking CBF: rata-rata vektor TF-IDF item profil, cosine ke semua item,
    buang item profil dan item di luar allowed_ids, ambil max_results teratas."""
    if not profile_items:
        return []
    matrix, vectorizer, ids = model_tuple
    if matrix is None:
        return []
    user_matrix = vectorizer.transform([feature_fn(i) for i in profile_items])
    profile = np.asarray(user_matrix.mean(axis=0))
    scores = cosine_similarity(profile, matrix).flatten()
    excluded = {i.id for i in profile_items}
    allowed = set(allowed_ids) if allowed_ids is not None else None
    out = []
    # urut skor menurun; jika skor sama, id lebih kecil dulu (deterministik)
    for idx in sorted(range(len(ids)), key=lambda k: (-scores[k], ids[k])):
        item_id = ids[idx]
        if item_id in excluded or (allowed is not None and item_id not in allowed):
            continue
        out.append((item_id, float(scores[idx])))
        if len(out) >= max_results:
            break
    return out


def calculate_food_recommendations(user_foods: List, user=None, max_results: int = 8,
                                   allowed_ids: Optional[Iterable[int]] = None) -> List[tuple]:
    return rank_by_profile(user_foods, get_food_tfidf_matrix(), get_food_combined_feature, max_results, allowed_ids)


def calculate_exercise_recommendations(user_exercises: List, user=None, max_results: int = 8,
                                       allowed_ids: Optional[Iterable[int]] = None) -> List[tuple]:
    return rank_by_profile(user_exercises, get_exercise_tfidf_matrix(), get_exercise_combined_feature,
                           max_results, allowed_ids)
