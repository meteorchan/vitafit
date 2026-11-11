"""
Protokol evaluasi offline rekomendasi (revisi November 2026).

Satuan analisis : satu pengguna, dievaluasi terpisah untuk domain makanan dan olahraga.
Split           : log tiap pengguna diurutkan menurut (logged_at, id); 80% pertama = data latih, sisanya = data uji.
Tujuan evaluasi : MENEMUKAN ITEM BARU. Ground truth G = item pada data uji yang belum ada di data latih.
                  Item berulang (sudah ada di data latih) dilaporkan terpisah karena sistem sengaja tidak
                  merekomendasikan ulang item yang sudah dicatat.
Kandidat C      : item yang lolos filter pengguna (diet / level) dan belum ada di data latih. Ketiga metode
                  (CBF, populer, acak) memilih dari C yang sama.
Baseline populer: frekuensi item pada DATA LATIH seluruh pengguna dalam kohort (tanpa data uji).
Baseline acak   : nilai harapan matematis untuk pemilihan K item acak dari C (tanpa simulasi acak).
Metrik @K       : hits = |Rek_K ∩ G|; Precision@K = hits/K; Recall@K = hits/|G|; HitRate@K = 1 jika hits > 0.
                  Pengguna dengan |G| = 0 tidak dihitung pada rata-rata (jumlahnya dilaporkan).
"""
from collections import Counter
from dataclasses import dataclass, field
from math import comb
from typing import Callable, Dict, List, Optional

import numpy as np

from health.models import Food, Exercise, FoodLog, ExerciseLog
from .constraints import allowed_food_ids, allowed_exercise_ids
from .recommendation import (_calculate_tfidf, get_food_combined_feature, get_exercise_combined_feature,
                             rank_by_profile, food_weights, exercise_weights)

TRAIN_RATIO = 0.8


@dataclass
class Case:
    user_id: int
    label: str
    train: List = field(default_factory=list)          # objek item pada data latih (urut waktu, boleh berulang)
    train_ids: set = field(default_factory=set)
    test_ids: List[int] = field(default_factory=list)   # id item data uji (boleh berulang)
    candidates: set = field(default_factory=set)
    ground_truth: set = field(default_factory=set)      # item baru pada data uji yang ada di kandidat
    repeat_test: int = 0                                # jumlah log uji yang mengulang item data latih


DOMAINS = {
    "food": dict(model=Food, log=FoodLog, fk="food", allowed=allowed_food_ids,
                 feature=get_food_combined_feature, weights=food_weights),
    "exercise": dict(model=Exercise, log=ExerciseLog, fk="exercise", allowed=allowed_exercise_ids,
                     feature=get_exercise_combined_feature, weights=exercise_weights),
}


def split_logs(logs, ratio=TRAIN_RATIO):
    n_train = int(len(logs) * ratio)
    return logs[:n_train], logs[n_train:]


def build_cases(domain: str, users) -> List[Case]:
    d = DOMAINS[domain]
    cases = []
    for u in users:
        logs = list(d["log"].objects.filter(user=u).select_related(f"{d['fk']}__category").order_by("logged_at", "id"))
        if len(logs) < 2:
            continue
        train, test = split_logs(logs)
        if not test:
            continue
        c = Case(user_id=u.id, label=u.first_name or u.email)
        c.train = [getattr(l, d["fk"]) for l in train]
        c.train_ids = {i.id for i in c.train}
        c.test_ids = [getattr(l, f"{d['fk']}_id") for l in test]
        c.candidates = d["allowed"](u) - c.train_ids
        c.ground_truth = (set(c.test_ids) - c.train_ids) & c.candidates
        c.repeat_test = sum(1 for t in c.test_ids if t in c.train_ids)
        cases.append(c)
    return cases


def build_model(domain: str, weights: Optional[Dict[str, int]] = None):
    """Model TF-IDF dalam memori (hanya dari konten item, tanpa data log -> tidak ada kebocoran data uji)."""
    d = DOMAINS[domain]
    w = {**d["weights"](), **(weights or {})}
    items = list(d["model"].objects.select_related("category").order_by("id"))
    feat = lambda it: d["feature"](it, w)
    matrix, vectorizer = _calculate_tfidf([feat(i) for i in items])
    return (matrix, vectorizer, [i.id for i in items]), feat


def recommend_cbf(case: Case, model_tuple, feature_fn, k: int) -> List[int]:
    return [i for i, _ in rank_by_profile(case.train, model_tuple, feature_fn, k, case.candidates)]


