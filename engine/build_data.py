"""Makes the loan book of Seri Lembayung Credit (invented), fits the default model and works out the MFRS 9 allowance for 36 month ends.
    python3 build_data.py --unemployment lfs_month.csv --out ../data
Real input: monthly unemployment rate, Department of Statistics Malaysia (OpenDOSM), CC BY 4.0. Everything else is made up."""
import argparse, calendar, csv, json, os
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
import settings as S

ap = argparse.ArgumentParser(); ap.add_argument("--unemployment", required=True); ap.add_argument("--out", required=True); A = ap.parse_args()
rng = np.random.default_rng(S.SEED); T = len(S.MONTHS); PN = list(S.PRODUCTS); PP = [S.PRODUCTS[p] for p in PN]
end = lambda y, m: f"{y}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
MONTH_END = [end(*x) for x in S.MONTHS]
U = {r["date"][:7]: float(r["u_rate"]) for r in csv.DictReader(open(A.unemployment))}
u = np.array([U[f"{y}-{m:02d}"] for y, m in S.MONTHS])          # fails if a month is not published
u_ref = float(np.mean(u[list(S.TRAIN)]))
arr = lambda k: np.array([p[k] for p in PP], dtype=float)
beta, cost, floor, sell, lgd0, rate_p, prepay, risk = (arr(k) for k in ("beta", "cost", "floor", "sell", "lgd", "rate", "prepay", "risk"))
SECURED = np.array([p["security"] != "None" for p in PP]); PROPERTY = np.array([p["security"] == "Property" for p in PP])

# ------------------------------------------------------------------ 1. loans
new_per_month = 62
prod, start = [], []
for i, p in enumerate(PP):
    prod += [i] * p["start"]; start += [-99] * p["start"]
for t in range(1, T):
    k = rng.poisson(new_per_month); prod += list(rng.choice(len(PP), k, p=arr("share"))); start += [t] * k
prod, start = np.array(prod), np.array(start); N = len(prod)
med, sig = arr("med")[prod], arr("sig")[prod]
principal = np.round(med * np.exp(sig * rng.normal(size=N)) / 1000) * 1000
principal = np.clip(principal, 5000, 9e6)
lo, hi = np.array([p["term"][0] for p in PP])[prod], np.array([p["term"][1] for p in PP])[prod]
term = (rng.integers(0, 1000, N) / 1000 * (hi - lo) + lo).astype(int) // 12 * 12
rate = np.round(rate_p[prod] + rng.normal(0, 0.005, N), 4)
age0 = np.where(start < 0, (rng.random(N) * 0.6 * term).astype(int), 0)     # months already on the book at the first month end
rev = prod == 4; term[rev] = 12 * 30; age0[rev & (start < 0)] = rng.integers(1, 60, (rev & (start < 0)).sum())
r_m = rate / 12
sched = lambda n: principal * ((1 + r_m) ** term - (1 + r_m) ** n) / ((1 + r_m) ** term - 1)
ltv0 = np.where(prod == 0, np.clip(rng.normal(0.76, 0.12, N), 0.35, 0.95), np.where(prod == 1, np.clip(rng.normal(0.85, 0.07, N), 0.55, 0.95), np.clip(rng.normal(0.80, 0.25, N), 0.4, 1.6)))
coll0 = np.where(SECURED[prod], principal / ltv0, 0.0)
REG = ["Klang Valley", "Johor", "Penang", "Perak", "Sabah and Sarawak", "Other states"]
region = rng.choice(6, N, p=[.38, .17, .13, .09, .12, .11])
SEC = ["Household", "Retail trade", "Manufacturing", "Construction", "Food and drink", "Transport", "Services"]
sector = np.where(prod >= 3, rng.choice([1, 2, 3, 4, 5, 6], N, p=[.24, .19, .16, .13, .11, .17]), 0)
# borrowers: business loans share borrowers now and then, so the book has some names with several loans
bor = np.arange(N); biz = np.flatnonzero(prod >= 3)
for i in biz[1:]:
    if rng.random() < 0.22:
        j = rng.choice(biz[biz < i]) if (biz < i).any() else i
        bor[i] = bor[j]; region[i], sector[i] = region[j], sector[j]
