"""
Jalankan seluruh evaluasi offline dan simpan hasilnya ke JSON (dapat dihitung ulang).

    python manage.py evaluate_recommender --cohort sim --output hasil_evaluasi.json

Isi: hasil utama K=3/5 (dan K=10 sebagai pembanding), detail per pengguna, ablation bobot goal_tags,
sensitivitas threshold item serupa, dan pemeriksaan filter diet/level.
"""
import json
import platform
import sys

import numpy as np
from django.core.management.base import BaseCommand
from django.db import connection

ABLATION = {
    "food": {
        "A_bawaan (goal x1)": {},
        "B_goal x2": {"goal_tags": 2},
        "C_goal x3": {"goal_tags": 3},
        "D_rata (semua x1)": {"description": 1, "category": 1, "ingredients": 1, "diet_tags": 1, "goal_tags": 1, "meal_time": 1},
    },
    "exercise": {
        "A_bawaan (goal x1)": {},
        "B_goal x2": {"goal_tags": 2},
        "C_goal x3": {"goal_tags": 3},
        "D_rata (semua x1)": {"description": 1, "category": 1, "muscles_targeted": 1, "goal_tags": 1, "level": 1, "instructions": 1},
    },
}


class Command(BaseCommand):
    help = "Evaluasi offline rekomendasi"

    def add_arguments(self, parser):
        parser.add_argument("--cohort", default="sim", choices=["sim", "all"])
        parser.add_argument("--output", default="hasil_evaluasi.json")

    def handle(self, *args, **o):
        from health.models import Food, Exercise
        from recommender.metrics import cohort_users, COHORTS
        from recommender.evaluation import evaluate, diversity_at_k, build_model
        from recommender.recommendation import _similar_items
        from recommender.constraints import food_allowed, allowed_levels
        from recommender.utils import get_user_food_recommendations, get_user_exercise_recommendations
        from accounts.models import User

        users = list(cohort_users(o["cohort"]))
        out = {"cohort": COHORTS[o["cohort"]], "n_accounts": len(users),
               "environment": {"python": sys.version.split()[0], "platform": platform.platform(),
                               "db": connection.vendor + " " + ".".join(map(str, connection.pg_version // 10000 and
                                     (connection.pg_version // 10000, connection.pg_version % 10000) or ()))
                               if connection.vendor == "postgresql" else connection.vendor},
               "main": {}, "ablation": {}, "threshold": {}, "constraints": {}}

        for dom in ("food", "exercise"):
            out["main"][dom] = evaluate(dom, users, ks=(3, 5, 10))
            out["main"][dom]["diversity_at_5"] = diversity_at_k(dom, users, 5)
            out["ablation"][dom] = {}
            for name, w in ABLATION[dom].items():
                r = evaluate(dom, users, ks=(3, 5, 10), weights=w)
                out["ablation"][dom][name] = {"weights": w, "per_k": {k: v["cbf"] for k, v in r["per_k"].items()},
                                              "top5_first_user": r["per_user"][0]["cbf_top5"] if r["per_user"] else []}

        # sensitivitas threshold item serupa (bobot bawaan)
        for dom, model in (("food", Food), ("exercise", Exercise)):
            mt, _ = build_model(dom)
            ids = mt[2]
            out["threshold"][dom] = {}
            for t in (0.1, 0.2, 0.3):
                counts = []
                for i in ids:
                    m, _v, idl = mt
                    from sklearn.metrics.pairwise import cosine_similarity
                    s = cosine_similarity(m[idl.index(i)], m).flatten()
                    counts.append(int(sum(1 for j, v in enumerate(s) if idl[j] != i and v >= t)))
                out["threshold"][dom][str(t)] = {"items_with_similar": int(sum(c > 0 for c in counts)),
                                                 "avg_similar": round(float(np.mean(counts)), 2), "n_items": len(ids)}
            # yang benar-benar tampil di aplikasi (0,2 lalu turun ke 0,1)
            shown = [len(_similar_items(i, mt, 0.2, 6)) for i in ids]
            out["threshold"][dom]["aplikasi"] = {"items_with_similar": int(sum(c > 0 for c in shown)),
                                                 "avg_shown": round(float(np.mean(shown)), 2)}

        # pemeriksaan filter: semua akun (termasuk demo) -> tidak boleh ada pelanggaran
        viol = {"food": 0, "exercise": 0}
        checked = 0
        for u in User.objects.all():
            for f in get_user_food_recommendations(u, 6):
                if not food_allowed(f, u.dietary_preference):
                    viol["food"] += 1
            for e in get_user_exercise_recommendations(u, 6):
                if e.level not in allowed_levels(u.fitness_level):
                    viol["exercise"] += 1
            checked += 1
        out["constraints"] = {"accounts_checked": checked, "violations": viol}

        with open(o["output"], "w") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False, default=str)
        for dom in ("food", "exercise"):
            m = out["main"][dom]
            self.stdout.write(f"[{dom}] dinilai {m['n_scored']}/{m['n_users']} pengguna, kandidat rata2 {m['avg_candidates']:.2f}")
            for k, v in m["per_k"].items():
                self.stdout.write(f"  K={k}: " + " | ".join(f"{mm} P={v[mm]['precision']} R={v[mm]['recall']} Hit={v[mm]['hit']}" for mm in v))
        self.stdout.write(f"Pelanggaran filter: {viol} dari {checked} akun")
        self.stdout.write(self.style.SUCCESS(f"Hasil disimpan ke {o['output']}"))