def popularity_from_train(cases: List[Case]) -> Counter:
    cnt = Counter()
    for c in cases:
        cnt.update(i.id for i in c.train)
    return cnt


def recommend_popular(case: Case, pop: Counter, k: int) -> List[int]:
    return sorted(case.candidates, key=lambda i: (-pop.get(i, 0), i))[:k]


def _score(rec: List[int], g: set, k: int):
    hits = len(set(rec) & g)
    return hits / k, hits / len(g), 1.0 if hits else 0.0


def _random_expected(case: Case, k: int):
    n, g = len(case.candidates), len(case.ground_truth)
    kk = min(k, n)
    exp_hits = kk * g / n if n else 0.0
    p_hit = 1 - (comb(n - g, kk) / comb(n, kk)) if n and kk else 0.0
    return exp_hits / k, exp_hits / g, p_hit


def evaluate(domain: str, users, ks=(3, 5, 10), weights=None) -> Dict:
    cases = build_cases(domain, users)
    model_tuple, feat = build_model(domain, weights)
    pop = popularity_from_train(cases)
    scored = [c for c in cases if c.ground_truth]
    out = {"n_users": len(cases), "n_scored": len(scored),
           "n_test_logs": sum(len(c.test_ids) for c in cases),
           "n_repeat_test_logs": sum(c.repeat_test for c in cases),
           "avg_candidates": float(np.mean([len(c.candidates) for c in cases])) if cases else 0.0,
           "avg_ground_truth": float(np.mean([len(c.ground_truth) for c in scored])) if scored else 0.0,
           "per_k": {}, "per_user": []}
    for k in ks:
        res = {m: {"precision": [], "recall": [], "hit": []} for m in ("cbf", "popular", "random")}
        for c in scored:
            for m, (p, r, h) in (("cbf", _score(recommend_cbf(c, model_tuple, feat, k), c.ground_truth, k)),
                                 ("popular", _score(recommend_popular(c, pop, k), c.ground_truth, k)),
                                 ("random", _random_expected(c, k))):
                res[m]["precision"].append(p); res[m]["recall"].append(r); res[m]["hit"].append(h)
        out["per_k"][k] = {m: {met: round(float(np.mean(v)), 4) if v else None for met, v in d.items()}
                           for m, d in res.items()}
    for c in cases:
        rec5 = recommend_cbf(c, model_tuple, feat, 5)
        out["per_user"].append({"user": c.label, "user_id": c.user_id, "candidates": len(c.candidates),
                                "ground_truth": sorted(c.ground_truth), "repeat_test": c.repeat_test,
                                "test_logs": len(c.test_ids), "cbf_top5": rec5,
                                "hits_at_3": len(set(rec5[:3]) & c.ground_truth),
                                "hits_at_5": len(set(rec5) & c.ground_truth)})
    return out


def diversity_at_k(domain: str, users, k=5, weights=None) -> Optional[float]:
    """Rata-rata jumlah kategori unik / jumlah item yang direkomendasikan (top-K dari seluruh riwayat)."""
    d = DOMAINS[domain]
    model_tuple, feat = build_model(domain, weights)
    cat = dict(d["model"].objects.values_list("id", "category_id"))
    vals = []
    for u in users:
        logged = list(d["model"].objects.filter(logs__user=u).distinct().select_related("category"))
        rec = [i for i, _ in rank_by_profile(logged, model_tuple, feat, k, d["allowed"](u))]
        if rec:
            vals.append(len({cat[i] for i in rec}) / len(rec))
    return round(float(np.mean(vals)), 4) if vals else None


def dashboard_report(users, ks=(3, 5)) -> Dict:
    """Ringkasan untuk dashboard staf (kohort = pengguna yang diberikan; label kohort ditampilkan di halaman)."""
    rep = {}
    for dom in ("food", "exercise"):
        r = evaluate(dom, users, ks=ks)
        rep[dom] = {"users_evaluated": r["n_scored"], "users_with_logs": r["n_users"],
                    "avg_candidates": round(r["avg_candidates"], 2),
                    "repeat_share": round(r["n_repeat_test_logs"] / r["n_test_logs"], 4) if r["n_test_logs"] else None,
                    "per_k": r["per_k"]}
    rep["food"]["diversity_at_5"] = diversity_at_k("food", users, 5)
    return rep
