"""Words of the Guide page. Assumptions are written from settings.py, so they cannot drift from the calculation."""
import settings as S
GUIDE_PAGES = [("Overview", "Is the book getting worse, and is the allowance enough?", "Start here. Figures are for the last month end."),
               ("Movement", "What moved the allowance this year?", "Read the bridge from left to right. The journal is ready to post."),
               ("Stages", "Which loans changed stage, and why?", "Find where Stage 2 is growing."),
               ("Stress test", "What if the economy turns?", "Move a slider. Every loan is recalculated."),
               ("Watch list", "Which borrowers come first?", "Call from the top of the table."),
               ("Model", "Did the default model get it right?", "Compare forecast and outcome by product.")]
WORDS = [("Allowance", "Money set aside for expected credit losses (MFRS 9)"), ("Stage 1", "No clear rise in risk. Allowance covers the next 12 months"), ("Stage 2", "Risk has clearly risen. Allowance covers the whole life of the loan"),
         ("Stage 3", "Impaired: payments over 90 days late"), ("Charge", "Cost in profit for raising the allowance"), ("Booked", "The allowance at today's outlook, before any slider"), ("Worse case", "The worse of three scenarios, as if it were certain"), ("Warning sign", "Late payment, lower rating, limit almost used, or default chance up")]
_w = S.SCENARIOS
ASSUMPTIONS = [("Loans", "Made up", "The lender is invented"), ("Unemployment rate", "Real, monthly", "DOSM, CC BY 4.0"),
    ("Scenario weights", f"{_w['Better']['weight']:.0%} better, {_w['Base']['weight']:.0%} base, {_w['Worse']['weight']:.0%} worse", "Our assumption"),
    ("Worse case", f"Unemployment +{_w['Worse']['du']} points, property {_w['Worse']['dp']:.0%}", "Our assumption"),
    ("One point more unemployment", "Defaults up {:.0%} to {:.0%}".format(*(lambda x: (min(x), max(x)))([__import__("math").exp(p["beta"]) - 1 for p in S.PRODUCTS.values()])), "Our assumption, by product"),
    ("Move to Stage 2", f"30 days late, rating down {S.SICR_NOTCH}, or default chance x{S.SICR_RATIO}", "30 days: MFRS 9. Rest: ours"),
    ("Leave Stage 2", f"After {S.PROBATION} clean months", "Our assumption"), ("Scenarios last", f"{S.SHOCK_YEARS} years, then the long-run rate", "Our assumption"),
    ("Default model", "Trained on November 2023 to October 2024", "Tested on October 2025 loans"), ("After write-off", "No later recoveries counted", "Keeps the bridge simple")]
