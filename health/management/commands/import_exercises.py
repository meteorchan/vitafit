"""
Impor katalog olahraga dari dataset publik free-exercise-db (The Unlicense).

    python manage.py import_exercises [--file data/free-exercise-db/exercises.json] [--replace]

Pemetaan atribut:
  level     : beginner -> beginner, intermediate -> intermediate, expert -> advanced
  category  : dipakai apa adanya (strength, stretching, plyometrics, powerlifting, olympic weightlifting, strongman, cardio)
  muscles   : primaryMuscles + secondaryMuscles
  goal_tags : TIDAK ada di dataset; diturunkan dari category dengan aturan GOAL_RULES (heuristik peneliti)
  durasi    : TIDAK ada di dataset; durasi bawaan per kategori (DURATION)
  kalori    : estimasi = MET x 70 kg x durasi/60, MET dari 2024 Adult Compendium of Physical Activities
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from health.models import Exercise, ExerciseCategory

LEVEL_MAP = {"beginner": "beginner", "intermediate": "intermediate", "expert": "advanced"}
# Kode MET: 02054 (3,5), 02050 (6,0), 02101 (2,3), 02020 (7,5) - Herrmann et al. (2024)
MET = {"strength": 3.5, "powerlifting": 6.0, "olympic weightlifting": 6.0, "strongman": 6.0,
       "stretching": 2.3, "plyometrics": 7.5, "cardio": 7.5}
DURATION = {"stretching": 10, "plyometrics": 15, "cardio": 30}          # menit; lainnya 20
GOAL_RULES = {
    "strength": ["muscle_gain"], "powerlifting": ["muscle_gain"], "olympic weightlifting": ["muscle_gain", "energy"],
    "strongman": ["muscle_gain", "energy"], "stretching": ["flexibility", "stress_relief"],
    "plyometrics": ["weight_loss", "energy", "endurance"], "cardio": ["weight_loss", "endurance"],
}
REF_WEIGHT_KG = 70


def goal_tags(ex):
    tags = list(GOAL_RULES.get(ex["category"], []))
    if (ex.get("equipment") in (None, "body only")) and ex["category"] == "strength":
        tags.append("endurance")            # latihan beban tubuh dengan repetisi tinggi
    return ",".join(dict.fromkeys(tags))


def describe(ex):
    muscles = ", ".join(ex.get("primaryMuscles", []))
    sec = ", ".join(ex.get("secondaryMuscles", []))
    parts = [f"{ex['category'].title()} exercise"]
    if ex.get("mechanic"):
        parts.append(f"({ex['mechanic']}{', ' + ex['force'] if ex.get('force') else ''})")
    parts.append(f"using {ex.get('equipment') or 'no equipment'}")
    parts.append(f"that targets the {muscles}" if muscles else "")
    text = " ".join(p for p in parts if p) + "."
    if sec:
        text += f" Secondary muscles: {sec}."
    return text


class Command(BaseCommand):
    help = "Impor katalog olahraga dari free-exercise-db"

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(Path(settings.BASE_DIR) / "data" / "free-exercise-db" / "exercises.json"))
        parser.add_argument("--replace", action="store_true", help="hapus katalog olahraga lama (beserta log-nya)")

    @transaction.atomic
    def handle(self, *args, **o):
        data = json.load(open(o["file"], encoding="utf-8"))
        if o["replace"]:
            Exercise.objects.all().delete()
            ExerciseCategory.objects.all().delete()
        cats = {}
        n = 0
        for ex in data:
            cname = ex["category"].title()
            if cname not in cats:
                cats[cname], _ = ExerciseCategory.objects.get_or_create(name=cname)
            dur = DURATION.get(ex["category"], 20)
            kcal = round(MET.get(ex["category"], 3.5) * REF_WEIGHT_KG * dur / 60)
            muscles = ex.get("primaryMuscles", []) + [m for m in ex.get("secondaryMuscles", []) if m not in ex.get("primaryMuscles", [])]
            Exercise.objects.update_or_create(
                slug=slugify(ex["id"])[:255],
                defaults=dict(name=ex["name"], category=cats[cname], description=describe(ex),
                              instructions="\n".join(ex.get("instructions", [])),
                              level=LEVEL_MAP.get(ex.get("level"), "beginner"),
                              duration_minutes=dur, calories_burned=kcal,
                              muscles_targeted=",".join(muscles),
                              equipment_needed=ex.get("equipment") or "None",
                              goal_tags=goal_tags(ex)))
            n += 1
        self.stdout.write(self.style.SUCCESS(f"{n} olahraga diimpor ({len(cats)} kategori)"))
