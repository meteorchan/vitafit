import re, requests
B="http://127.0.0.1:8000"
def tok(s,url): return re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', s.get(B+url).text).group(1)
def login(s,email,pw,nxt=None):
    u="/sign-in/"+(f"?next={nxt}" if nxt else "")
    return s.post(B+u,data={"email":email,"password":pw,"csrfmiddlewaretoken":tok(s,u)},headers={"Referer":B+u},allow_redirects=False)
out=[]
def log(k,v): out.append(f"{k}: {v}"); print(out[-1])
s=requests.Session(); r=login(s,"rina@vitafit.id","VitaFit#2026","//evil.com")
log("BB-08 login ?next=//evil.com", f"HTTP {r.status_code} Location={r.headers.get('Location')}")
s2=requests.Session(); r=login(s2,"rina@vitafit.id","VitaFit#2026","https://evil.com/x")
log("BB-08 login ?next=https://evil.com/x", f"HTTP {r.status_code} Location={r.headers.get('Location')}")
slug="grilled-salmon-with-broccoli"
for val in ["-5","abc","nan","9999"]:
    u=f"/food/{slug}/"; t=tok(s,u)
    r=s.post(B+f"/food/{slug}/log",data={"servings":val,"csrfmiddlewaretoken":t},headers={"Referer":B+u},allow_redirects=False)
    log(f"BB-26 log servings={val}", f"HTTP {r.status_code} Location={r.headers.get('Location')}")
r=s.get(B+"/food/?category=abc"); log("BB-26 katalog category=abc", f"HTTP {r.status_code}")
u=f"/food/{slug}/"; t=tok(s,u)
r=s.post(B+f"/food/{slug}/rate",data={"rating":"x","review":"","csrfmiddlewaretoken":t},headers={"Referer":B+u},allow_redirects=False)
log("BB-26 rating=x", f"HTTP {r.status_code}")
s3=requests.Session(); codes=[]
for i in range(7): codes.append(login(s3,"uji-lockout@vitafit.id","salah").status_code)
log("BB-25 7x login gagal berturut-turut", codes)
open("bukti_uji/keamanan_sesudah.txt","w").write("\n".join(out)+"\n")
