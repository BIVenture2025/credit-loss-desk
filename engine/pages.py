"""The seven pages, built with kit/lib/ds_kit.py. Overview uses the Board profile, the others Finance."""
def pages(D, P):
    s, b, num = P.s, P.b, P.num
    K = lambda f, **k: D.Kit("ink", f, base_profile="finance", **k)
    NAV = 584; mil = 1000000; out = {}
    def slider(k, name, box, table, title, default, alt):
        """A number slider with one value. The default is stored in the file."""
        v = k._v(name, "slicer", box, {"queryState": {"Values": {"projections": [{**k.col(table, table), "active": True}]}}},
                 {"data": [{"properties": {"mode": s("Single"), "numericStart": num(default)}}],
                  "general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "p", "Entity": table, "Type": 0}], "Where": [{"Condition": {"Comparison": {"ComparisonKind": 0,
                              "Left": {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": table}}, "Right": {"Literal": {"Value": f"{default}D" if isinstance(default, float) else f"{default}L"}}}}}]}}}}],
                  "header": [{"properties": {"show": b(True), "text": s(title), "textSize": num(k.t["size"]["body"]), "fontFamily": s(k.t["text"]), "fontColor": P.color(k.t["ink_2"])}}],
                  "numericInputStyle": [{"properties": {"textSize": num(k.t["size"]["title"]), "fontFamily": s(k.t["strong"]), "fontColor": P.color(k.t["ink"])}}],
                  "slider": [{"properties": {"show": b(True), "color": P.color(k.t["anchor"])}}]}, alt=alt)
        return v
    def pick(k, name, box, table, column, title):
        """A dropdown filter, kept the same on every page."""
        v = k._v(name, "slicer", box, {"queryState": {"Values": {"projections": [{**k.col(table, column), "active": True}]}}},
                 {"data": [{"properties": {"mode": s("Dropdown")}}], "selection": [{"properties": {"singleSelect": b(False)}}],
                  "header": [{"properties": {"show": b(True), "text": s(title), "textSize": num(k.t["size"]["note"]), "fontFamily": s(k.t["text"]), "fontColor": P.color(k.t["ink_2"])}}],
                  "items": [{"properties": {"textSize": num(k.t["size"]["note"]), "fontFamily": s(k.t["text"]), "fontColor": P.color(k.t["ink"])}}]}, alt=f"Filter: {title}.", preset=False,
                 extra={"background": [{"properties": {"show": b(False)}}], "border": [{"properties": {"show": b(False)}}], "padding": [{"properties": {x: num(0) for x in ("top", "bottom", "left", "right")}}]})
        v["visual"]["syncGroup"] = {"groupName": title, "fieldChanges": True, "filterChanges": True}
        return v
    def picks(k):
        g = k.grid; right = g.x(12) - k.t["gap"]; y = k.t["margin"] + 24; gap = k.t["gap"]
        return [pick(k, "fProduct", (right - NAV, y, NAV - 288 - gap, 56), "Product", "Product", "Product"), pick(k, "fRegion", (right - 288, y, 288, 56), "Loan", "Region", "Region")]
    # ------------------------------------------------ 1 Overview
    k = K("board", header=80); g = k.grid; g.row("cards", k.t["card_px"]); g.row("main", None)
    out["PageOverview"] = ("Overview", k, k.shell("Headline Overview", "Footer", nav_width=NAV) + picks(k) + [
        k.card("kpis", g.at("cards", 0, 12), [("Loans", "Loans outstanding", "Ref Loans"), ("Allowance", "Allowance for losses", "Ref Allowance", "Colour Allowance Change"), ("Impaired Share", "Impaired loans", "Ref Impaired", "Colour Impaired Change"), ("Worse Case Allowance", "Allowance in the worse case", "Ref Worse")],
               "Four figures: loans, allowance, impaired share and the allowance the worse case would need.", units={"Loans": mil, "Allowance": mil, "Worse Case Allowance": mil}),
        k.chart("trend", "lineChart", g.at("main", 0, 8), k.col("Month", "Month End"), [k.m("Allowance Top Product", "Grew most"), k.m("Allowance Other Products", "All others")], "Title Trend", "Sub Trend", "Line chart of the allowance by month: the product that grew most against all others.",
                colours=["accent", "ink_3"], line_ends=True, value_axis=True, units=mil, precision=1, sort=P.by_column("Month", "Month End")),
        k.chart("change", "clusteredBarChart", g.at("main", 8, 4), k.col("Product", "Product"), [k.m("Allowance Change", "Change")], ("text", "Change in the allowance by product"), "Sub Since", "Bar chart of the change in allowance by product since December.", colour_by="Colour Top Product", labels=True, units=1000, precision=0, sort=P.by_measure("_Measures", "Allowance Change"))])
    # ------------------------------------------------ 2 Movement
    k = K("finance", header=80); g = k.grid; g.row("cards", k.t["card_px"]); g.row("top", 168); g.row("low", None, section=False)
    bridge = k.chart("bridge", "waterfallChart", g.at("top", 0, 12), k.col("Cause", "Cause"), [k.m("Movement Step", "Allowance")], ("text", "From opening to closing allowance"), "Sub Bridge", "Waterfall chart of the allowance from December to the latest month, by cause.", labels=True, units=1000, precision=0, sort=P.by_column("Cause", "Cause"))
    bridge["visual"]["objects"]["valueAxis"][0]["properties"].update({"start": num(0), "end": k.mx("Bridge Top")})
    bridge["visual"]["objects"]["labels"][0]["properties"]["labelPosition"] = s("OutsideEnd")
    bridge["visual"]["objects"]["sentimentColors"] = [{"properties": {"increaseFill": P.color(k.t["anchor"]), "decreaseFill": P.color(k.t["ink_3"]), "totalFill": P.color(k.t["ink"])}}]
    out["PageMovement"] = ("Movement", k, k.shell("Headline Movement", "Footer", nav_width=NAV) + picks(k) + [
        k.card("kpis", g.at("cards", 0, 12), [("Allowance At Year Start", "Opening allowance", "Ref Opening"), ("Charge This Year", "Charge to profit, this year", "Ref Charge"), ("Written Off This Year", "Written off, this year", "Ref Written Off"), ("Allowance", "Closing allowance", "Ref Allowance", "Colour Allowance Change")],
               "Four figures: opening allowance, charge, write-offs and closing allowance.", units={n: mil for n in ("Allowance At Year Start", "Charge This Year", "Written Off This Year", "Allowance")}),
        bridge,
        k.matrix("products", g.at("low", 0, 7), [k.col("Product", "Product")], None, [k.m("Allowance At Year Start", "Opening"), k.m("Charge This Year", "Charge"), k.m("Written Off This Year", "Written off"), k.m("Allowance", "Closing")], ("text", "Movement by product"), "Sub Bridge", "Table of opening, charge, write-offs and closing allowance by product.",
                 units={n: 1000 for n in ("Allowance At Year Start", "Charge This Year", "Written Off This Year", "Allowance")}, precision=0, sort=P.by_measure("_Measures", "Allowance")),
        k.table("journal", g.at("low", 7, 5), [k.col("Journal Line", "Account"), k.col("Journal Line", "Text", "For"), k.m("Journal Debit", "Debit"), k.m("Journal Credit", "Credit")], "Title Journal", ("text", "Ringgit; account numbers are examples"), "Table of the month-end journal: four lines, debits equal credits.", total=True, sort=P.by_column("Journal Line", "Account"))])
    # ------------------------------------------------ 3 Stages
    k = K("finance", header=80); g = k.grid; g.row("cards", k.t["card_px"]); g.row("main", None); L = [184, None]; R = [176, None]
    out["PageStages"] = ("Stages", k, k.shell("Headline Stages", "Footer", nav_width=NAV) + picks(k) + [
        k.card("kpis", g.at("cards", 0, 12), [("Stage 2 Share", "Loans in Stage 2", "Ref Stage 2", "Colour Stage 2 Change"), ("Impaired Share", "Loans in Stage 3, impaired", "Ref Impaired", "Colour Impaired Change"), ("Loans Worse Since December", "Loans that left Stage 1 this year", "Ref Worse Count"), ("Allowance On Stage 2", "Allowance on Stage 2 loans", "Ref Cover")],
               "Four figures: share of loans in Stage 2 and Stage 3, loans that left Stage 1, and allowance on Stage 2 loans."),
        k.chart("shares", "lineChart", g.at("main", 0, 7, (0, L)), k.col("Month", "Month End"), [k.m("Stage 2 Share", "Stage 2"), k.m("Impaired Share", "Stage 3")], ("text", "Share of loans in Stage 2 and Stage 3"), ("text", "Month end, percent of balance"), "Line chart of the share of loans in Stage 2 and Stage 3 by month.", colours=["accent", "ink_3"], line_ends=True, value_axis=True, sort=P.by_column("Month", "Month End")),
        k.chart("reasons", "clusteredBarChart", g.at("main", 7, 5, (0, R)), k.col("Reason", "Reason"), [k.m("Stage 2 Loans", "Loans")], ("text", "Why loans are in Stage 2"), "Sub Month RM", "Bar chart of Stage 2 loans by reason.", colours=["anchor"], labels=True, units=1000, precision=0, sort=P.by_measure("_Measures", "Stage 2 Loans")),
        k.matrix("moves", g.at("main", 0, 7, (1, L)), [k.col("Loan", "Stage Last December", "Stage last December")], [k.col("Stage", "Stage")], [k.m("Loan Count", "Loans")], ("text", "Where loans were last December, and where they are now"), "Sub Matrix", "Matrix of the number of loans by stage last December and stage now."),
        k.chart("sectors", "clusteredBarChart", g.at("main", 7, 5, (1, R)), k.col("Loan", "Sector"), [k.m("Stage 2 Share", "Stage 2 share")], ("text", "Stage 2 share of business loans, by sector"), None, "Bar chart of the Stage 2 share by sector.", colours=["anchor"], labels=True, sort=P.by_measure("_Measures", "Stage 2 Share"), filters=[P.cat_filter("business", "Loan", "Sector", ["Retail trade", "Manufacturing", "Construction", "Food and drink", "Transport", "Services"])])])
    # ------------------------------------------------ 4 Stress test
    k = K("finance", header=80); g = k.grid; g.row("sliders", 80); g.row("cards", k.t["card_px"], section=False); g.row("main", None); 
    sl = lambda i: g.at("sliders", i * 4, 4)
    out["PageStress"] = ("Stress test", k, k.shell("Headline Stress", "Footer", nav_width=NAV) + picks(k) + [
        slider(k, "slRise", sl(0), "Unemployment Rise", "Unemployment up by, points (2020: +2.0)", 2.0, "Slider: points added to the unemployment rate."),
        slider(k, "slFall", sl(1), "Property Fall", "Property prices down by, %", 20, "Slider: percent taken off property prices."),
        slider(k, "slWorse", sl(2), "Worse Weight", "Weight of the worse scenario, % (booked: 25)", 25, "Slider: weight of the worse scenario in percent."),
        k.card("kpis", g.at("cards", 0, 12), [("Booked Allowance", "Booked allowance", "Ref Booked"), ("Stressed Allowance", "Allowance under this test", "Ref Stressed"), ("Extra Allowance", "Extra needed", "Ref Extra", "Colour Extra"), ("Loans Moving To Stage 2", "Loans moving to Stage 2", "Ref Moving")],
               "Four figures: booked allowance, allowance under the test, the extra, and loans that move to Stage 2.", units={"Booked Allowance": mil, "Stressed Allowance": mil, "Extra Allowance": mil}),
        k.chart("curve", "lineChart", g.at("main", 0, 4), k.col("Rise Step", "Rise Step", "Unemployment up by, points"), [k.m("Allowance At Rise", "This test"), k.m("Allowance At Rise Today", "Prices as booked")], ("text", "Allowance as unemployment rises"), ("text", "RM million, other sliders as set"), "Line chart of the allowance for each rise in unemployment.",
                colours=["anchor", "ink_3"], dash=[1], line_ends=True, value_axis=True, units=mil, precision=1, sort=P.by_column("Rise Step", "Rise Step")),
        k.chart("extra", "clusteredBarChart", g.at("main", 4, 4), k.col("Product", "Product"), [k.m("Extra Allowance", "Extra")], ("text", "Extra allowance by product"), ("text", "RM thousand"), "Bar chart of the extra allowance by product.", colours=["anchor"], labels=True, units=1000, precision=0, sort=P.by_measure("_Measures", "Extra Allowance")),
        k.table("cases", g.at("main", 8, 4), [k.col("Scenario", "Scenario"), k.m("Case Weight Shown", "Weight"), k.m("Case Unemployment Shown", "Unemployed %"), k.m("Case Price Shown", "Prices"), k.m("Case Allowance Shown", "Allowance")], ("text", "The three scenarios"), ("text", "Allowance if each were certain; the total is weighted"), "Table of the three scenarios with weight, unemployment, prices and allowance.", units={"Case Allowance Shown": mil}, precision=1, total=True, sort=P.by_measure("_Measures", "Case Unemployment Shown", desc=False))])
    # ------------------------------------------------ 5 Watch list
    k = K("finance", header=80); g = k.grid; g.row("cards", k.t["card_px"]); g.row("main", None)
    five = P.topn_filter("topFive", "Loan", "Borrower", "_Measures", "Loans", 5); sect = P.topn_filter("topSectors", "Loan", "Sector", "_Measures", "Extra If Impaired", 5)
    out["PageWatch"] = ("Watch list", k, k.shell("Headline Watch", "Footer", nav_width=NAV) + picks(k) + [
        k.card("kpis", g.at("cards", 0, 12), [("Call First Count", "Loans to call first", "Ref Call First"), ("Call First Balance", "Balance of these loans", "Ref Call Balance"), ("Extra If Impaired", "Extra allowance if all become impaired", "Ref Extra Impaired"), ("Top Five Share", "Share owed by the five largest borrowers", "Ref Top Five")],
               "Four figures: loans to call first, their balance, the extra allowance at stake, and the share of the five largest borrowers.", units={"Call First Balance": mil, "Extra If Impaired": mil}),
        k.table("calls", g.at("main", 0, 8), [k.col("Loan", "Borrower"), k.col("Loan", "Loan"), k.col("Product", "Product"), k.col("Loan", "Sector"), k.m("Call First Balance", "Balance"), k.m("Extra If Impaired", "At stake"), k.col("Watch Loan", "Sign Text", "Warning signs")], ("text", "Loans to call first, most at stake on top"), ("text", "Ringgit; at stake is the extra allowance if the loan becomes impaired"),
                "Table of loans with two or more warning signs, largest amount at stake first.", sort=P.by_measure("_Measures", "Extra If Impaired")),
        k.chart("where", "clusteredBarChart", g.at("main", 8, 4, (0, [None, 192])), k.col("Loan", "Sector"), [k.m("Extra If Impaired", "At stake")], ("text", "At stake by sector"), ("text", "Five largest, RM thousand"), "Bar chart of the amount at stake by sector.", colours=["anchor"], labels=True, units=1000, precision=0, sort=P.by_measure("_Measures", "Extra If Impaired"), filters=[sect]),
        k.table("largest", g.at("main", 8, 4, (1, [None, 192])), [k.col("Loan", "Borrower"), k.col("Loan", "Sector"), k.m("Loans", "Loans"), k.m("Allowance", "Allowance")], ("text", "Five largest borrowers"), ("text", "RM thousand"), "Table of the five largest borrowers with loans and allowance.", units={"Loans": 1000, "Allowance": 1000}, precision=0, sort=P.by_measure("_Measures", "Loans"), filters=[five])])
    # ------------------------------------------------ 6 Model check
    k = K("finance", header=80); g = k.grid; g.row("cards", k.t["card_px"]); g.row("main", None)
    out["PageModel"] = ("Model", k, k.shell("Headline Model", "Footer", nav_width=NAV) + picks(k) + [
        k.card("kpis", g.at("cards", 0, 12), [("Defaults Expected", "Defaults the model expected", "Ref Tested"), ("Defaults Happened", "Defaults that happened", "Ref Happened", "Colour Happened"), ("Ranking Score", "Ranking score on later loans", "Ref Score"), ("Settled Written Off", "Written off on settled loans", "Ref Settled")],
               "Four figures: defaults expected, defaults that happened, ranking score and amount written off.", units={"Settled Written Off": mil}),
        k.chart("products", "clusteredBarChart", g.at("main", 0, 4), k.col("Product", "Product"), [k.m("Defaults Expected", "Expected"), k.m("Defaults Happened", "Happened")], ("text", "Defaults by product"), ("text", "Loans of October 2025, next 12 months"), "Bar chart of defaults expected and happened by product.", colours=["ink_3", "anchor"], labels=True, sort=P.by_measure("_Measures", "Defaults Happened")),
        k.chart("groups", "clusteredColumnChart", g.at("main", 4, 4), k.col("Model Test", "Risk Group"), [k.m("Rate Expected", "Expected"), k.m("Rate Happened", "Happened")], ("text", "Default rate by risk group"), ("text", "Five equal groups, riskiest first"), "Column chart of the default rate expected and happened by risk group.", colours=["ink_3", "anchor"], labels=True, sort=P.by_column("Model Test", "Risk Group")),
        k.table("settled", g.at("main", 8, 4), [k.col("Product", "Product"), k.m("Settled Count", "Loans"), k.m("Settled Expected", "Expected"), k.m("Settled Written Off", "Written off"), k.m("Settled Gap", "Gap")], ("text", "Loss on settled loans"), ("text", "36 months, RM thousand"), "Table of expected loss and write-offs on settled loans by product.", total=True, units={n: 1000 for n in ("Settled Expected", "Settled Written Off", "Settled Gap")}, precision=0, sort=P.by_measure("_Measures", "Settled Written Off"))])
    # ------------------------------------------------ 7 Guide
    k = K("finance", header=48); g = k.grid; g.row("top", 208); g.row("low", None, section=False)
    out["PageGuide"] = ("Guide", k, k.shell(("text", "How to read this report, and what it assumes"), "Footer", nav_width=NAV) + [
        k.table("pages", g.at("top", 0, 12), [k.col("Guide Page", "Page"), k.col("Guide Page", "Question", "Question it answers"), k.col("Guide Page", "How to use it")], ("text", "Pages"), None, "Table of the pages and the question each one answers.", sort=P.by_column("Guide Page", "Page")),
        k.table("words", g.at("low", 0, 5), [k.col("Word", "Term"), k.col("Word", "Meaning")], ("text", "Words"), None, "Table of terms and what they mean.", sort=P.by_column("Word", "Term")),
        k.table("assume", g.at("low", 5, 7), [k.col("Assumption", "Assumption"), k.col("Assumption", "Used"), k.col("Assumption", "Basis")], ("text", "What the calculation assumes"), None, "Table of the assumptions and their basis.", sort=P.by_column("Assumption", "Assumption"))])
    return out
