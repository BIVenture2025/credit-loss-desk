"""Second calculation, written apart from build_data.py: plain Python, loan by loan, year by year, from the CSV files and settings only.
    python3 recount.py ../data [--fault balance|weight|stage|movement]     exit 1 when anything differs
Checks default chance, stage, allowance, the movement, the journal and the settled loans."""
import csv, json, math, os, sys
from collections import defaultdict
import settings as S
D = sys.argv[1]; FAULT = sys.argv[sys.argv.index("--fault") + 1] if "--fault" in sys.argv else None
R = lambda n: list(csv.DictReader(open(os.path.join(D, n), encoding="utf-8")))
loans = {r["Loan"]: r for r in R("loan.csv")}; months = R("month.csv"); mdl = json.load(open(os.path.join(D, "model.json"))); U = {m["Month End"]: float(m["Unemployment Rate"]) for m in months}; order = [m["Month End"] for m in months]
src = {r["date"][:7]: float(r["u_rate"]) for r in R("lfs_month.csv")}
bad = []; n = defaultdict(int)
for m in order:
    n["unemployment months"] += 1
    if src[m[:7]] != U[m]: bad.append(("unemployment", m, U[m], src[m[:7]]))
c = mdl["coef"]; sig = lambda z: 1 / (1 + math.exp(-z)); clip = lambda p: min(max(p, .0003), .95)
def chance(product, rating, late, worst, used):
    z = mdl["intercept"] + c["Rating"] * rating + (c["1 to 30 days late"] if late == 1 else 0) + (c["31 to 60 days late"] if late == 2 else 0) + (c["61 to 90 days late"] if late >= 3 else 0) + c["Worst late step in 6 months"] * max(worst - late, 0)
    if product == "SME revolving credit": z += c["Limit used"] * (used - .5)
    return clip(sig(z + c.get(product, 0)))
hist = defaultdict(dict); snap = R("loan_month.csv")
if FAULT == "balance": snap[70000]["Balance"] = str(float(snap[70000]["Balance"]) * 1.01)
if FAULT == "stage": x = next(r for r in snap if r["Month End"] == order[-1] and r["Stage"] == "2"); x["Stage"] = "1"
sc = {k: dict(v) for k, v in S.SCENARIOS.items()}
if FAULT == "weight": sc["Worse"]["weight"], sc["Base"]["weight"] = .30, .55
total = defaultdict(float); worst_gap = 0
for r in snap:
    P = S.PRODUCTS[r["Product"]]; L = loans[r["Loan"]]; m = r["Month End"]; late, rating = int(r["Late Step"]), int(r["Rating"]); bal, unused = float(r["Balance"]), float(r["Unused Limit"]); i = float(L["Yearly Rate"])
    p = chance(r["Product"], rating, min(late, 3), int(r["Worst Late Step"]), float(r["Limit Used"])); n["default chances"] += 1
    if abs(p - float(r["Default Chance"])) > 2e-6: bad.append(("default chance", r["Loan"], m, p, r["Default Chance"]))
    p = float(r["Default Chance"]); p0 = float(L["Default Chance At Start"]); up = lambda s: math.exp(P["beta"] * (U[m] + s["du"] - mdl["u_ref"]))
    mean_up = sum(s["weight"] * up(s) for s in sc.values())
    trip = 1 - (1 - p) ** mean_up >= max(S.SICR_RATIO * p0, p0 + S.SICR_ADD) - 1e-9 or late >= 2 or rating - int(L["Rating At Start"]) >= S.SICR_NOTCH
    k = order.index(m); hist[r["Loan"]][k] = trip
    why = 1 if late == 4 else 2 if late >= 2 else 3 if rating - int(L["Rating At Start"]) >= S.SICR_NOTCH else 4 if trip else 5
    stage = 3 if late == 4 else 2 if trip or any(hist[r["Loan"]].get(k - b) for b in range(1, S.PROBATION + 1)) else 1; n["stages"] += 1
    if stage != int(r["Stage"]): bad.append(("stage", r["Loan"], m, stage, r["Stage"]))
    n["reasons"] += 1
    if (why if stage > 1 else 0) != int(r["Reason Order"]): bad.append(("reason", r["Loan"], m, why, r["Reason Order"]))
    stage = int(r["Stage"]); left = int(r["Months Left"]); val = 0.0
    for s in sc.values():
        if P["security"] == "None": loss = P["lgd"]
        else:
            sale = float(r["Security Value"]) * (1 + (s["dp"] if P["security"] == "Property" else 0)) * (1 - P["cost"]) / (1 + i) ** P["sell"]; loss = max(P["floor"], 1 - sale / max(bal, 1))
        if stage == 3: val += s["weight"] * bal * loss; continue
        alive, y = 1.0, 0
        while y * 12 < left and (stage == 2 or y == 0):
            mth = min(12, left - 12 * y); mid = 12 * y + mth / 2; own = S.FADE[y] if y < 3 else 0
            rate = -(own * math.log(1 - p) + (1 - own) * math.log(1 - mdl["long_run"][r["Product"]])) * mth / 12 * (up(s) if y < S.SHOCK_YEARS else 1)
            if r["Product"] == "SME revolving credit": owed = bal + S.CCF * unused
            else: g = 1 + i / 12; owed = bal * (g ** left - g ** mid) / (g ** left - 1)
            after = alive * math.exp(-rate); val += s["weight"] * owed / (1 + i) ** (mid / 12) * (alive - after) * loss; alive = after; y += 1
    n["allowances"] += 1; gap = abs(val - float(r["Allowance"])); worst_gap = max(worst_gap, gap); total[m] += float(r["Allowance"])
    if gap > .5: bad.append(("allowance", r["Loan"], m, round(val, 2), r["Allowance"]))
