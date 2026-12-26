"""Put the model and the report into your own Power BI workspace, refresh, and run DAX there. Windows, after `az login`.
Set W to your workspace id first.
deploy.py model | refresh | report | dax ../checks/facts.dax"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request
W = "<your-workspace-id>"; H = os.path.dirname(os.path.abspath(__file__)); N = "P47_CreditLossDesk"; R = os.path.join(H, "..", "report"); ST = os.path.join(H, "deploy_state.json"); PB = "https://analysis.windows.net/powerbi/api"; FB = "https://api.fabric.microsoft.com"; _T = {}
def tok(r):
    if r not in _T: _T[r] = json.loads(subprocess.run(["az.cmd", "account", "get-access-token", "--resource", r, "-o", "json"], capture_output=True, text=True, creationflags=0x08000000, timeout=90).stdout)["accessToken"]
    return _T[r]
def call(m, u, b=None, r=FB):
    q = urllib.request.Request(u, method=m, data=None if b is None else json.dumps(b).encode()); q.add_header("Authorization", "Bearer " + tok(r)); q.add_header("Content-Type", "application/json")
    for n in range(4):
        try:
            with urllib.request.urlopen(q, timeout=170) as x: return x.status, dict(x.headers), x.read().decode("utf-8-sig")
        except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
        except (urllib.error.URLError, ConnectionError) as e:  # a dropped connection: every call here is safe to repeat
            if n == 3: raise
            print("connection dropped, again:", str(e)[:80]); time.sleep(3)
F = f"{FB}/v1/workspaces/{W}"; G = f"https://api.powerbi.com/v1.0/myorg/groups/{W}"
S = json.load(open(ST)) if os.path.exists(ST) else {}
def save(): json.dump(S, open(ST, "w"), indent=1)
def wait(s, h, b):
    print("http", s, b[:500])
    while s == 202 and h.get("Location"):
        time.sleep(4); s2, h2, b2 = call("GET", h["Location"]); x = json.loads(b2 or "{}").get("status"); print(" ", x)
        if x in ("Succeeded", "Failed") or s2 >= 400:
            if x != "Succeeded": print(b2[:1500]); sys.exit(1)
            return
    if s >= 400: sys.exit(1)
def parts(folder, over=None):
    o = []
    for r, _, fs in os.walk(folder):
        for f in fs:
            p = os.path.join(r, f); key = os.path.relpath(p, folder).replace(os.sep, "/")
            if key.startswith(".pbi"): continue
            raw = (over or {}).get(key) or open(p, "rb").read(); o.append({"path": key, "payload": base64.b64encode(raw).decode(), "payloadType": "InlineBase64"})
    return o
def put(kind, folder, key, over=None):
    ps = parts(folder, over); print(kind, len(ps), "parts"); ex = [x for x in json.loads(call("GET", f"{F}/{kind}")[2])["value"] if x["displayName"] == N]
    if ex: wait(*call("POST", f"{F}/{kind}/{ex[0]['id']}/updateDefinition", {"definition": {"parts": ps}}))
    else: wait(*call("POST", f"{F}/{kind}", {"displayName": N, "description": "Credit Loss Desk. Made-up loans of an invented lender.", "definition": {"parts": ps}}))
    S[key] = [x for x in json.loads(call("GET", f"{F}/{kind}")[2])["value"] if x["displayName"] == N][0]["id"]; save(); print(key, S[key])
a = sys.argv[1]
if a == "model": put("semanticModels", os.path.join(R, N + ".SemanticModel"), "model"); print(call("GET", f"{G}/datasets/{S['model']}/datasources", None, PB)[2][:700])
if a == "report":
    d = json.load(open(os.path.join(R, N + ".Report", "definition.pbir"), encoding="utf-8")); d["datasetReference"] = {"byConnection": {"connectionString": "semanticmodelid=" + S["model"]}}
    put("reports", os.path.join(R, N + ".Report"), "report", {"definition.pbir": json.dumps(d).encode()}); print(call("GET", f"{G}/reports/{S['report']}", None, PB)[2][:600])
if a == "refresh":
    s, h, b = call("POST", f"{G}/datasets/{S['model']}/refreshes", {"notifyOption": "NoNotification"}, PB); print("refresh", s, b[:400])
    if s >= 400: sys.exit(1)
    for _ in range(70):
        time.sleep(6); r = json.loads(call("GET", f"{G}/datasets/{S['model']}/refreshes?$top=1", None, PB)[2])["value"]
        if r and r[0]["status"] != "Unknown": print(json.dumps(r[0])[:1500]); sys.exit(0 if r[0]["status"] == "Completed" else 1)
if a == "dax":
    for f in sys.argv[2:]:
        s, h, b = call("POST", f"{G}/datasets/{S['model']}/executeQueries", {"queries": [{"query": open(os.path.join(H, f), encoding="utf-8").read()}], "serializerSettings": {"includeNulls": True}}, PB); print("http", s, b[:400] if s >= 400 else "")
        if s >= 400: sys.exit(1)
        rows = json.loads(b)["results"][0]["tables"][0]["rows"]; json.dump(rows, open(os.path.join(H, f[:-4] + "_result.json"), "w"), indent=1); print(f, "rows", len(rows), json.dumps(rows[0])[:300])