_, bor = np.unique(bor, return_inverse=True)

# ------------------------------------------------------------------ 2. payment behaviour, month by month
q = np.clip(rng.normal(3.7, 1.15, N), 1, 7.2)                               # true quality, 1 best to 8 worst; never written out
grade0 = np.clip(np.round(q + rng.normal(0, 0.35, N)), 1, 8).astype(int); grade = grade0.copy()
PHI = 0.082                                                                 # share of late starts that end over 90 days late, from the roll rates below
ROLL = np.array([[0, 0, 0, 0, 0], [.66, .14, .20, 0, 0], [.32, .14, .16, .38, 0], [.16, .06, .10, .12, .56]])
late = np.zeros(N, int); hist = np.zeros((N, 6), int); s3m = np.zeros(N, int); alive = start < 0
paid = age0.astype(float).copy(); util = np.clip(rng.normal(0.52, 0.13, N), .1, .98); limit = np.where(rev, principal, 0.0)
bal = np.where(rev, principal * util, sched(paid))
hp_age = age0.astype(float).copy(); price = 1.0; closed = np.full(N, 99); how = np.full(N, "", dtype=object); written = np.zeros(N); recovered = np.zeros(N)
snap = {k: np.full((T, N), np.nan) for k in ("bal", "undrawn", "late", "grade", "worst6", "util", "coll", "left", "on", "s3m")}
gpd = np.log(np.array(S.GRADE_PD) / (1 - np.array(S.GRADE_PD)))
WARM = 24                                                                   # months played before the first month end, so the book starts with late and impaired loans
for t in range(-WARM, T):
    if t > -WARM:
        price *= 1 + 0.022 / 12
        # the planted story: from November 2025 small businesses on revolving credit weaken, retail traders most
        drift = np.zeros(N)
        if t >= 24:
            drift = np.where(rev, 0.02, 0) + np.where(rev & (sector == 1), 0.07, 0) + np.where((prod == 3) & (sector == 1), 0.05, 0)
        q = np.clip(q + rng.normal(0, 0.075, N) + drift, 1, 8)
        lo_ = np.interp(q, np.arange(1, 9), gpd); pd_true = 1 / (1 + np.exp(-lo_)) * risk[prod] * np.exp(beta[prod] * (u[max(t, 0)] - u_ref))
        if t >= 24: pd_true = pd_true * np.where(rev, 2.6, 1) * np.where(rev & (sector == 1), 2.6, 1)      # some of the strain shows in late payments before ratings move
        a = -np.log(1 - np.clip(pd_true, 0, .6)) / 12 / PHI
        go = alive & (start != t)
        r = rng.random(N); nl = late.copy()
        nl[go & (late == 0) & (r < a)] = 1
        for b in (1, 2, 3):
            idx = go & (late == b); cum = np.cumsum(ROLL[b]); nl[idx] = np.searchsorted(cum, r[idx] * cum[-1], side="right")
        d = go & (late == 4); s3m[d] += 1
        cure = d & (s3m >= 4) & (r < np.where(SECURED[prod], .045, .02)); nl[cure] = 0; s3m[cure] = 0
        settle = d & ~cure & (s3m >= 6) & (r > np.where(SECURED[prod], .90, .84))
        nl = np.minimum(nl, 4); newd = go & (late < 4) & (nl == 4); s3m[newd] = 0
        # an impaired loan is settled: the security is sold, the rest is written off
        if settle.any():
            cv = np.where(PROPERTY[prod], coll0 * price, coll0 * np.exp(-0.17 * hp_age / 12))
            got = np.where(SECURED[prod], cv * (1 - cost[prod]) * np.exp(rng.normal(-0.10, 0.12, N)) / (1 + rate) ** sell[prod], 0) + np.where(SECURED[prod], 0, bal * np.clip(rng.normal(1 - lgd0[prod], .09), .02, .9))
            got = np.minimum(got, bal * 0.97)
            recovered[settle] = np.round(got[settle], 2); written[settle] = np.round(bal[settle] - recovered[settle], 2)
            alive &= ~settle; closed[settle] = t; how[settle] = "Written off"
        late = nl; pay = go & alive & (late == 0)
        paid[pay] += 1; hp_age[alive] += 1
        done = pay & ((rng.random(N) < prepay[prod]) | (~rev & (paid >= term))); alive &= ~done; closed[done] = t; how[done] = "Repaid"
        util = np.where(rev & alive, np.clip(util + 0.12 * ((0.42 + 0.11 * (q - 3.7)) - util) + rng.normal(0, .03, N), .05, 1.0), util)
        nw = start == t; alive |= nw
        bal = np.where(rev, np.where(late == 4, bal, limit * util), np.where(late == 0, sched(paid), bal))
        up = np.where(prod >= 3, (np.arange(N) + t) % 6 == 0, (np.arange(N) + t) % 2 == 0)
        seen = q + rng.normal(0, .2, N); obs = np.clip(np.round(seen), 1, 8).astype(int); grade = np.where(up & alive & ~nw & (np.abs(seen - grade) > .85), np.clip(obs, grade - 2, grade + 2), grade)   # a rating moves only on a clear change
    if t < 0:
        hist = np.roll(hist, 1, axis=1); hist[:, 0] = np.where(alive, late, 0); continue
    hist = np.roll(hist, 1, axis=1); hist[:, 0] = np.where(alive, late, 0)
    al = alive
    cv = np.where(PROPERTY[prod], coll0 * price * (1.02 ** (-np.where(start < 0, 0, 0))), coll0 * np.exp(-0.17 * hp_age / 12))
    for k, v in dict(bal=np.round(bal, 2), undrawn=np.where(rev, np.round(limit - np.round(bal, 2), 2), 0), late=late, grade=grade, worst6=hist.max(1), util=np.where(rev, np.round(util, 4), 0), coll=np.where(SECURED[prod], np.round(cv, 2), 0),
                     left=np.where(rev, S.REVOLVING_LIFE, np.maximum(term - paid, 1)), on=paid, s3m=s3m).items():
        snap[k][t] = np.where(al, v, np.nan)
