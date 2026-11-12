"""
Metrik evaluasi untuk dashboard staf. Semua perhitungan memakai protokol di recommender/evaluation.py
(tanpa data leakage, kandidat sama untuk semua metode, ground truth = item baru).

Kohort:
  sim  -> hanya akun simulasi (email berakhiran @sim.vitafit.id); dipakai untuk hasil utama laporan
  all  -> semua akun yang memiliki minimal 2 log (termasuk akun demo / pengguna nyata)
"""
from accounts.models import User
from .evaluation import dashboard_report

SIM_SUFFIX = "@sim.vitafit.id"
COHORTS = {
    "sim": "Akun simulasi (seed 42)",
    "all": "Semua akun dengan minimal 2 log",
}


def cohort_users(cohort: str):
    qs = User.objects.order_by("id")
    if cohort == "sim":
        return qs.filter(email__endswith=SIM_SUFFIX)
    return qs


def generate_report(cohort: str = "sim", ks=(3, 5, 10)):
    if cohort not in COHORTS:
        cohort = "sim"
    rep = dashboard_report(cohort_users(cohort), ks=ks)
    rep["cohort"] = {"key": cohort, "label": COHORTS[cohort]}
    rep["ks"] = list(ks)
    return rep
