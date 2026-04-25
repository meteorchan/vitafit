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
docker compose exec vitafit python manage.py seed_data
docker compose exec vitafit python manage.py train_recommender
docker compose exec vitafit python manage.py createsuperuser
```

Visit: http://localhost:8000

### 3. Run locally (without Docker)

```bash
# Install uv: https://docs.astral.sh/uv/
uv sync
uv run python manage.py migrate
uv run python manage.py seed_data
uv run python manage.py train_recommender
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

---

## Management Commands

| Command | Description |
|---------|-------------|
| `python manage.py seed_data` | Populate DB with sample foods and exercises |
| `python manage.py train_recommender` | Train/retrain TF-IDF models and save pickles |

---

## Recommender System

**Content-based filtering** using TF-IDF vectorisation:

### Feature engineering (Food)
```
description × 2 + category × 3 + ingredients × 2 + diet_tags + goal_tags + meal_time
```

### Feature engineering (Exercise)
```
description × 2 + category × 3 + muscles_targeted × 2 + goal_tags + level + instructions
```

### Personalised recommendations
1. Fetch all items the user has logged
2. Transform each into the TF-IDF vector space
3. Average vectors → user profile
4. Compute cosine similarity against all items
5. Return top-N items not already logged

### Cold-start fallback
New users (no logs) receive recommendations filtered by their declared `goal` and `fitness_level`.

---

## Evaluation Metrics

Available at `/recommender/metrics/` (staff only):

- **Precision@10** — fraction of top-10 recs that user actually engages with
- **Recall@10** — fraction of relevant items found in top-10
- **F1 Score** — harmonic mean of precision and recall
- **Diversity** — category spread in recommendations
- **Novelty** — fraction of recommendations the user hasn't seen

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
