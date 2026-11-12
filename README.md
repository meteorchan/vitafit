# VitaFit — Smart Health & Fitness Recommender

A full-stack Django web application that mirrors the smart-library architecture,
adapted for healthy food and physical exercise recommendations using content-based
filtering (TF-IDF + cosine similarity via scikit-learn).

---

## Architecture Mapping

| Smart Library         | VitaFit                         |
|-----------------------|---------------------------------|
| `library` app         | `health` app                    |
| `Book`                | `Food`, `Exercise`              |
| `Category`            | `FoodCategory`, `ExerciseCategory` |
| `Loan` / `Reading`    | `FoodLog`, `ExerciseLog`        |
| `Rating`              | `FoodRating`, `ExerciseRating`  |
| `recommender` app     | `recommender` app               |
| TF-IDF on description+category+author | TF-IDF on description+category+ingredients+goal_tags |
| `calculate_user_recommendations` | `calculate_food_recommendations` / `calculate_exercise_recommendations` |
| `get_similar_books`   | `get_similar_foods` / `get_similar_exercises` |
| Precision@K, Recall@K | Same metrics for both food & exercise |

---

## Tech Stack

- **Backend**: Django 5.2, PostgreSQL
- **Recommender**: scikit-learn (TF-IDF + cosine similarity), joblib
- **Task Queue**: Celery + Redis (rating aggregation)
- **Frontend**: Vanilla HTML/CSS/JS (no framework)
- **Container**: Docker + Docker Compose

---

## Quick Start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env with your database and Redis settings
```

### 2. Run with Docker

```bash
docker compose up --build -d
docker compose exec vitafit python manage.py import_foods --replace
docker compose exec vitafit python manage.py import_exercises --replace
docker compose exec vitafit python manage.py train_recommender
docker compose exec vitafit python manage.py createsuperuser
```

Visit: http://localhost:8000

### 3. Run locally (without Docker)

```bash
# Install uv: https://docs.astral.sh/uv/
uv sync
uv run python manage.py migrate
uv run python manage.py import_foods --replace
uv run python manage.py import_exercises --replace
uv run python manage.py train_recommender
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

---

## Management Commands

| Command | Description |
|---------|-------------|
| `python manage.py import_foods --replace` | Import 314 cleaned Indonesian recipes (Purwanto et al., 2026, Mendeley Data, CC BY 4.0; nutrients from TKPI) |
| `python manage.py import_exercises --replace` | Import 876 exercises from free-exercise-db (Unlicense) |
| `python manage.py seed_data` | Small hand-written sample catalog (used only by the automated tests) |
| `python manage.py train_recommender` | Train/retrain TF-IDF models and save pickles (stale models are also retrained automatically) |
| `python manage.py seed_demo --password ... --admin-password ...` | Demo accounts (Rina vegetarian, Baru cold-start, Vina vegan, admin) |
| `python manage.py simulate_users --seed 42 --users 20 --reset` | Simulated users for offline evaluation (deterministic) |
| `python manage.py evaluate_recommender --cohort sim --output eval.json` | Main evaluation (K=3/5, baselines, ablation, threshold, constraint check) |
| `python manage.py evaluate_seeds --from 1 --to 30 --output seeds.json` | 30-seed robustness test (rolled back, main data untouched) |

---

## Recommender System

**Content-based filtering** using TF-IDF vectorisation. Attribute weights are heuristic (not optimised) and
can be changed with `RECOMMENDER_FOOD_WEIGHTS` / `RECOMMENDER_EXERCISE_WEIGHTS` in settings.

### Feature engineering (Food, default)
```
description × 2 + category × 3 + ingredients × 2 + diet_tags + goal_tags + meal_time
```

### Feature engineering (Exercise, default)
```
description × 2 + category × 3 + muscles_targeted × 2 + goal_tags + level + instructions
```

### Hard constraints (`recommender/constraints.py`)
- Diet preference is a filter: vegetarian → vegetarian/vegan items, vegan → vegan, dairy_free, low_carb,
  high_protein (protein ≥ 20 g).
- Fitness level is a filter: beginner → beginner; intermediate → beginner+intermediate; advanced → all.
- Both filters are applied to personalised **and** cold-start recommendations and are never relaxed.

### Personalised recommendations
1. Fetch all items the user has logged
2. Transform each into the TF-IDF vector space and average → user profile
3. Cosine similarity against items that pass the user's filters and were not logged yet
4. Return top-N

### Cold-start
Items passing the diet/level filter; items matching the user's `goal` first, remaining slots filled with other
items that still pass the filter (fewer items are shown rather than unsafe ones).

---

## Evaluation (`recommender/evaluation.py`)

Dashboard at `/recommender/metrics/?cohort=sim|all` (staff only). Protocol: per-user 80/20 time split,
ground truth = new items in the test part, candidates = allowed items not in training, baselines =
popularity from training logs only and exact random expectation; Precision/Recall/HitRate at K = 3 and 5.
Results on simulated data are a proof of concept, not evidence about real users.

## Tests and integration evidence

    python manage.py test                                          # SQLite + Celery eager
    DJANGO_SETTINGS_MODULE=vitafit.settings_test_pg python manage.py test   # PostgreSQL + Redis
    coverage run --branch --source=accounts,health,recommender,vitafit manage.py test && coverage report
    MODE=native bash scripts/integration_test.sh    # or MODE=docker (Docker Compose)

Evidence files are stored in `bukti_uji/`.

---

## Project Structure

```
vitafit-app/
├── vitafit/           # Django project (settings, urls, celery, wsgi)
├── accounts/          # Custom User model (goal, diet, fitness level)
├── health/            # Food, Exercise, FoodLog, ExerciseLog, Ratings
│   ├── management/commands/seed_data.py
│   └── templatetags/health_filters.py
├── recommender/       # TF-IDF engine, metrics, similarity cache
│   ├── recommendation.py   # Core algorithm
│   ├── utils.py            # High-level helpers for views
│   ├── metrics.py          # Precision, Recall, F1, Diversity, Novelty
│   └── management/commands/train_recommender.py
├── templates/         # Django HTML templates
├── static/            # CSS, JS, images
├── Dockerfile
├── compose.yaml
└── pyproject.toml
```