live = ~np.isnan(snap["bal"])

# ------------------------------------------------------------------ 3. the default model: trained on the first year, tested on a later one
def feats(gr, lt, w6, ut, pr):
    return np.column_stack([gr, (lt == 1) * 1.0, (lt == 2) * 1.0, (lt == 3) * 1.0, np.maximum(w6 - lt, 0), np.where(pr == 4, ut - .5, 0)] + [(pr == j) * 1.0 for j in range(1, 5)])
FN = ["Rating", "1 to 30 days late", "31 to 60 days late", "61 to 90 days late", "Worst late step in 6 months", "Limit used"] + [PN[j] for j in range(1, 5)]
bad = snap["late"] == 4
def outcome(t): return (bad[t + 1:t + 13] & live[t + 1:t + 13]).any(0)
X, Y = [], []
for t in S.TRAIN:
    k = live[t] & ~bad[t]; X.append(feats(snap["grade"][t][k], snap["late"][t][k], snap["worst6"][t][k], snap["util"][t][k], prod[k])); Y.append(outcome(t)[k])
X, Y = np.vstack(X), np.concatenate(Y); clf = LogisticRegression(C=10, max_iter=2000).fit(X, Y)
COEF = [round(float(c), 6) for c in clf.coef_[0]]; ICPT = round(float(clf.intercept_[0]), 6)
score = lambda F: 1 / (1 + np.exp(-(ICPT + F @ np.array(COEF))))
auc_train = roc_auc_score(Y, score(X))
pd12 = np.full((T, N), np.nan)
for t in range(T):
    k = live[t]; pd12[t, k] = np.round(np.clip(score(feats(snap["grade"][t][k], np.minimum(snap["late"][t][k], 3), snap["worst6"][t][k], snap["util"][t][k], prod[k])), .0003, .95), 6)
