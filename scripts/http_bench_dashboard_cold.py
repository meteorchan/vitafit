"""Mengukur endpoint data dashboard tanpa cache (cache Redis dihapus sebelum tiap permintaan)."""
import re,time,statistics,requests,redis,json,numpy as np
B="http://127.0.0.1:8000"; s=requests.Session(); r=s.get(B+"/sign-in/")
tok=re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"',r.text).group(1)
s.post(B+"/sign-in/",data={"email":"admin@vitafit.id","password":"Admin#2026","csrfmiddlewaretoken":tok},headers={"Referer":B+"/sign-in/"})
rc=redis.Redis.from_url("redis://127.0.0.1:6379/0"); t=[]
for _ in range(10):
    for k in rc.scan_iter("*metrics:*"): rc.delete(k)
    t0=time.perf_counter(); r=s.get(B+"/recommender/metrics/data/?cohort=sim"); t.append((time.perf_counter()-t0)*1000); assert r.status_code==200
out={"halaman":"Data dashboard metrik, tanpa cache (dihitung ulang)","n":10,"median_ms":round(statistics.median(t),1),"p95_ms":round(float(np.percentile(t,95)),1),"max_ms":round(max(t),1)}
print(out); d=json.load(open("bukti_uji/kinerja_http.json")); d.append(out); json.dump(d,open("bukti_uji/kinerja_http.json","w"),indent=1)
