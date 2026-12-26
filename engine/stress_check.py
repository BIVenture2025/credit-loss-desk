"""The slider results worked out again from the October 2026 loans, without the Loan Year table. python3 stress_check.py ../data"""
import csv, json, math, os, sys
import settings as S
D = sys.argv[1]; R = lambda n: list(csv.DictReader(open(os.path.join(D, n), encoding="utf-8"))); L = {r["Loan"]: r for r in R("loan.csv")}; M = R("month.csv"); last = M[-1]["Month End"]; now = float(M[-1]["Unemployment Rate"]); mdl = json.load(open(os.path.join(D, "model.json")))
rows = [r for r in R("loan_month.csv") if r["Month End"] == last]
def run(rise, fall, w):
    o = {k: v["weight"] for k, v in S.SCENARIOS.items()}; W = {k: (w if k == "Worse" else v * (1 - w) / (1 - o["Worse"])) for k, v in o.items()}; tot = 0; mv = 0; mb = 0
    for r in rows:
        P = S.PRODUCTS[r["Product"]]; l = L[r["Loan"]]; i = float(l["Yearly Rate"]); p = float(r["Default Chance"]); p0 = float(l["Default Chance At Start"]); bal = float(r["Balance"]); left = int(r["Months Left"]); st = int(r["Stage"])
        up = {k: math.exp(P["beta"] * (now + v["du"] + rise - mdl["u_ref"])) for k, v in S.SCENARIOS.items()}
        if st == 1 and 1 - (1 - p) ** sum(W[k] * up[k] for k in W) >= max(S.SICR_RATIO * p0, p0 + S.SICR_ADD): st = 2; mv += 1; mb += bal
        for k, v in S.SCENARIOS.items():
            loss = P["lgd"] if P["security"] == "None" else max(P["floor"], 1 - float(r["Security Value"]) * (1 + ((v["dp"] - fall) if P["security"] == "Property" else 0)) * (1 - P["cost"]) / (1 + i) ** P["sell"] / max(bal, 1))
            if st == 3: tot += W[k] * bal * loss; continue
            a, y = 1.0, 0
            while y * 12 < left and (st == 2 or y == 0):
                m = min(12, left - 12 * y); mid = 12 * y + m / 2; own = S.FADE[y] if y < 3 else 0; h = -(own * math.log(1 - p) + (1 - own) * math.log(1 - mdl["long_run"][r["Product"]])) * m / 12 * (up[k] if y < 3 else 1)
                g = 1 + i / 12; owed = bal + S.CCF * float(r["Unused Limit"]) if r["Product"] == "SME revolving credit" else bal * (g ** left - g ** mid) / (g ** left - 1)
                b = a * math.exp(-h); tot += W[k] * owed / (1 + i) ** (mid / 12) * (a - b) * loss; a = b; y += 1
    return round(tot, 2), mv, round(mb, 2)
for c in ((0, 0, .25), (2, .2, .25), (4, .4, .5), (0, .3, .25), (1, 0, 1), (0, 0, 0)): print(c, *run(*c))
