#!/usr/bin/env python3
r"""build_report.py - the Power BI model and report of Credit Loss Desk, written from code.
    python build_report.py --engine ../kit --out ../report --embed ../data              the data travels inside the model
    python build_report.py --engine ../kit --out ../report --data "C:\path\to\repo"     the model reads the CSV files from <path>\data"""
import argparse, base64, gzip, json, os, sys, uuid
ap = argparse.ArgumentParser(); ap.add_argument("--engine", required=True); ap.add_argument("--out", required=True); ap.add_argument("--data", default=""); ap.add_argument("--pages"); ap.add_argument("--embed", help="folder of the CSV files: packs them inside the model, so the online copy refreshes without a computer"); X = ap.parse_args()
sys.path.insert(0, os.path.join(X.engine, "lib")); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ds_kit as D  # noqa: E402
import pbir_kit as P  # noqa: E402
from measures import MEASURES, FUNCTIONS, COLOURS, FM  # noqa: E402
NAME = "P47_CreditLossDesk"; NS = uuid.UUID("47474747-2026-5122-8475-474726122026")
tag = lambda *a: str(uuid.uuid5(NS, "/".join(a))); q = lambda n: n if n.replace("_", "").isalnum() else f"'{n}'"
DT = {"date": ("dateTime", "type date"), "text": ("string", "type text"), "int": ("int64", "Int64.Type"), "num": ("double", "type number")}
H = {"hide": 1}
TABLES = [
    ("Month", "month.csv", "One row per month end, with the real unemployment rate (DOSM).", [("Month End", "date", {"key": 1, "fmt": "mmm yyyy"}), ("Year", "int", {"fmt": "0"}), ("Month Number", "int", {**H, "fmt": "0"}), ("Month Name", "text", {"sort": "Month Number"}), ("Month Index", "int", {**H, "fmt": "0"}), ("Unemployment Rate", "num", {**H, "fmt": "0.0"})]),
    ("Product", "product.csv", "The five kinds of loan and what the loss calculation assumes for each.", [("Product", "text", {"key": 1, "sort": "Product Order"}), ("Product Order", "int", {**H, "fmt": "0"}), ("Customer Group", "text"), ("Security", "text"), ("Unemployment Effect", "num", {**H, "fmt": "0.00"}), ("Loss Floor", "num", {**H, "fmt": "0%"}), ("Unsecured Loss", "num", {**H, "fmt": "0%"}),
                                      ("Property Security", "int", {**H, "fmt": "0"}), ("Has Security", "int", {**H, "fmt": "0"}), ("Long Run Default Rate", "num", {**H, "fmt": "0.0%"}), ("Selling Cost", "num", {**H, "fmt": "0%"}), ("Years To Sell", "num", {**H, "fmt": "0.0"})]),
    ("Loan", "loan.csv", "One row per loan. Borrowers are numbers, not names.", [("Loan", "text", {"key": 1}), ("Borrower", "text"), ("Loan Product", "text", {**H, "src": "Product"}), ("Region", "text"), ("Sector", "text"), ("Year Made", "int", {"fmt": "0"}), ("First Amount", "num", {**H, "fmt": "#,0"}), ("Yearly Rate", "num", {**H, "fmt": "0.0%"}), ("Rating At Start", "int", {**H, "fmt": "0"}), ("Default Chance At Start", "num", {**H, "fmt": "0.0%"}), ("Stage Last December", "text")]),
    ("Cause", "cause.csv", "Why the allowance moved.", [("Cause", "text", {"sort": "Cause Order"}), ("Cause Order", "int", {**H, "key": 1, "fmt": "0"}), ("Kind", "text", H)]),
    ("Scenario", "scenario.csv", "The three outlooks, their weights and how far they move from today.", [("Scenario", "text", {"key": 1, "sort": "Scenario Order"}), ("Scenario Order", "int", {**H, "fmt": "0"}), ("Weight", "num", {**H, "fmt": "0%"}), ("Unemployment Change", "num", {**H, "fmt": "+0.0;-0.0;0.0"}), ("Property Price Change", "num", {**H, "fmt": "+0%;-0%;0%"})]),
    ("Setting", "setting.csv", "Assumptions and test results the report reads.", [("Setting", "text", {"key": 1}), ("Value", "num", {"fmt": "0.00"})]),
    ("Loan Month", "loan_month.csv", "One row per loan and month end: balance, lateness, rating, stage and allowance.", [("Month End", "date", {**H, "fmt": "mmm yyyy"}), ("Loan", "text", H), ("Product", "text", H), ("Stage", "int", {**H, "fmt": "0"}), ("Balance", "num", {**H, "fmt": "#,0"}), ("Unused Limit", "num", {**H, "fmt": "#,0"}), ("Late Step", "int", {**H, "fmt": "0"}), ("Rating", "int", {**H, "fmt": "0"}),
                                             ("Worst Late Step", "int", {**H, "fmt": "0"}), ("Limit Used", "num", {**H, "fmt": "0%"}), ("Security Value", "num", {**H, "fmt": "#,0"}), ("Months Left", "int", {**H, "fmt": "0"}), ("Default Chance", "num", {**H, "fmt": "0.0%"}), ("Allowance", "num", {**H, "fmt": "#,0"}), ("Reason Order", "int", {**H, "fmt": "0"})]),
    ("Movement", "movement.csv", "Every ringgit the allowance moved, by loan, month and cause.", [("Month End", "date", {**H, "fmt": "mmm yyyy"}), ("Loan", "text", H), ("Product", "text", H), ("Cause Order", "int", {**H, "fmt": "0"}), ("Amount", "num", {**H, "fmt": "#,0"})]),
    ("Loan Year", "loan_year.csv", "The latest month end only: what each loan is expected to owe, and its default intensity, year by year. The sliders recalculate from this table.", [("Loan", "text", H), ("Product", "text", H), ("Year Ahead", "int", {**H, "fmt": "0"}), ("Impaired", "int", {**H, "fmt": "0"}), ("Discounted Balance", "num", {**H, "fmt": "#,0"}), ("Shock Start", "num", H), ("Shock End", "num", H),
                                            ("Long Run Start", "num", H), ("Long Run End", "num", H), ("Security Cover", "num", {**H, "fmt": "0%"}), ("Stage 2 Trigger", "num", H), ("Balance Today", "num", {**H, "fmt": "#,0"})]),
    ("Model Test", "model_test.csv", "Loans of October 2025: the chance of default the model gave, and what happened in the next 12 months.", [("Loan", "text", H), ("Product", "text", H), ("Risk Group", "text"), ("Default Chance", "num", {**H, "fmt": "0.0%"}), ("Defaulted", "int", {**H, "fmt": "0"})]),
    ("Settled Loan", "settled.csv", "Impaired loans that were closed: the loss expected and the amount written off.", [("Month End", "date", {**H, "fmt": "mmm yyyy"}), ("Loan", "text", H), ("Product", "text", H), ("Balance", "num", {**H, "fmt": "#,0"}), ("Written Off", "num", {**H, "fmt": "#,0"}), ("Expected Loss", "num", {**H, "fmt": "#,0"})]),
    ("Watch Loan", "watch.csv", "Loans of the latest month end that are not impaired and show at least one warning sign.", [("Loan", "text", H), ("Product", "text", H), ("Signs", "int", {"fmt": "0"}), ("Sign Text", "text"), ("Balance", "num", {**H, "fmt": "#,0"}), ("Loss If Impaired", "num", {**H, "fmt": "#,0"}), ("Extra If Impaired", "num", {**H, "fmt": "#,0"})]),
]
import settings as ST
from guide import GUIDE_PAGES, WORDS, ASSUMPTIONS
SMALL = [
    ("Reason", "Why a loan is in Stage 2 or 3: the first reason that applies.", [("Reason", "text", {"sort": "Reason Order"}), ("Reason Order", "int", {**H, "key": 1, "fmt": "0"})], [(x, i) for i, x in enumerate(ST.REASON)]),
    ("Guide Page", "What each page answers.", [("Order", "int", {**H, "key": 1, "fmt": "0"}), ("Page", "text", {"sort": "Order"}), ("Question", "text"), ("How to use it", "text")], [(i, *r) for i, r in enumerate(GUIDE_PAGES, 1)]),
    ("Word", "Terms used in the report.", [("Term", "text", {"key": 1}), ("Meaning", "text")], WORDS),
    ("Assumption", "What the calculation assumes. Written from the settings file.", [("Order", "int", {**H, "key": 1, "fmt": "0"}), ("Assumption", "text", {"sort": "Order"}), ("Used", "text"), ("Basis", "text")], [(i, *r) for i, r in enumerate(ASSUMPTIONS, 1)]),  # tables typed here
    ("Stage", "The three stages of MFRS 9.", [("Stage", "text", {"sort": "Stage Number"}), ("Stage Number", "int", {**H, "key": 1, "fmt": "0"}), ("Meaning", "text")], [("Stage 1", 1, "No clear rise in risk"), ("Stage 2", 2, "Risk has clearly risen"), ("Stage 3", 3, "Impaired, over 90 days late")]),
    ("Late", "How late the payments are.", [("Late", "text", {"sort": "Late Step"}), ("Late Step", "int", {**H, "key": 1, "fmt": "0"})], [(x, i) for i, x in enumerate(["Up to date", "1 to 30 days", "31 to 60 days", "61 to 90 days", "Over 90 days"])]),
    ("Journal Line", "The four lines of the month-end journal. Account numbers are examples.", [("Line", "int", {**H, "key": 1, "fmt": "0"}), ("Account", "text", {"sort": "Line"}), ("Text", "text"), ("Role", "text", H)], [(1, "6100 Impairment charge", "Charge to profit", "Charge"), (2, "1290 Loss allowance, raised", "Raise the allowance", "Allowance raised"), (3, "1290 Loss allowance, used", "Cover loans written off", "Allowance used"), (4, "1200 Loans", "Remove loans written off", "Loans")]),
]
SERIES = [("Unemployment Rise", "Points added to unemployment in every scenario. Set by a slider.", "GENERATESERIES ( 0, 4, 0.25 )", "double", "+0.00;-0.00;0.00"), ("Property Fall", "Percent taken off property prices in every scenario. Set by a slider.", "GENERATESERIES ( 0, 40, 5 )", "int64", "0"),
          ("Worse Weight", "Weight of the worse scenario, percent. Set by a slider.", "GENERATESERIES ( 0, 100, 5 )", "int64", "0"), ("Rise Step", "The points on the stress curve.", "GENERATESERIES ( 0, 4, 0.5 )", "double", "+0.0;-0.0;0.0")]
