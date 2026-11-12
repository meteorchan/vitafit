"""
Uji ketahanan (robustness): ulangi pembangkitan data simulasi + evaluasi untuk banyak seed.
Setiap seed dijalankan di dalam transaksi yang di-rollback, sehingga data utama (seed 42) tidak berubah.

    python manage.py evaluate_seeds --from 1 --to 30 --output hasil_seed.json
"""
import json

import numpy as np
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Evaluasi ulang untuk banyak seed simulasi"

    def add_arguments(self, parser):
        parser.add_argument("--from", dest="start", type=int, default=1)
        parser.add_argument("--to", dest="end", type=int, default=30)
        parser.add_argument("--output", default="hasil_seed.json")
        parser.add_argument("--food-weights", default="{}", help='JSON, mis. {"goal_tags": 3}')
        parser.add_argument("--exercise-weights", default="{}")
        parser.add_argument("--ks", default="3,5,10", help="nilai K dipisah koma")

    def handle(self, *args, **o):
        from recommender.metrics import cohort_users
        from recommender.evaluation import evaluate

        ks = tuple(int(k) for k in o["ks"].split(","))
        rows = []
        for seed in range(o["start"], o["end"] + 1):
            with transaction.atomic():
                call_command("simulate_users", seed=seed, reset=True, stdout=open("/dev/null", "w"))
                users = list(cohort_users("sim"))
                row = {"seed": seed}
                for dom in ("food", "exercise"):
                    w = json.loads(o["food_weights"] if dom == "food" else o["exercise_weights"])
                    r = evaluate(dom, users, ks=ks, weights=w)
                    row[dom] = {"n_scored": r["n_scored"], "per_k": r["per_k"]}
                rows.append(row)
                transaction.set_rollback(True)

        summary = {}
        for dom in ("food", "exercise"):
            summary[dom] = {"mean_users_scored": float(np.mean([r[dom]["n_scored"] for r in rows]))}
            for k in (str(k) for k in ks):
                kk = int(k)
                for base in ("random", "popular"):
                    diff = [r[dom]["per_k"][kk]["cbf"]["hit"] - r[dom]["per_k"][kk][base]["hit"] for r in rows]
                    m, sd = float(np.mean(diff)), float(np.std(diff, ddof=1))
                    half = 2.045 * sd / np.sqrt(len(diff))   # t(0,975; df=29)
                    summary[dom][f"hit{k}_cbf_minus_{base}"] = {
                        "mean": round(m, 4), "ci95": [round(m - half, 4), round(m + half, 4)],
                        "seeds_cbf_better": int(sum(d > 0 for d in diff)), "seeds_equal": int(sum(d == 0 for d in diff)),
                        "seeds_cbf_worse": int(sum(d < 0 for d in diff))}
                for m_ in ("cbf", "popular", "random"):
                    for met in ("precision", "hit"):
                        summary[dom][f"{met}{k}_{m_}_mean"] = round(float(np.mean([r[dom]["per_k"][kk][m_][met] for r in rows])), 4)
        json.dump({"seeds": [o["start"], o["end"]], "summary": summary, "rows": rows},
                  open(o["output"], "w"), indent=1, default=str)
        self.stdout.write(json.dumps(summary, indent=1))
