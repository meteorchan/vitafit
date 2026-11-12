"""Pengukuran waktu algoritma (tanpa HTTP). Hasil: median dan p95 dalam milidetik."""
import os, random, time, json, platform, django, numpy as np
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vitafit.settings"); django.setup()
from health.models import Food
from recommender.recommendation import get_food_combined_feature, _calculate_tfidf
from sklearn.metrics.pairwise import cosine_similarity
random.seed(1)
base = [get_food_combined_feature(f) for f in Food.objects.select_related("category")]
vocab = " ".join(base).split()
st = lambda t: (round(float(np.median(t)), 2), round(float(np.percentile(t, 95)), 2))
res = {"env": {"python": platform.python_version(), "cpu": platform.processor() or platform.machine(), "cores": os.cpu_count()}}
for n in [100, 314, 876, 2000, 5000]:
    docs = base[:n] + [" ".join(random.sample(vocab, 60)) for _ in range(max(0, n - len(base)))]
    tr = []
    for _ in range(5):
        t0 = time.perf_counter(); m, v = _calculate_tfidf(docs); tr.append((time.perf_counter() - t0) * 1000)
    rec, full, single = [], [], []
    for _ in range(50):
        user = random.sample(docs, 5)
        t0 = time.perf_counter()
        prof = np.asarray(v.transform(user).mean(axis=0))
        sim = cosine_similarity(prof, m).flatten(); sim.argsort()[::-1][:6]
        rec.append((time.perf_counter() - t0) * 1000)
        i = random.randrange(n)
        t0 = time.perf_counter(); cosine_similarity(m)[i]; full.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter(); cosine_similarity(m[i], m).flatten(); single.append((time.perf_counter() - t0) * 1000)
    res[n] = {"train": st(tr), "rekomendasi": st(rec), "serupa_matriks_penuh": st(full), "serupa_satu_baris": st(single)}
    print(n, res[n])
json.dump(res, open(os.environ.get("BENCH_OUT", "bench.json"), "w"), indent=1)
