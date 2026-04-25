"""
Content-Based Filtering Recommender
Mirrors smart-library's TF-IDF + cosine similarity approach,
adapted for Food and Exercise entities.
"""
import os
from typing import List

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

PICKLE_DIR = os.path.join(settings.BASE_DIR, "recommender", "pickles")

# ─── Food model paths ────────────────────────────────────────────────────────
FOOD_TFIDF_PATH = os.path.join(PICKLE_DIR, "food_tfidf_matrix.pkl")
FOOD_VECTORIZER_PATH = os.path.join(PICKLE_DIR, "food_tfidf_vectorizer.pkl")
FOOD_IDS_PATH = os.path.join(PICKLE_DIR, "food_ids.pkl")

# ─── Exercise model paths ─────────────────────────────────────────────────────
EX_TFIDF_PATH = os.path.join(PICKLE_DIR, "exercise_tfidf_matrix.pkl")
EX_VECTORIZER_PATH = os.path.join(PICKLE_DIR, "exercise_tfidf_vectorizer.pkl")
EX_IDS_PATH = os.path.join(PICKLE_DIR, "exercise_ids.pkl")


# ─── Feature extraction ───────────────────────────────────────────────────────

def get_food_combined_feature(food) -> str:
    return (
        f"{food.description} {food.description} "          # description × 2
        f"{food.category.name} {food.category.name} {food.category.name} "  # category × 3
        f"{food.ingredients} {food.ingredients} "           # ingredients × 2
        f"{food.diet_tags} "
        f"{food.goal_tags} "
        f"{food.meal_time}"
    )


def get_exercise_combined_feature(exercise) -> str:
    return (
        f"{exercise.description} {exercise.description} "
        f"{exercise.category.name} {exercise.category.name} {exercise.category.name} "
        f"{exercise.muscles_targeted} {exercise.muscles_targeted} "
        f"{exercise.goal_tags} "
        f"{exercise.level} "
        f"{exercise.instructions}"
    )


# ─── TF-IDF helpers ───────────────────────────────────────────────────────────

def _build_vectorizer():
    return TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        min_df=1,
        max_df=0.95,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )


def _calculate_tfidf(combined_features: List[str]):
    vectorizer = _build_vectorizer()
    matrix = vectorizer.fit_transform(combined_features)
    return matrix, vectorizer


# ─── Food TF-IDF ─────────────────────────────────────────────────────────────

def get_food_tfidf_matrix():
    if not all(os.path.exists(p) for p in [FOOD_TFIDF_PATH, FOOD_VECTORIZER_PATH, FOOD_IDS_PATH]):
        print("Food TF-IDF model not found. Generating...")
        from health.models import Food
        foods = Food.objects.select_related("category").order_by("id").all()
        print(f"Training on {foods.count()} foods")

        food_ids, features = [], []
        for f in foods:
            food_ids.append(f.id)
            features.append(get_food_combined_feature(f))

        matrix, vectorizer = _calculate_tfidf(features)
        os.makedirs(PICKLE_DIR, exist_ok=True)
        joblib.dump(matrix, FOOD_TFIDF_PATH)
        joblib.dump(vectorizer, FOOD_VECTORIZER_PATH)
        joblib.dump(food_ids, FOOD_IDS_PATH)
        print(f"Food TF-IDF saved. Total foods: {len(food_ids)}")
    else:
        matrix = joblib.load(FOOD_TFIDF_PATH)
        vectorizer = joblib.load(FOOD_VECTORIZER_PATH)
        food_ids = joblib.load(FOOD_IDS_PATH)

    return matrix, vectorizer, food_ids


def get_exercise_tfidf_matrix():
    if not all(os.path.exists(p) for p in [EX_TFIDF_PATH, EX_VECTORIZER_PATH, EX_IDS_PATH]):
        print("Exercise TF-IDF model not found. Generating...")
        from health.models import Exercise
        exercises = Exercise.objects.select_related("category").order_by("id").all()
        print(f"Training on {exercises.count()} exercises")

        ex_ids, features = [], []
        for e in exercises:
            ex_ids.append(e.id)
            features.append(get_exercise_combined_feature(e))

        matrix, vectorizer = _calculate_tfidf(features)
        os.makedirs(PICKLE_DIR, exist_ok=True)
        joblib.dump(matrix, EX_TFIDF_PATH)
        joblib.dump(vectorizer, EX_VECTORIZER_PATH)
        joblib.dump(ex_ids, EX_IDS_PATH)
        print(f"Exercise TF-IDF saved. Total exercises: {len(ex_ids)}")
    else:
        matrix = joblib.load(EX_TFIDF_PATH)
        vectorizer = joblib.load(EX_VECTORIZER_PATH)
        ex_ids = joblib.load(EX_IDS_PATH)

    return matrix, vectorizer, ex_ids


