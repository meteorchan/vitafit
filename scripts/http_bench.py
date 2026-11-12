import re, time, json, statistics, requests, numpy as np
B="http://127.0.0.1:8000"
def session(email,pw):
    s=requests.Session(); r=s.get(B+"/sign-in/")
    tok=re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"',r.text).group(1)
    r=s.post(B+"/sign-in/",data={"email":email,"password":pw,"csrfmiddlewaretoken":tok},headers={"Referer":B+"/sign-in/"},allow_redirects=False)
    assert r.status_code==302, r.status_code
    return s
user=session("rina@vitafit.id","VitaFit#2026"); admin=session("admin@vitafit.id","Admin#2026")
pages=[("Beranda (rekomendasi personal, akun Rina)",user,"/"),
       ("Beranda cold-start (akun Baru)",session("baru@vitafit.id","VitaFit#2026"),"/"),
       ("Katalog makanan",user,"/food/"),
       ("Detail makanan + item serupa",user,"/food/resep-159-tahu-tempe-balado-masakan-sederhana/"),
       ("Detail olahraga + item serupa",user,"/exercise/cat_stretch/"),
       ("Data dashboard metrik (JSON, dari cache)",admin,"/recommender/metrics/data/?cohort=sim")]
N,W=50,5; out=[]
for name,s,path in pages:
    for _ in range(W): s.get(B+path)
    t=[]
    for _ in range(N):
        t0=time.perf_counter(); r=s.get(B+path); t.append((time.perf_counter()-t0)*1000); assert r.status_code==200,(path,r.status_code)
    out.append({"halaman":name,"path":path,"n":N,"median_ms":round(statistics.median(t),1),"p95_ms":round(float(np.percentile(t,95)),1),"max_ms":round(max(t),1)})
    print(out[-1])
json.dump(out,open("bukti_uji/kinerja_http.json","w"),indent=1)