pd0 = np.round(np.clip(score(feats(grade0, np.zeros(N), np.zeros(N), np.where(rev, .5, 0), prod)), .0003, .95), 6)
long_run = np.array([Y[X[:, 5 + j] == 1].mean() if j else Y[(X[:, 6:10] == 0).all(1)].mean() for j in range(5)]); long_run = np.round(long_run, 6)

# ------------------------------------------------------------------ 4. the allowance
hot = np.zeros((T, N), bool)                                               # loans over the default-chance test at each month end
SN = list(S.SCENARIOS); W = np.array([S.SCENARIOS[s]["weight"] for s in SN]); DU = np.array([S.SCENARIOS[s]["du"] for s in SN]); DP = np.array([S.SCENARIOS[s]["dp"] for s in SN])
def curve(t, idx):
    """Year rows of each live loan: discounted balance, and the default intensity built up to the start and the end of the year, split in shocked and long-run years."""
    b, un, lt, left = (snap[k][t][idx] for k in ("bal", "undrawn", "late", "left")); p = prod[idx]; r = rate[idx]
    rows = []
    h1 = -np.log(1 - pd12[t][idx]); hl = -np.log(1 - long_run[p]); hs = np.zeros(len(idx)); hr = np.zeros(len(idx)); imp = lt == 4
    for y in range(31):
        n0 = 12 * y; months = np.clip(left - n0, 0, 12); on = (months > 0) & (~imp | (y == 0))
        if not on.any(): break
        mid = n0 + months / 2; rm = r / 12
        amort = b * ((1 + rm) ** left - (1 + rm) ** mid) / ((1 + rm) ** left - 1)
        ead = np.where(imp, b, np.where(p == 4, b + S.CCF * un, amort) / (1 + r) ** (mid / 12))
        w = S.FADE[y] if y < len(S.FADE) else 0.0
        h = (w * h1 + (1 - w) * hl) * months / 12; sh = y < S.SHOCK_YEARS
        s0, r0 = hs.copy(), hr.copy(); hs = hs + (h if sh else 0); hr = hr + (0 if sh else h)
        rows.append((idx[on], np.full(on.sum(), y + 1), np.round(ead[on], 2), np.round(s0[on], 8), np.round(hs[on], 8), np.round(r0[on], 8), np.round(hr[on], 8), imp[on]))
    return [np.concatenate([x[i] for x in rows]) for i in range(8)]
def loss_rate(t, idx, dp):
    """Loss if the loan defaults: what is left after the security is sold, never below the floor."""
    p = prod[idx]; c = snap["coll"][t][idx] * np.where(PROPERTY[p], 1 + dp, 1.0) * (1 - cost[p]) / (1 + rate[idx]) ** sell[p]
    base = np.maximum(snap["bal"][t][idx], 1.0)
    return np.where(SECURED[p], np.maximum(floor[p], 1 - c / base), lgd0[p])