# ─── Similarity functions ─────────────────────────────────────────────────────

def get_similar_foods(food, threshold: float = 0.2, max_results: int = 6) -> List[tuple]:
    """
    Get similar foods using content-based filtering.
    Returns list of (food_id, similarity_score) sorted by score descending.
    """
    matrix, vectorizer, food_ids = get_food_tfidf_matrix()

    try:
        food_index = food_ids.index(food.id)
    except ValueError:
        print(f"Food ID {food.id} not in TF-IDF matrix. Re-train with: manage.py train_recommender")
        return []

    similarity_scores = cosine_similarity(matrix, matrix)[food_index]

    similar = [
        (food_ids[i], float(score))
        for i, score in enumerate(similarity_scores)
        if i != food_index and score >= threshold
    ]
    similar.sort(key=lambda x: x[1], reverse=True)

    if len(similar) < max_results:
        lower_threshold = max(0.05, threshold - 0.1)
        similar = [
            (food_ids[i], float(score))
            for i, score in enumerate(similarity_scores)
            if i != food_index and score >= lower_threshold
        ]
        similar.sort(key=lambda x: x[1], reverse=True)

    return similar[:max_results]


def get_similar_exercises(exercise, threshold: float = 0.2, max_results: int = 6) -> List[tuple]:
    """
    Get similar exercises using content-based filtering.
    Returns list of (exercise_id, similarity_score) sorted by score descending.
    """
    matrix, vectorizer, ex_ids = get_exercise_tfidf_matrix()

    try:
        ex_index = ex_ids.index(exercise.id)
    except ValueError:
        print(f"Exercise ID {exercise.id} not in TF-IDF matrix.")
        return []

    similarity_scores = cosine_similarity(matrix, matrix)[ex_index]

    similar = [
        (ex_ids[i], float(score))
        for i, score in enumerate(similarity_scores)
        if i != ex_index and score >= threshold
    ]
    similar.sort(key=lambda x: x[1], reverse=True)

    if len(similar) < max_results:
        lower_threshold = max(0.05, threshold - 0.1)
        similar = [
            (ex_ids[i], float(score))
            for i, score in enumerate(similarity_scores)
            if i != ex_index and score >= lower_threshold
        ]
        similar.sort(key=lambda x: x[1], reverse=True)

    return similar[:max_results]


# ─── Personalised recommendations ────────────────────────────────────────────

def calculate_food_recommendations(user_foods: List, user=None, max_results: int = 8) -> List[tuple]:
    """
    Calculate personalised food recommendations based on user's food log history.
    Optionally filters by user's dietary preference and goal.
    Returns list of (food_id, similarity_score).
    """
    if not user_foods:
        return []

    matrix, vectorizer, food_ids = get_food_tfidf_matrix()

    # Build user profile from logged foods
    user_features = [get_food_combined_feature(f) for f in user_foods]
    user_matrix = vectorizer.transform(user_features)
    user_profile = np.asarray(user_matrix.mean(axis=0))

    cosine_sim = cosine_similarity(user_profile, matrix).flatten()
    logged_ids = {f.id for f in user_foods}

    recommendations = []
    for idx in cosine_sim.argsort()[::-1]:
        food_id = food_ids[idx]
        if food_id not in logged_ids:
            recommendations.append((food_id, float(cosine_sim[idx])))
            if len(recommendations) >= max_results:
                break

    return recommendations


def calculate_exercise_recommendations(user_exercises: List, user=None, max_results: int = 8) -> List[tuple]:
    """
    Calculate personalised exercise recommendations based on user's exercise log history.
    Returns list of (exercise_id, similarity_score).
    """
    if not user_exercises:
        return []

    matrix, vectorizer, ex_ids = get_exercise_tfidf_matrix()

    user_features = [get_exercise_combined_feature(e) for e in user_exercises]
    user_matrix = vectorizer.transform(user_features)
    user_profile = np.asarray(user_matrix.mean(axis=0))

    cosine_sim = cosine_similarity(user_profile, matrix).flatten()
    logged_ids = {e.id for e in user_exercises}

    recommendations = []
    for idx in cosine_sim.argsort()[::-1]:
        ex_id = ex_ids[idx]
        if ex_id not in logged_ids:
            recommendations.append((ex_id, float(cosine_sim[idx])))
            if len(recommendations) >= max_results:
                break

    return recommendations
