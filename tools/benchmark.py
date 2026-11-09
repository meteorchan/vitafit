import os, random, time, django, json, numpy as np
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vitafit.settings_local"); django.setup()
from health.models import Food
from recommender.recommendation import get_food_combined_feature, _calculate_tfidf
from sklearn.metrics.pairwise import cosine_similarity
random.seed(1)
base = [get_food_combined_feature(f) for f in Food.objects.select_related("category")]
vocab = " ".join(base).split()
res = {}
for n in [12, 100, 500, 1000, 5000]:
    docs = base[:n] + [" ".join(random.sample(vocab, 60)) for _ in range(max(0, n - len(base)))]
    t0 = time.perf_counter(); m, v = _calculate_tfidf(docs); tr = time.perf_counter() - t0
    times = []
    for _ in range(30):
        user = random.sample(docs, 5)
        t0 = time.perf_counter()
        prof = np.asarray(v.transform(user).mean(axis=0))
        sim = cosine_similarity(prof, m).flatten(); sim.argsort()[::-1][:6]
        times.append(time.perf_counter() - t0)
    res[n] = (round(tr, 4), round(1000*float(np.mean(times)), 2), round(1000*float(np.max(times)), 2))
    print(n, res[n])
json.dump(res, open("/home/claude/ta/bench.json", "w"))