REL = [("Loan Month", "Month End", "Month", "Month End"), ("Loan Month", "Loan", "Loan", "Loan"), ("Loan Month", "Product", "Product", "Product"), ("Loan Month", "Stage", "Stage", "Stage Number"), ("Loan Month", "Late Step", "Late", "Late Step"), ("Movement", "Month End", "Month", "Month End"), ("Movement", "Loan", "Loan", "Loan"), ("Movement", "Product", "Product", "Product"),
       ("Movement", "Cause Order", "Cause", "Cause Order"), ("Loan Year", "Loan", "Loan", "Loan"), ("Loan Year", "Product", "Product", "Product"), ("Model Test", "Loan", "Loan", "Loan"), ("Model Test", "Product", "Product", "Product"), ("Settled Loan", "Month End", "Month", "Month End"), ("Settled Loan", "Loan", "Loan", "Loan"), ("Settled Loan", "Product", "Product", "Product"), ("Loan Month", "Reason Order", "Reason", "Reason Order"), ("Watch Loan", "Loan", "Loan", "Loan"), ("Watch Loan", "Product", "Product", "Product")]
S_ = os.path.join(X.out, NAME + ".SemanticModel")
def W(p, x):
    p = os.path.join(S_, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh: fh.write(x.replace("\r\n", "\n").replace("\n", "\r\n"))
def cols_(n, cols):
    x = ""
    for c in cols:
        cn, k = c[0], c[1]; o = c[2] if len(c) > 2 else {}
        x += f"\tcolumn {q(cn)}\n" + ("\t\tisKey\n" if o.get("key") else "") + f"\t\tdataType: {DT[k][0]}\n" + ("\t\tisHidden\n" if o.get("hide") else "") + (f"\t\tformatString: {o['fmt']}\n" if o.get("fmt") else "")
        x += f"\t\tlineageTag: {tag(n, cn)}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {o.get('src', cn)}\n" + (f"\t\tsortByColumn: {q(o['sort'])}\n" if o.get("sort") else "") + "\n\t\tannotation SummarizationSetBy = Automatic\n\n"
    return x
def source(f):
    """The M steps that read one CSV: from the data folder, or packed inside the model."""
    csv_ = "[Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]"
    if not X.embed: return f"\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & \"\\data\\{f}\"), {csv_}),\n"
    z = base64.b64encode(gzip.compress(open(os.path.join(X.embed, f), "rb").read(), 9, mtime=0)).decode(); n = 30000
    return "\t\t\t\t    Packed = Text.Combine({\n" + ",\n".join(f"\t\t\t\t        \"{z[i:i + n]}\"" for i in range(0, len(z), n)) + f"}}),\n\t\t\t\t    Source = Csv.Document(Binary.Decompress(Binary.FromText(Packed, BinaryEncoding.Base64), Compression.GZip), {csv_}),\n"
def model(t):
    order = []
    for n, f, doc, cols in TABLES:
        order.append(n); ty = ", ".join('{"%s", %s}' % ((c[2] if len(c) > 2 else {}).get("src", c[0]), DT[c[1]][1]) for c in cols)
        W(f"definition/tables/{n}.tmdl", f"/// {doc}\ntable {q(n)}\n\tlineageTag: {tag(n)}\n\n" + cols_(n, cols) + f"\tpartition {q(n)} = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n" + source(f) +
          f"\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{ty}}}, \"en-US\")\n\t\t\t\tin\n\t\t\t\t    Typed\n\n\tannotation PBI_ResultType = Table\n\n")
    mt = {"text": "text", "int": "Int64.Type", "num": "number"}
    for n, doc, cols, rows in SMALL:
        order.append(n); body = ",".join("{" + ",".join(f'"{v}"' if c[1] == "text" else str(v) for v, c in zip(r, cols)) + "}" for r in rows); ty = ", ".join(('#"%s" = %s' if " " in c[0] else "%s = %s") % (c[0], mt[c[1]]) for c in cols)
        W(f"definition/tables/{n}.tmdl", f"/// {doc}\ntable {q(n)}\n\tlineageTag: {tag(n)}\n\n" + cols_(n, cols) + f"\tpartition {q(n)} = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t    Rows = {{{body}}},\n\t\t\t\t    Result = #table(type table [{ty}], Rows)\n\t\t\t\tin\n\t\t\t\t    Result\n\n\tannotation PBI_ResultType = Table\n\n")
    for n, doc, dax, dt, fmt in SERIES:
        W(f"definition/tables/{n}.tmdl", f"/// {doc}\ntable {q(n)}\n\tlineageTag: {tag(n)}\n\n\tcolumn {q(n)}\n\t\tdataType: {dt}\n\t\tformatString: {fmt}\n\t\tlineageTag: {tag(n, n)}\n\t\tsummarizeBy: none\n\t\tsourceColumn: [Value]\n\n\t\textendedProperty ParameterMetadata =\n\t\t\t\t{{\n\t\t\t\t  \"version\": 0\n\t\t\t\t}}\n\n\t\tannotation SummarizationSetBy = Automatic\n\n\tpartition {q(n)} = calculated\n\t\tmode: import\n\t\tsource = {dax}\n\n\tannotation PBI_Id = {tag('id', n).replace('-', '')}\n\n")
    x = f"/// All measures, in folders.\ntable _Measures\n\tlineageTag: {tag('_Measures')}\n\n"
    for n, dax, fmt, folder, doc in MEASURES + [(f"Colour {a}", f'"{t[k]}" // dax-ok: STATIC_TEXT a palette colour', "", "Colours", f"From the design system: {k}.") for a, k in COLOURS]:
        x += f"\t/// {doc}\n"; f = FM.get(fmt, fmt)
        x += (f"\tmeasure {q(n)} =\n" + "\n".join("\t\t\t" + l for l in dax.split("\n")) + "\n") if "\n" in dax else f"\tmeasure {q(n)} = {dax}\n"
        x += (f"\t\tformatString: {f}\n" if f else "") + ("\t\tisHidden\n" if folder == "Colours" else "") + f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {tag('m', n)}\n\n"
    x += f"\tcolumn Blank\n\t\tdataType: string\n\t\tisHidden\n\t\tlineageTag: {tag('_Measures', 'Blank')}\n\t\tsummarizeBy: none\n\t\tsourceColumn: Blank\n\n\t\tannotation SummarizationSetBy = Automatic\n\n\tpartition _Measures = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t    Result = #table(type table [Blank = text], {{}})\n\t\t\t\tin\n\t\t\t\t    Result\n\n\tannotation PBI_ResultType = Table\n\n".replace("{{}}", "{}")
    W("definition/tables/_Measures.tmdl", x); order.append("_Measures")
    W("definition/functions.tmdl", "".join(f"/// {d}\nfunction '{n}' =\n\t\t{a} =>\n" + "\n".join("\t\t\t" + l for l in b.split("\n")) + f"\n\tlineageTag: {tag('f', n)}\n\n" for n, a, b, d in FUNCTIONS))
    if not X.embed: W("definition/expressions.tmdl", f'expression DataFolder = "{X.data}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\tlineageTag: {tag("DataFolder")}\n\n\tannotation PBI_ResultType = Text\n\n')
    W("definition/database.tmdl", "database\n\tcompatibilityLevel: 1702\n\n")
    W("definition/model.tmdl", "model Model\n\tculture: en-MY\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-MY\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n" f"annotation PBI_QueryOrder = {json.dumps(([] if X.embed else ['DataFolder']) + order)}\n\nannotation __PBI_TimeIntelligenceEnabled = 0\n\nannotation PBI_ProTooling = [\"DevMode\"]\n\n" + "".join(f"ref table {q(n)}\n" for n in order + [s[0] for s in SERIES]) + "\n")
    W("definition/relationships.tmdl", "".join(f"relationship {tag('r', *r)}\n\tfromColumn: {q(r[0])}.{q(r[1])}\n\ttoColumn: {q(r[2])}.{q(r[3])}\n\n" for r in REL))
    P.write_json(os.path.join(S_, "definition.pbism"), {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {"qnaEnabled": False}})
    P.write_json(os.path.join(S_, ".platform"), {"$schema": P.SCHEMA["platform"], "metadata": {"type": "SemanticModel", "displayName": NAME}, "config": {"version": "2.0", "logicalId": tag("model", NAME)}})
import pages as PG  # noqa: E402
if __name__ == "__main__":
    pg = PG.pages(D, P); want = X.pages.split(",") if X.pages else list(pg); pg = {k: v for k, v in pg.items() if k in want}
    k0 = next(iter(pg.values()))[1]; model(k0.t); rep = os.path.join(X.out, NAME + ".Report")
    for p, (label, k, vis) in pg.items(): k.write_page(rep, p, label, vis)
    k0.write_report(rep, f"../{NAME}.SemanticModel", list(pg), NAME)
    print(NAME, len(MEASURES), "measures,", len(FUNCTIONS), "functions,", sum(len(v[2]) for v in pg.values()), "visuals,", len(pg), "pages")
