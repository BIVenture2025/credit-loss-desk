# Credit Loss Desk: is the loan loss allowance enough, and what if the economy turns?

A seven-page Power BI report for a lender's credit and finance teams. It states the MFRS 9 (IFRS 9) loss allowance of one month end, says
what moved it, and lets you stress it: move a slider and every loan is recalculated inside the report. It also shows where its own
default model was wrong.

**Seri Lembayung Credit is an invented lender and all 5,181 loans are made up.** The monthly unemployment rate is real
(Department of Statistics Malaysia, OpenDOSM, CC BY 4.0).

**[Open the live report](https://app.powerbi.com/view?r=eyJrIjoiNWRmYTFmMjQtNGIxYi00M2IxLWE4MWMtNDYxMWU3MjQyMjZiIiwidCI6IjQ5MDk0YTAyLTRjNzktNGEyYy1iZDdmLThlZTBmMjgzN2Y0MSJ9)**, no sign-in needed.

**Rebuild guide:** https://biventure2025.github.io/credit-loss-desk/docs/guide.html

![Overview page](docs/img/overview.jpg)

![Stress test page](docs/img/stress_test.jpg)

## What the sample data shows

- The allowance rose 89% in ten months, to **RM 7.4M**. One product, revolving credit to small businesses, explains all of the rise.
- With unemployment up 2 points and property prices down 20%, the allowance goes to **RM 13.3M**.
- The default model expected 4 defaults in revolving credit. **14 happened.** It was trained before that product weakened, and the
  report says so on its own page.
- 127 loans, RM 25.5M, show two or more warning signs. They are listed in the order to call.

## Open it in two minutes

Download this repository, open `report/P47_CreditLossDesk.pbip` in Power BI Desktop and press **Refresh**. The sample data is packed
inside the model, so there is no path to set and nothing to sign in to.

## How it is built

| Folder | What is in it |
|---|---|
| `engine/` | Python that makes the loan book, fits the default model, works out the allowance for 36 month ends, and writes the Power BI model and report |
| `engine/settings.py` | Every assumption in one place: scenario weights, stage rules, loss floors |
| `engine/recount.py`, `engine/stress_check.py` | A second calculation, written apart from the first |
| `data/` | The unemployment rate. The loan files appear here when you run `build_data.py` |
| `report/` | The finished Power BI project: 134 measures, 9 DAX functions, 7 pages |
| `checks/` | 68 expected figures, the query that reads them from the model, and the tool that compares |
| `service/` | A script that puts the model and report in your own Power BI workspace |
| `kit/` | The theme generator and helpers the page builder uses |
| `docs/` | Rebuild guide and build record |

## How it was checked

- All 117,303 monthly loan allowances equal a second calculation, to within half a ringgit each.
- Four mistakes were planted on purpose. The second calculation caught all four.
- 6 slider settings, worked out again outside Power BI, give the same allowance.
- 68 of 68 figures in the published model equal a count from the raw files, 21 of them under a product and region filter.

## Known limits

The scenarios, their weights and the effect of unemployment on defaults are assumptions, not a central bank's or an auditor's. Property
prices do not come from a published index. The report counts no recoveries after a write-off. The default model has seen the first
twelve months it is used on. This is a demonstration and not a set of accounts. The full list is in [docs/BUILD_RECORD.md](docs/BUILD_RECORD.md).

## Licence and contact

Code: MIT. Unemployment data: Department of Statistics Malaysia, [OpenDOSM](https://open.dosm.gov.my/), CC BY 4.0, read on 26 December 2026.

Built by Yeong Wai Son, Kuala Lumpur · waisonyeong@gmail.com · [Portfolio](https://biventure2025.github.io)