def allowance(t, uu):
    """(allowance, stage) per loan at month t with unemployment uu as today's rate."""
    out, stage = np.zeros(N), np.zeros(N, int); idx = np.flatnonzero(live[t]); C = curve(t, idx); L, Yr, D, s0, s1, r0, r1, imp = C
    m = np.exp(np.outer(beta, uu + DU - u_ref)); mw = m @ W
    T_ = np.maximum(S.SICR_RATIO * pd0, pd0 + S.SICR_ADD); trig = -np.log(1 - np.minimum(T_, .99)) / -np.log(1 - np.where(live[t], pd12[t], .5))
    auto = (snap["late"][t] >= S.SICR_DPD_BUCKET) | (snap["grade"][t] - grade0 >= S.SICR_NOTCH)
    for b in range(1, S.PROBATION + 1):                                    # a loan leaves Stage 2 only after three clean months
        if t - b >= 0: auto |= live[t - b] & ((snap["late"][t - b] >= S.SICR_DPD_BUCKET) | (snap["grade"][t - b] - grade0 >= S.SICR_NOTCH) | hot[t - b])
    trig = np.where(auto, 0.0, np.round(trig, 6))
    hot[t] = live[t] & (mw[prod] >= np.round(-np.log(1 - np.minimum(T_, .99)) / -np.log(1 - np.where(live[t], pd12[t], .5)), 6))
    st = np.where(snap["late"][t] == 4, 3, np.where(mw[prod] >= trig, 2, 1)); stage[idx] = st[idx]
    keep = (stage[L] != 1) | (Yr == 1); tot = np.zeros(len(L))
    lr = np.zeros((3, N))
    for j in range(3):
        lr[j, idx] = np.round(loss_rate(t, idx, DP[j]), 6); mm = m[prod[L], j]
        pdy = np.where(imp, 1.0, np.exp(-(mm * s0 + r0)) - np.exp(-(mm * s1 + r1))); tot += W[j] * D * pdy * lr[j, L]
    np.add.at(out, L[keep], tot[keep])
    return np.round(out, 2), stage, trig, C, lr
ecl = np.zeros((T, N)); stage = np.zeros((T, N), int); ecl_old_u = np.zeros((T, N))
for t in range(T):
    ecl[t], stage[t], trig, C, lr = allowance(t, u[t])
    if t:
        keep_hot = hot[t].copy(); ecl_old_u[t] = allowance(t, u[t - 1])[0]; hot[t] = keep_hot

# ------------------------------------------------------------------ 5. why the allowance moved, loan by loan
CAUSE = ["Opening", "New loans", "Moved to Stage 2", "Moved to Stage 3", "Moved back", "Risk, repayments", "Unemployment", "Loans repaid", "Loss at settlement", "Written off", "Closing"]
mv = []
for t in range(1, T):
    o, c = ecl[t - 1], ecl[t]; a0, a1 = live[t - 1], live[t]
    add = lambda k, cause, v: mv.extend((t, i, cause, round(float(x), 2)) for i, x in zip(np.flatnonzero(k), v[k]) if abs(x) >= .005)
    add(~a0 & a1, 1, c); add(a0 & ~a1 & (how == "Repaid"), 7, -o)
    wo = a0 & ~a1 & (how == "Written off"); add(wo, 8, written - o); add(wo, 9, -written)
    both = a0 & a1; up2 = both & (stage[t - 1] == 1) & (stage[t] == 2); up3 = both & (stage[t - 1] < 3) & (stage[t] == 3); dn = both & (stage[t] < stage[t - 1]); same = both & (stage[t] == stage[t - 1])
    add(up2, 2, c - o); add(up3, 3, c - o); add(dn, 4, c - o)
    eco = np.round(c - ecl_old_u[t], 2) * (stage[t] == stage[t]); add(same, 6, eco); add(same, 5, np.round(c - o - eco, 2))

