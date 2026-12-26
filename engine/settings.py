"""Every assumption of the loss calculation in one place. The model reads the same values from data/setting.csv, product.csv and scenario.csv."""
SEED = 20261226
MONTHS = [(2023, 11), (2023, 12)] + [(y, m) for y in (2024, 2025) for m in range(1, 13)] + [(2026, m) for m in range(1, 11)]   # 36 month ends, November 2023 to October 2026
LENDER = "Seri Lembayung Credit"
PRODUCTS = {  # secured on, size (median RM, sigma), term in months, yearly rate, share of new loans, loans at the start, sensitivity to unemployment, selling cost, loss floor, years to sell, unsecured loss, early closing a month
    "Housing loan":         dict(order=1, group="Household", security="Property", med=260e3, sig=0.45, term=(240, 372), rate=0.043, start=1120, share=0.30, beta=0.32, cost=0.15, floor=0.10, sell=2.0, lgd=0.40, prepay=0.004, risk=0.62),
    "Hire purchase":        dict(order=2, group="Household", security="Vehicle",  med=52e3,  sig=0.35, term=(60, 108),  rate=0.056, start=1060, share=0.28, beta=0.30, cost=0.18, floor=0.20, sell=0.5, lgd=0.45, prepay=0.007, risk=0.95),
    "Personal loan":        dict(order=3, group="Household", security="None",     med=26e3,  sig=0.45, term=(24, 84),   rate=0.098, start=800, share=0.18, beta=0.36, cost=0.0,  floor=0.60, sell=0.0, lgd=0.70, prepay=0.011, risk=1.55),
    "SME term loan":        dict(order=4, group="Business",  security="Property", med=420e3, sig=0.70, term=(48, 120),  rate=0.066, start=450, share=0.12, beta=0.42, cost=0.20, floor=0.15, sell=2.0, lgd=0.55, prepay=0.007, risk=1.05),
    "SME revolving credit": dict(order=5, group="Business",  security="None",     med=360e3, sig=0.62, term=(24, 24),   rate=0.078, start=385, share=0.12, beta=0.46, cost=0.0,  floor=0.50, sell=0.0, lgd=0.58, prepay=0.006, risk=1.05),
}
GRADE_PD = [0.0020, 0.0040, 0.0080, 0.0150, 0.0300, 0.0580, 0.1050, 0.1900]        # used to make the data; the default model never sees it
SCENARIOS = {  # weight, unemployment against today in points, property prices against today
    "Better": dict(order=1, weight=0.15, du=-0.4, dp=0.05),
    "Base":   dict(order=2, weight=0.60, du=0.0,  dp=0.0),
    "Worse":  dict(order=3, weight=0.25, du=1.5,  dp=-0.15),
}
SHOCK_YEARS = 3             # the scenarios move the first three years; after that the default rate returns to its long-run level
REVOLVING_LIFE = 24         # months of expected life of a revolving line
CCF = 0.40                  # share of the unused limit expected to be drawn before default
SICR_RATIO, SICR_ADD = 2.5, 0.010       # Stage 2 when the 12-month default chance is 2.5 times and 1 point above the day the loan was made
SICR_DPD_BUCKET = 2                     # or when payments are more than 30 days late
PROBATION = 3                           # clean month ends before a loan leaves Stage 2
SICR_NOTCH = 3                          # or when the rating has fallen three grades or more
LATE = ["Up to date", "1 to 30 days", "31 to 60 days", "61 to 90 days", "Over 90 days"]
FADE = [1.0, 0.75, 0.5]                 # weight on the loan's own default rate in years 1 to 3; the rest, and every later year, is the product's long-run rate
REASON = ["Not in Stage 2 or 3", "Over 90 days late", "Over 30 days late", "Rating fell 3 grades", "Default chance up 2.5 times", "Waiting for 3 clean months"]
WATCH_LIMIT = 0.90                      # a revolving line used to this share is a warning sign
TRAIN = range(0, 12)                    # month ends November 2023 to October 2024; outcomes run to October 2025
TEST = 23                               # month end October 2025; outcomes run to October 2026, later than anything in training