mv = R("movement.csv")
if FAULT == "movement": mv = mv[:50000] + mv[50001:]
by = defaultdict(float); wo = defaultdict(float)
for r in mv:
    by[r["Month End"]] += float(r["Amount"]); wo[r["Month End"]] += float(r["Amount"]) if r["Cause Order"] == "9" else 0
for a, b in zip(order, order[1:]):
    n["movements closed"] += 1; gap = total[b] - total[a] - by[b]
    if abs(gap) > .05: bad.append(("movement", b, round(gap, 2)))
st = defaultdict(float)
for r in R("settled.csv"): st[r["Month End"]] -= float(r["Written Off"]); n["settled loans"] += 1
for m in order[1:]:
    if abs(st[m] - wo[m]) > .05: bad.append(("write-off", m, st[m], wo[m]))
jan = {r["Loan"]: r["Stage"] for r in snap if r["Month End"] == order[25]}
for k, l in loans.items():
    n["stages in December"] += 1; d = l["Stage Last December"]
    if (f"Stage {jan[k]}" if k in jan else None) != (d if d.startswith("Stage") else None): bad.append(("december", k, d, jan.get(k)))
now = {r["Loan"]: r for r in snap if r["Month End"] == order[-1]}; watch = {w["Loan"]: w for w in R("watch.csv")}
for k, r in now.items():
    if r["Stage"] == "3": continue
    L = loans[k]; P = S.PRODUCTS[r["Product"]]; up = sum(s["weight"] * math.exp(P["beta"] * (U[order[-1]] + s["du"] - mdl["u_ref"])) for s in S.SCENARIOS.values()); p, p0 = float(r["Default Chance"]), float(L["Default Chance At Start"])
    signs = (int(r["Late Step"]) > 0) + (int(r["Rating"]) - int(L["Rating At Start"]) >= 2) + (float(r["Limit Used"]) >= S.WATCH_LIMIT) + (1 - (1 - p) ** up >= max(S.SICR_RATIO * p0, p0 + S.SICR_ADD) - 1e-9); n["watch tests"] += 1
    if signs != int(watch.get(k, {"Signs": 0})["Signs"]): bad.append(("watch", k, signs, watch.get(k)))
print("[scan]", dict(n), "largest gap in one allowance RM %.4f" % worst_gap, "| October 2026 allowance RM %.2f" % total[order[-1]])
print("FAIL" if bad else "PASS", len(bad), "differences"); [print("  ", b) for b in bad[:4]]; sys.exit(bool(bad))