# ------------------------------------------------------------------ 6. files
os.makedirs(A.out, exist_ok=True)
def W_(name, head, rows):
    with open(os.path.join(A.out, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(head); w.writerows(rows)
    return sum(1 for _ in open(os.path.join(A.out, name))) - 1
f2 = lambda x: f"{x:.2f}"; n = {}
used = np.flatnonzero(live.any(0)); LID = {i: f"L{k + 1:05d}" for k, i in enumerate(used)}
bk = {b: k + 1 for k, b in enumerate(dict.fromkeys(bor[used]))}
yo = lambda i: S.MONTHS[start[i]][0] if start[i] >= 0 else 2023 - int((age0[i]) // 12)
dec = max(k for k, (y, m) in enumerate(S.MONTHS) if m == 12); DEC = lambda i: f"Stage {stage[dec, i]}" if live[dec, i] else "New this year" if start[i] > dec else "Closed before"
n["loan"] = W_("loan.csv", ["Loan", "Borrower", "Product", "Region", "Sector", "Year Made", "First Amount", "Yearly Rate", "Rating At Start", "Default Chance At Start", "Stage Last December"],
               [(LID[i], f"{'B' if prod[i] >= 3 else 'P'}{bk[bor[i]]:05d}", PN[prod[i]], REG[region[i]], SEC[sector[i]], yo(i), f"{principal[i]:.0f}", f"{rate[i]:.4f}", grade0[i], f"{pd0[i]:.6f}", DEC(i)) for i in used])
def why(t):
    """Order number in S.REASON: the first reason that applies."""
    l, g, st = snap["late"][t], snap["grade"][t], stage[t]
    return np.where(st == 3, 1, np.where(st == 2, np.where(l >= S.SICR_DPD_BUCKET, 2, np.where(g - grade0 >= S.SICR_NOTCH, 3, np.where(hot[t], 4, 5))), 0))
WHY = [why(t) for t in range(T)]
rows = []
for t in range(T):
    for i in np.flatnonzero(live[t]):
        rows.append((MONTH_END[t], LID[i], PN[prod[i]], stage[t, i], f2(snap["bal"][t, i]), f2(snap["undrawn"][t, i]), int(snap["late"][t, i]), int(snap["grade"][t, i]), int(snap["worst6"][t, i]), f"{snap['util'][t, i]:.4f}", f2(snap["coll"][t, i]), int(snap["left"][t, i]), f"{pd12[t, i]:.6f}", f2(ecl[t, i]), int(WHY[t][i])))
n["loan_month"] = W_("loan_month.csv", ["Month End", "Loan", "Product", "Stage", "Balance", "Unused Limit", "Late Step", "Rating", "Worst Late Step", "Limit Used", "Security Value", "Months Left", "Default Chance", "Allowance", "Reason Order"], rows)
n["movement"] = W_("movement.csv", ["Month End", "Loan", "Product", "Cause Order", "Amount"], [(MONTH_END[t], LID[i], PN[prod[i]], c, f2(v)) for t, i, c, v in mv])
L, Yr, D, s0, s1, r0, r1, imp = C; t = T - 1; lgd_raw = np.zeros(N)
idx = np.flatnonzero(live[t]); p = prod[idx]; net = np.zeros(N); net[idx] = np.where(SECURED[p], np.round(snap["coll"][t][idx] * (1 - cost[p]) / (1 + rate[idx]) ** sell[p] / np.maximum(snap["bal"][t][idx], 1), 8), 0)
n["loan_year"] = W_("loan_year.csv", ["Loan", "Product", "Year Ahead", "Impaired", "Discounted Balance", "Shock Start", "Shock End", "Long Run Start", "Long Run End", "Security Cover", "Stage 2 Trigger", "Balance Today"],
                    [(LID[a], PN[prod[a]], b, int(z), f2(d), f"{e:.8f}", f"{f:.8f}", f"{g:.8f}", f"{h:.8f}", f"{net[a]:.8f}", f"{trig[a]:.6f}", f2(snap["bal"][t, a]) if b == 1 else "0.00") for a, b, d, e, f, g, h, z in zip(L, Yr, D, s0, s1, r0, r1, imp)])
n["product"] = W_("product.csv", ["Product", "Product Order", "Customer Group", "Security", "Unemployment Effect", "Loss Floor", "Unsecured Loss", "Property Security", "Has Security", "Long Run Default Rate", "Selling Cost", "Years To Sell"],
                  [(k, v["order"], v["group"], v["security"], v["beta"], v["floor"], v["lgd"], int(v["security"] == "Property"), int(v["security"] != "None"), f"{long_run[j]:.6f}", v["cost"], v["sell"]) for j, (k, v) in enumerate(S.PRODUCTS.items())])
n["scenario"] = W_("scenario.csv", ["Scenario", "Scenario Order", "Weight", "Unemployment Change", "Property Price Change"], [(k, v["order"], v["weight"], v["du"], v["dp"]) for k, v in S.SCENARIOS.items()])
n["month"] = W_("month.csv", ["Month End", "Year", "Month Number", "Month Name", "Month Index", "Unemployment Rate"], [(MONTH_END[k], y, m, calendar.month_abbr[m], k + 1, u[k]) for k, (y, m) in enumerate(S.MONTHS)])
n["cause"] = W_("cause.csv", ["Cause", "Cause Order", "Kind"], [(c, i, "Opening" if i == 0 else "Closing" if i == 10 else "Written off" if i == 9 else "Charge") for i, c in enumerate(CAUSE)])
# the watch list: loans that are not impaired and show at least one warning sign at the last month end
t = T - 1; wl = []
for i in np.flatnonzero(live[t] & (stage[t] < 3)):
    l, g, used_ = int(snap["late"][t, i]), int(snap["grade"][t, i]), snap["util"][t, i]
    sign = ([S.LATE[l] + " late"] if l else []) + ([f"rating down {g - grade0[i]}"] if g - grade0[i] >= 2 else []) + ([f"limit {used_:.0%} used"] if prod[i] == 4 and used_ >= S.WATCH_LIMIT else []) + (["default chance up"] if hot[t, i] else [])
    if sign:
        loss = float(np.dot(W, [loss_rate(t, np.array([i]), d)[0] for d in DP])) * snap["bal"][t, i]; txt = ", ".join(sign).replace("days late late", "days late").replace("days late", "days late")
        wl.append((LID[i], PN[prod[i]], len(sign), txt[0].upper() + txt[1:], f2(snap["bal"][t, i]), f2(loss), f2(max(loss - ecl[t, i], 0))))
n["watch"] = W_("watch.csv", ["Loan", "Product", "Signs", "Sign Text", "Balance", "Loss If Impaired", "Extra If Impaired"], wl)
k = live[S.TEST] & ~bad[S.TEST]; ot = outcome(S.TEST); ids = np.flatnonzero(k); pt = pd12[S.TEST][ids] ; order = np.argsort(-pt, kind="stable"); band = np.zeros(len(ids), int); band[order] = np.arange(len(ids)) * 5 // len(ids) + 1
BN = {1: "1 Highest risk", 2: "2", 3: "3 Middle", 4: "4", 5: "5 Lowest risk"}
n["model_test"] = W_("model_test.csv", ["Loan", "Product", "Risk Group", "Default Chance", "Defaulted"], [(LID[i], PN[prod[i]], BN[band[j]], f"{pt[j]:.6f}", int(ot[i])) for j, i in enumerate(ids)])
auc_test = roc_auc_score(ot[ids], pt); br = np.random.default_rng(1); bs = []
for _ in range(1000):
    z = br.integers(0, len(ids), len(ids)); bs.append(roc_auc_score(ot[ids][z], pt[z]))
settled = np.flatnonzero((how == "Written off") & live.any(0)); rec = []
for i in settled:
    c = closed[i]; f = np.flatnonzero(bad[:c, i] & live[:c, i]); f = f[-1] - int(snap["s3m"][f[-1], i]) if len(f) else c - 1; f = max(f, 0)
    b = snap["bal"][c - 1, i]; pred = float(np.dot(W, [loss_rate(f, np.array([i]), d)[0] for d in DP]))
    rec.append((MONTH_END[c], LID[i], PN[prod[i]], f2(b), f2(written[i]), f2(pred * b)))
n["settled"] = W_("settled.csv", ["Month End", "Loan", "Product", "Balance", "Written Off", "Expected Loss"], rec)
sset = [("Unemployment today, %", u[-1]), ("Unemployment in the training months, %", round(u_ref, 6)), ("Stage 2 when the default chance is this many times the start", S.SICR_RATIO), ("Stage 2 only when it is also up by, points", S.SICR_ADD * 100),
        ("Years the scenarios last", S.SHOCK_YEARS), ("Share of unused limit drawn before default", S.CCF), ("Expected life of a revolving line, months", S.REVOLVING_LIFE), ("Ranking score, training loans", round(auc_train, 4)), ("Ranking score, later loans", round(auc_test, 4)),
        ("Ranking score, later loans, low end", round(float(np.percentile(bs, 2.5)), 4)), ("Ranking score, later loans, high end", round(float(np.percentile(bs, 97.5)), 4)), ("Watch list from this limit used", S.WATCH_LIMIT), ("Call first from this many warning signs", 2), ("Largest borrowers shown", 5), ("Room above the bridge", 0.3), ("Impaired loans of the banking system, December 2025, %", 1.4), ("Stage 2 loans of the banking system, December 2025, %", 6.1)]
n["setting"] = W_("setting.csv", ["Setting", "Value"], sset)
json.dump({"coef": dict(zip(FN, COEF)), "intercept": ICPT, "u_ref": u_ref, "long_run": dict(zip(PN, map(float, long_run))), "rows": n}, open(os.path.join(A.out, "model.json"), "w"), indent=1)

# ------------------------------------------------------------------ 7. what came out
B = np.where(live, snap["bal"], 0)
print(n)
for t in (0, 11, 13, 23, 25, 28, 31, 34, 35):
    b = B[t].sum(); print(MONTH_END[t], "loans", live[t].sum(), "RM %.1fm" % (b / 1e6), "allow %.2fm" % (ecl[t].sum() / 1e6), "cov %.2f%%" % (ecl[t].sum() / b * 100), "S2 %.2f%%" % (B[t][stage[t] == 2].sum() / b * 100), "S3 %.2f%%" % (B[t][stage[t] == 3].sum() / b * 100), "n", (stage[t] == 2).sum(), (stage[t] == 3).sum(),
          "cover %.0f%%" % (ecl[t].sum() / B[t][stage[t] == 3].sum() * 100), "u", u[t], "by product", [round(ecl[t][prod == j].sum() / 1e6, 2) for j in range(5)])
import collections
for yr in (2025, 2026):
    c = collections.Counter()
    for t, i, k, v in mv:
        if S.MONTHS[t][0] == yr: c[CAUSE[k]] += v
    print(yr, {k: round(v / 1e6, 2) for k, v in c.items()})
print("train", len(Y), Y.sum(), "AUC %.3f" % auc_train, "test", len(ids), "defaults", ot[ids].sum(), "expected %.1f" % pt.sum(), "AUC %.3f (%.3f-%.3f)" % (auc_test, *np.percentile(bs, [2.5, 97.5])))
for j in range(5): z = prod[ids] == j; print("  ", PN[j], z.sum(), "expected %.1f actual %d" % (pt[z].sum(), ot[ids][z].sum()), "long run %.2f%%" % (long_run[j] * 100))
print("settled", len(rec), "written %.2fm expected %.2fm" % (sum(float(r[4]) for r in rec) / 1e6, sum(float(r[5]) for r in rec) / 1e6)); print(dict(zip(FN, COEF)), ICPT)
import pandas as pd
w = pd.DataFrame(wl, columns=["Loan", "Product", "Signs", "Text", "Bal", "Loss", "Extra"]); w[["Bal", "Extra"]] = w[["Bal", "Extra"]].astype(float); print(w.groupby("Signs").agg(n=("Loan", "size"), bal=("Bal", "sum"), extra=("Extra", "sum"))); print(w[w.Signs >= 2].sort_values("Extra", ascending=False).head(12).to_string())
print({S.REASON[k]: (int((WHY[-1][live[-1]] == k).sum()), round(float(snap["bal"][-1][(WHY[-1] == k) & live[-1]].sum()) / 1e6, 1)) for k in range(6)})
