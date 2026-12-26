"""Facts of the report, counted again from the CSV files with pandas. Writes facts.json for checks/answer_check.py. python facts.py ../data ../checks/facts.json"""
import json, sys, pandas as pd
D = sys.argv[1] + "/"; R = lambda n: pd.read_csv(D + n); lm, ln, mv, ca, wt, mt, st, mo = (R(n) for n in ("loan_month.csv", "loan.csv", "movement.csv", "cause.csv", "watch.csv", "model_test.csv", "settled.csv", "month.csv"))
last, dec = mo["Month End"].iloc[-1], "2025-12-31"; lm = lm.merge(ln[["Loan", "Borrower", "Region", "Sector", "Stage Last December"]], on="Loan"); mv = mv.merge(ca[["Cause Order", "Kind", "Cause"]], on="Cause Order").merge(ln[["Loan", "Region", "Sector"]], on="Loan")
F = []
def add(i, dax, v, tol=0.01): F.append({"id": i, "dax": dax, "value": round(float(v), 6), "tol": tol, "source": "facts.py"})
def block(tag, lm, mv, wt, mt, st, filt):
    c = lambda m: f"CALCULATE ( [{m}]{filt} )"; a, b = lm[lm["Month End"] == last], lm[lm["Month End"] == dec]; y = mv[mv["Month End"] > dec]; w2 = wt[wt.Signs >= 2]
    add(tag + "loans", c("Loans"), a.Balance.sum()); add(tag + "loans Dec", c("Loans At Year Start"), b.Balance.sum()); add(tag + "allowance", c("Allowance"), a.Allowance.sum()); add(tag + "allowance Dec", c("Allowance At Year Start"), b.Allowance.sum())
    add(tag + "stage 2 share", c("Stage 2 Share"), a[a.Stage == 2].Balance.sum() / a.Balance.sum(), 1e-6); add(tag + "impaired share", c("Impaired Share"), a[a.Stage == 3].Balance.sum() / a.Balance.sum(), 1e-6); add(tag + "impaired Dec", c("Impaired Share At Year Start"), b[b.Stage == 3].Balance.sum() / b.Balance.sum(), 1e-6)
    add(tag + "charge year", c("Charge This Year"), y[y.Kind == "Charge"].Amount.sum(), .05); add(tag + "written off year", c("Written Off This Year"), -y[y.Kind == "Written off"].Amount.sum(), .05); add(tag + "movement closes", c("Movement Check"), 0, .5)
    add(tag + "charge month", c("Charge In Month"), y[(y.Kind == "Charge") & (y["Month End"] == last)].Amount.sum(), .05); add(tag + "stage 2 cover", c("Allowance On Stage 2"), a[a.Stage == 2].Allowance.sum() / a[a.Stage == 2].Balance.sum(), 1e-6)
    add(tag + "left stage 1", c("Loans Worse Since December"), ((a["Stage Last December"] == "Stage 1") & (a.Stage > 1)).sum()); add(tag + "call first", c("Call First Count"), len(w2)); add(tag + "call balance", c("Call First Balance"), w2.Balance.sum()); add(tag + "at stake", c("Extra If Impaired"), w2["Extra If Impaired"].sum())
    add(tag + "top five", c("Top Five Loans"), a.groupby("Borrower").Balance.sum().nlargest(5).sum()); add(tag + "defaults expected", c("Defaults Expected"), mt["Default Chance"].sum(), 1e-4); add(tag + "defaults happened", c("Defaults Happened"), mt.Defaulted.sum())
    add(tag + "settled expected", c("Settled Expected"), st["Expected Loss"].sum()); add(tag + "settled written off", c("Settled Written Off"), st["Written Off"].sum())
block("", lm, mv, wt, mt, st, "")
reg = ln.set_index("Loan").Region; pick = lambda d: d[(d.Product == "SME revolving credit") & (d.Loan.map(reg) == "Johor")]
block("SME revolving, Johor: ", *(pick(d) for d in (lm, mv, wt, mt, st)), ", 'Product'[Product] = \"SME revolving credit\", 'Loan'[Region] = \"Johor\"")
y = mv[mv["Month End"] > dec]; y = y[y.Kind == "Charge"].groupby("Cause").Amount.sum()
for k, v in y.items(): add("cause " + k, f"CALCULATE ( [Charge This Year], 'Cause'[Cause] = \"{k}\" )", v, .05)
a = lm[lm["Month End"] == last]
for k, v in a[a.Stage == 2].groupby("Reason Order").Balance.sum().items(): add(f"reason {k}", f"CALCULATE ( [Stage 2 Loans], Reason[Reason Order] = {k} )", v)
for (d, s), v in a.groupby(["Stage Last December", "Stage"]).size().items(): add(f"{d} to {s}", f"CALCULATE ( [Loan Count], 'Loan'[Stage Last December] = \"{d}\", 'Stage'[Stage Number] = {s} )", v)
j = lm[lm["Month End"] == "2024-06-30"]; add("June 2024 allowance", "CALCULATE ( [Allowance], 'Month'[Month End] = DATE ( 2024, 6, 30 ) )", j.Allowance.sum())
m1 = mv[mv["Month End"] == last]; ch, wo = m1[m1.Kind == "Charge"].Amount.sum(), -m1[m1.Kind == "Written off"].Amount.sum(); add("journal debit", "[Journal Debit]", abs(ch) + wo, .05); add("journal credit", "[Journal Credit]", abs(ch) + wo, .05)
json.dump({"facts": F, "outcomes": {}}, open(sys.argv[2], "w"), indent=1); print(len(F), "facts")
