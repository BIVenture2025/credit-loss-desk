# Build record: Credit Loss Desk

Built and published on 26 and 27 December 2026.

## Decisions
| Decision | Why |
|---|---|
| A loan leaves Stage 2 only after three clean month ends | Without it the same loans moved in and out every month |
| The scenarios change the first three years; later years use the product's long-run default rate | Nobody can forecast unemployment ten years out |
| Loss after a default is what remains after selling the security, never below a floor. Unsecured loans use a fixed share | A valuation is not a sale |
| The sliders recalculate from one row per loan and year (32,722 rows), not from the full history | Fast enough to move a slider and read the answer |
| The data is packed inside the published model | It opens and refreshes on any computer |

## Faults found while building, and how
| Fault | Found by |
|---|---|
| Loans closed in the warm-up months came back to life | The second calculation: write-offs did not match the movement |
| Three bars highlighted, not one | Looking at the page: a sort column kept its filter inside the measure |
| Slider handles stood at the left end | Looking at the page: the slider column needs a `ParameterMetadata` property |
| A group with no impaired loans showed an empty share, not 0.00% | Reading the raw query result of the published model |
| The third slider's hover buttons covered the Region filter | Using the published report by hand |
| Cards read "+RM 0.0M" when a filter made the amount small | Using the published report by hand, with a product and a region picked |
| Bold text fell back to a serif font without Windows fonts | Opening the public link in a browser on another system |

## Assumptions
All in `engine/settings.py`, and listed on the report's Guide page. The 30-day and 90-day lateness rules follow MFRS 9. The scenario weights
(15% better, 60% base, 25% worse), the other stage rules and the effect of unemployment on defaults are this project's own.

## Limits
- The loans are made up. The weakening in revolving credit was put into the data on purpose, to test whether the report finds it.
- The default model learned from November 2023 to October 2024 and is used on every month, so for those twelve months it has seen the outcome.
- No recoveries after a write-off. No gross domestic product or interest rate in the scenarios.
- Property price changes are assumptions, not a published index.
- Interest on impaired loans and changed (modified) loans are not covered.
- Account numbers in the journal are examples.
