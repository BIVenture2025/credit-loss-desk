"""The report's 134 measures and 9 DAX functions, each with a description."""
FM = {"rm": '"""RM ""#,0"', "rmS": '"""+RM ""#,0;""-RM ""#,0;""RM 0"""', "pct1": "0.0%", "pct2": "0.00%", "pctS": "+0%;-0%;0%", "int": "#,0", "one": "#,0.0", "pts": "+0.0;-0.0;0.0"}
COLOURS = [("Good", "good"), ("Watch", "watch"), ("Bad", "bad"), ("Quiet", "ink"), ("Bar", "anchor"), ("Muted", "ink_3"), ("Accent", "accent")]
FUNCTIONS = [
    ("Local.AtMonth", "( amountExpr : SCALAR EXPR, monthIndex : INT64 )", "CALCULATE ( amountExpr, REMOVEFILTERS ( 'Month' ), 'Month'[Month Index] = monthIndex )", "A balance at one month end, whatever months are selected. @param amountExpr the amount. @param monthIndex the month to read."),
    ("Local.Moved", "( causeKind : STRING, afterIndex : INT64, toIndex : INT64 )", "CALCULATE (\n    SUM ( Movement[Amount] ),\n    REMOVEFILTERS ( 'Month' ),\n    'Month'[Month Index] > afterIndex,\n    'Month'[Month Index] <= toIndex,\n    KEEPFILTERS ( 'Cause'[Kind] = causeKind )\n)",
     "Movement of the allowance between two month ends for one kind of cause. @param causeKind Charge or Written off. @param afterIndex month end the period starts after. @param toIndex month end it runs to."),
    ("Local.StageShare", "( partExpr : SCALAR EXPR, wholeExpr : SCALAR EXPR, stageName : STRING )", "IF ( NOT ISBLANK ( wholeExpr ), DIVIDE ( CALCULATE ( partExpr, KEEPFILTERS ( 'Stage'[Stage] = stageName ) ), wholeExpr ) + 0 )", "The part of an amount that sits in one stage, against a whole. Zero, not blank, when the whole exists and the stage is empty. @param partExpr amount read in the stage. @param wholeExpr amount to divide by. @param stageName Stage 1, Stage 2 or Stage 3."),
    ("Local.ShareText", "( partValue : DOUBLE, wholeValue : DOUBLE, pattern : STRING, tailText : STRING )", "FORMAT ( DIVIDE ( partValue, wholeValue ), pattern ) & tailText", "A share as text with words after it. @param partValue part. @param wholeValue whole. @param pattern number format. @param tailText words that follow."),
    ("Local.PointsText", "( nowShare : DOUBLE, thenShare : DOUBLE )", "FORMAT ( ( nowShare - thenShare ) * 100, \"+0.00;-0.00;0.00\" ) & \" points since \" & [Text Year Start]", "Change of a share in percentage points since last December. @param nowShare share now. @param thenShare share last December."),
    ("Local.AtRise", "( stepRise : DOUBLE )", "CALCULATE ( [Stressed Allowance], 'Unemployment Rise'[Unemployment Rise] = stepRise )", "The allowance with one rise in unemployment. @param stepRise points added."),
    ("Local.Setting", "( settingName : STRING )", "LOOKUPVALUE ( Setting[Value], Setting[Setting], settingName )", "One value from the settings table. @param settingName the name as stored."),
    ("Local.Millions", "( amount : DOUBLE )", 'SWITCH ( TRUE (), ROUND ( amount, -3 ) = 0, "RM 0", ABS ( amount ) >= 1000000, FORMAT ( amount, """RM ""#,0,,.0""M""" ), FORMAT ( amount, """RM ""#,0,""K""" ) )', "Ringgit as text: in millions, or in thousands below one million. @param amount ringgit."),
    ("Local.NoSliders", "( amountExpr : SCALAR EXPR )", "CALCULATE ( amountExpr, REMOVEFILTERS ( 'Unemployment Rise' ), REMOVEFILTERS ( 'Property Fall' ), REMOVEFILTERS ( 'Worse Weight' ) )", "A stress figure with every slider at rest. @param amountExpr the figure."),
]
M = []
def m(name, dax, fmt, folder, doc): M.append((name, dax, fmt, folder, doc))
# ---- the book
m("Latest Index", "MAX ( 'Month'[Month Index] )", "int", "Time", "Number of the last month end in the selection.")
m("Year Start Index", "VAR LastYear = MAX ( 'Month'[Year] ) - 1\nVAR Result = CALCULATE ( MAX ( 'Month'[Month Index] ), REMOVEFILTERS ( 'Month' ), 'Month'[Year] = LastYear )\nRETURN\n\tResult", "int", "Time", "Number of the last December before the selected month: the start of the year.")
m("Loans", "Local.AtMonth ( SUM ( 'Loan Month'[Balance] ), [Latest Index] )", "rm", "Book", "Loans outstanding at the last month end selected, in ringgit.")
m("Loans At Year Start", "Local.AtMonth ( SUM ( 'Loan Month'[Balance] ), [Year Start Index] )", "rm", "Book", "Loans outstanding last December, in ringgit.")
m("Loan Count", "Local.AtMonth ( COUNTROWS ( 'Loan Month' ), [Latest Index] )", "int", "Book", "Number of loans at the last month end selected.")
m("Allowance", "Local.AtMonth ( SUM ( 'Loan Month'[Allowance] ), [Latest Index] )", "rm", "Allowance", "Allowance for credit losses at the last month end selected, in ringgit. A balance: months are never added together.")
m("Allowance At Year Start", "Local.AtMonth ( SUM ( 'Loan Month'[Allowance] ), [Year Start Index] )", "rm", "Allowance", "Allowance last December, in ringgit.")
m("Allowance Change", "[Allowance] - [Allowance At Year Start]", "rmS", "Allowance", "Change in the allowance since last December, in ringgit.")
m("Allowance Change Share", "DIVIDE ( [Allowance Change], [Allowance At Year Start] )", "pctS", "Allowance", "Change in the allowance since last December, as a share.")
m("Allowance Share Of Loans", "DIVIDE ( [Allowance], [Loans] )", "pct2", "Allowance", "Allowance as a share of loans outstanding.")
m("Impaired Loans", "CALCULATE ( [Loans], KEEPFILTERS ( 'Stage'[Stage] = \"Stage 3\" ) )", "rm", "Book", "Loans in Stage 3: payments over 90 days late, in ringgit.")
m("Impaired Share", "Local.StageShare ( [Loans], [Loans], \"Stage 3\" )", "pct2", "Book", "Impaired loans as a share of all loans (the gross impaired loans ratio).")
m("Impaired Share At Year Start", "Local.StageShare ( [Loans At Year Start], [Loans At Year Start], \"Stage 3\" )", "pct2", "Book", "The impaired share last December.")
m("Stage 2 Loans", "CALCULATE ( [Loans], KEEPFILTERS ( 'Stage'[Stage] = \"Stage 2\" ) )", "rm", "Book", "Loans whose risk has clearly risen, in ringgit.")
m("Stage 2 Share", "Local.StageShare ( [Loans], [Loans], \"Stage 2\" )", "pct1", "Book", "Stage 2 loans as a share of all loans.")
m("Top Product", "VAR Ranked = CALCULATETABLE ( TOPN ( 1, VALUES ( 'Product'[Product] ), [Allowance Change], DESC ), REMOVEFILTERS ( 'Month' ), ALLSELECTED ( 'Product' ) )\nRETURN\n\tMAXX ( Ranked, 'Product'[Product] )", "", "Allowance", "The product whose allowance grew most this year.")
m("Allowance Top Product", "VAR TopName = [Top Product]\nRETURN\n\tCALCULATE ( [Allowance], KEEPFILTERS ( 'Product'[Product] = TopName ) )", "rm", "Allowance", "Allowance of the product that grew most, in ringgit.")
m("Allowance Other Products", "[Allowance] - [Allowance Top Product]", "rm", "Allowance", "Allowance of all other products, in ringgit.")
m("Top Product Share Of Change", "VAR TopName = [Top Product]\nRETURN\n\tDIVIDE ( CALCULATE ( [Allowance Change], KEEPFILTERS ( 'Product'[Product] = TopName ) ), [Allowance Change] )", "0%", "Allowance", "Share of this year's rise that comes from the product that grew most. Above 100% when the others fell.")
# ---- the stress calculation: same formula as the engine, from the Loan Year table
m("Rise Chosen", "SELECTEDVALUE ( 'Unemployment Rise'[Unemployment Rise], 0 )", "pts", "Stress inputs", "Points added to unemployment by the slider; 0 when it is not used.")
m("Fall Chosen", "DIVIDE ( SELECTEDVALUE ( 'Property Fall'[Property Fall], 0 ), 100 )", "0%", "Stress inputs", "Fall in property prices set by the slider; 0 when it is not used.")
m("Worse Weight Booked", "CALCULATE ( SUM ( Scenario[Weight] ), REMOVEFILTERS ( Scenario ), Scenario[Scenario] = \"Worse\" )", "0%", "Stress inputs", "Weight of the worse scenario in the booked allowance.")
m("Worse Weight Chosen", "COALESCE ( DIVIDE ( SELECTEDVALUE ( 'Worse Weight'[Worse Weight] ), 100 ), [Worse Weight Booked] )", "0%", "Stress inputs", "Weight of the worse scenario set by the slider; the booked weight when it is not used.")
m("Case Weight", "VAR WorseWeight = [Worse Weight Chosen]\nVAR OwnWeight = SUM ( Scenario[Weight] )\nRETURN\n\tIF ( SELECTEDVALUE ( Scenario[Scenario] ) = \"Worse\", WorseWeight, OwnWeight * DIVIDE ( 1 - WorseWeight, 1 - [Worse Weight Booked] ) )", "0%", "Stress inputs", "Weight of one scenario. The better and base scenarios share what the worse one leaves.")
m("Case Unemployment", "Local.Setting ( \"Unemployment today, %\" ) + SUM ( Scenario[Unemployment Change] ) + [Rise Chosen]", "0.0", "Stress inputs", "Unemployment rate in one scenario, in percent, with the slider added.")
m("Case Property Price", "SUM ( Scenario[Property Price Change] ) - [Fall Chosen]", "+0%;-0%;0%", "Stress inputs", "Change in property prices in one scenario, with the slider added.")
m("Risk Factor", "VAR Effect = SELECTEDVALUE ( 'Product'[Unemployment Effect] )\nVAR Gap = [Case Unemployment] - Local.Setting ( \"Unemployment in the training months, %\" )\nRETURN\n\tEXP ( Effect * Gap )", "0.00", "Stress parts", "How many times the default rate rises for one product in one scenario.")
m("Mean Risk Factor", "SUMX ( ALL ( Scenario ), [Case Weight] * [Risk Factor] )", "0.00", "Stress parts", "The risk factor over all scenarios, weighted. Stage 2 is decided on it.")
m("Case Loss Of Product", """VAR Factor = [Risk Factor]
VAR MeanFactor = [Mean Risk Factor]
VAR PriceFactor = 1 + SELECTEDVALUE ( 'Product'[Property Security] ) * [Case Property Price]
VAR LossFloor = SELECTEDVALUE ( 'Product'[Loss Floor] )
VAR LossUnsecured = SELECTEDVALUE ( 'Product'[Unsecured Loss] )
VAR HasSecurity = SELECTEDVALUE ( 'Product'[Has Security] ) = 1
VAR Result =
	SUMX (
		FILTER ( 'Loan Year', 'Loan Year'[Year Ahead] = 1 || MeanFactor >= 'Loan Year'[Stage 2 Trigger] ),
		VAR DefaultChance =
			IF (
				'Loan Year'[Impaired] = 1,
				1,
				EXP ( - Factor * 'Loan Year'[Shock Start] - 'Loan Year'[Long Run Start] ) - EXP ( - Factor * 'Loan Year'[Shock End] - 'Loan Year'[Long Run End] )
			)
		VAR LossShare = IF ( HasSecurity, MAX ( LossFloor, 1 - 'Loan Year'[Security Cover] * PriceFactor ), LossUnsecured )
		RETURN
			'Loan Year'[Discounted Balance] * DefaultChance * LossShare
	)
RETURN
	Result""", "rm", "Stress parts", "Expected loss of one product in one scenario, loan by loan and year by year. Loans in Stage 1 count one year, loans in Stage 2 their whole life.")
m("Case Allowance", "SUMX ( VALUES ( 'Product'[Product] ), [Case Loss Of Product] )", "rm", "Stress", "Allowance if one scenario were certain, in ringgit. October 2026 loans.")
m("Case Allowance Shown", "IF ( HASONEVALUE ( Scenario[Scenario] ), [Case Allowance], [Stressed Allowance] )", "rm", "Stress", "Allowance of one scenario; on the total line the weighted allowance, in ringgit.")
m("Case Unemployment Shown", "IF ( HASONEVALUE ( Scenario[Scenario] ), [Case Unemployment] )", "0.0", "Stress", "Unemployment rate of one scenario, in percent; empty on the total line.")
m("Case Price Shown", "IF ( HASONEVALUE ( Scenario[Scenario] ), [Case Property Price] )", "+0%;-0%;0%", "Stress", "Change in property prices of one scenario; empty on the total line.")
m("Case Weight Shown", "SUMX ( Scenario, [Case Weight] )", "0%", "Stress", "Weight of one scenario; 100% on the total line.")
m("Stressed Allowance", "SUMX ( Scenario, [Case Weight] * [Case Allowance] )", "rm", "Stress", "Allowance with the sliders applied, weighted over the three scenarios, in ringgit. Equals the booked allowance when no slider is used.")
m("Booked Allowance", "Local.NoSliders ( [Stressed Allowance] )", "rm", "Stress", "Allowance at today's outlook, recalculated from the loans, in ringgit.")
m("Extra Allowance", "[Stressed Allowance] - [Booked Allowance]", "rmS", "Stress", "Extra allowance needed under the sliders, in ringgit.")
m("Extra Allowance Share", "DIVIDE ( [Extra Allowance], [Booked Allowance] )", "pctS", "Stress", "Extra allowance as a share of the booked allowance.")
m("Worse Case Allowance", "CALCULATE ( [Case Allowance], REMOVEFILTERS ( Scenario ), Scenario[Scenario] = \"Worse\", REMOVEFILTERS ( 'Unemployment Rise' ), REMOVEFILTERS ( 'Property Fall' ), 'Worse Weight'[Worse Weight] = 100 )", "rm", "Stress", "Allowance if the worse scenario were certain, in ringgit.")
m("Worse Case Shortfall", "[Worse Case Allowance] - [Booked Allowance]", "rmS", "Stress", "What the booked allowance lacks if the worse scenario happens, in ringgit.")
m("Allowance At Rise", "Local.AtRise ( SELECTEDVALUE ( 'Rise Step'[Rise Step] ) )", "rm", "Stress", "The allowance for each rise in unemployment on the curve, with the other sliders applied.")
m("Allowance At Rise Today", "CALCULATE ( Local.AtRise ( SELECTEDVALUE ( 'Rise Step'[Rise Step] ) ), REMOVEFILTERS ( 'Property Fall' ), REMOVEFILTERS ( 'Worse Weight' ) )", "rm", "Stress", "The same curve with property prices and weights as booked.")
_mv = "VAR BookedFactor = Local.NoSliders ( [Mean Risk Factor] )\n\t\tVAR NewFactor = [Mean Risk Factor]\n\t\tRETURN\n\t\t\tCALCULATE ( %s, 'Loan Year'[Year Ahead] = 1, 'Loan Year'[Impaired] = 0, 'Loan Year'[Stage 2 Trigger] > BookedFactor, 'Loan Year'[Stage 2 Trigger] <= NewFactor )"
m("Loans Moving To Stage 2", "SUMX (\n\tVALUES ( 'Product'[Product] ),\n\t\t" + _mv % "COUNTROWS ( 'Loan Year' )" + "\n) + 0", "int", "Stress", "Loans that would move from Stage 1 to Stage 2 under the sliders.")
m("Balance Moving To Stage 2", "SUMX (\n\tVALUES ( 'Product'[Product] ),\n\t\t" + _mv % "SUM ( 'Loan Year'[Balance Today] )" + "\n) + 0", "rm", "Stress", "Balance of the loans that would move to Stage 2, in ringgit.")
# ---- words
m("Text Month", "FORMAT ( MAX ( 'Month'[Month End] ), \"mmmm yyyy\" )", "", "Words", "The last month end as text.")
m("Text Year Start", "\"December \" & ( MAX ( 'Month'[Year] ) - 1 )", "", "Words", "The start of the year as text.")
m("Footer", "\"Loans are made up for \" & \"Seri Lembayung Credit, an invented lender. Unemployment: Department of Statistics Malaysia, CC BY 4.0. Data to \" & [Text Month]", "", "Words", "Source and date line.")
m("Ref Loans", "FORMAT ( DIVIDE ( [Loans] - [Loans At Year Start], [Loans At Year Start] ), \"+0.0%;-0.0%;0.0%\" ) & \" since \" & [Text Year Start]", "", "Card notes", "Change in loans since December.")
m("Ref Allowance", "FORMAT ( [Allowance Change Share], \"+0%;-0%;0%\" ) & \" since \" & [Text Year Start]", "", "Card notes", "Change in the allowance since December.")
m("Ref Impaired", "Local.PointsText ( [Impaired Share], [Impaired Share At Year Start] )", "", "Card notes", "Impaired share in December.")
m("Ref Worse", "Local.Millions ( [Worse Case Shortfall] ) & \" more than booked\"", "", "Card notes", "Gap between the worse case and the booked allowance.")
m("Colour Allowance Change", "IF ( [Allowance Change] > 0, [Colour Bad], [Colour Good] )", "", "Status", "Red when the allowance rose, green when it fell.")
m("Colour Impaired Change", "IF ( [Impaired Share] > [Impaired Share At Year Start], [Colour Bad], [Colour Good] )", "", "Status", "Red when the impaired share rose since December.")
m("Colour Top Product", "IF ( SELECTEDVALUE ( 'Product'[Product] ) = [Top Product], [Colour Accent], [Colour Bar] )", "", "Status", "The product that grew most stands out.")
m("Headline Overview", """VAR ShareOfRise = [Top Product Share Of Change]
VAR Direction = IF ( [Allowance Change] >= 0, "up ", "down " )
VAR FirstPart = "The allowance is " & Direction & FORMAT ( ABS ( [Allowance Change Share] ), "0%" ) & " this year to " & Local.Millions ( [Allowance] )
VAR SecondPart = IF ( [Allowance Change] > 0 && COUNTROWS ( ALLSELECTED ( 'Product'[Product] ) ) > 1, ". " & [Top Product] & IF ( ShareOfRise >= 1, " explains all of the rise", " explains " & FORMAT ( ShareOfRise, "0%" ) & " of the rise" ) )
RETURN
	IF ( ISBLANK ( [Allowance] ), "No loans in this selection", FirstPart & SecondPart )""", "", "Headlines", "Headline of the Overview page.")
m("Title Trend", "\"Allowance: \" & [Top Product] & \" against all other loans\"", "", "Titles", "Title of the trend chart; names the product that grew most.")
m("Sub Trend", "\"Month end, RM million, to \" & [Text Month]", "", "Titles", "Unit and period of the trend chart.")
m("Sub Since", "\"Since \" & [Text Year Start] & \", RM thousand\"", "", "Titles", "Period and unit of the change charts.")
m("Headline Stress", """VAR Moved = [Rise Chosen] <> 0 || [Fall Chosen] <> 0 || [Worse Weight Chosen] <> [Worse Weight Booked]
VAR RisePart = IF ( [Rise Chosen] <> 0, "unemployment up " & FORMAT ( [Rise Chosen], "0.0#" ) & " points" )
VAR FallPart = IF ( [Fall Chosen] <> 0, "property prices down " & FORMAT ( [Fall Chosen], "0%" ) )
VAR WeightPart = IF ( [Worse Weight Chosen] <> [Worse Weight Booked], "the worse case at " & FORMAT ( [Worse Weight Chosen], "0%" ) )
VAR Parts = FILTER ( { ( 1, RisePart ), ( 2, FallPart ), ( 3, WeightPart ) }, [Value2] <> "" ) -- allowed: order of the words
VAR Listed = CONCATENATEX ( Parts, [Value2], " and ", [Value1] )
RETURN
	SWITCH (
		TRUE (),
		ISBLANK ( [Booked Allowance] ), "No loans in this selection",
		NOT Moved, "At today's outlook the allowance is " & Local.Millions ( [Booked Allowance] ) & ". Move a slider to test it",
		"With " & Listed & ", the allowance goes from " & Local.Millions ( [Booked Allowance] ) & " to " & Local.Millions ( [Stressed Allowance] )
	)""", "", "Headlines", "Headline of the Stress test page; follows the sliders.")
m("Ref Booked", "Local.ShareText ( [Booked Allowance], [Loans], \"0.00%\", \" of loans\" )", "", "Card notes", "Booked allowance as a share of loans.")
m("Ref Stressed", "Local.ShareText ( [Stressed Allowance], [Loans], \"0.00%\", \" of loans\" )", "", "Card notes", "Stressed allowance as a share of loans.")
m("Ref Extra", "FORMAT ( [Extra Allowance Share], \"+0%;-0%;0%\" ) & \" on the booked allowance\"", "", "Card notes", "Extra allowance as a share.")
m("Ref Moving", "Local.Millions ( [Balance Moving To Stage 2] ) & \" of loans\"", "", "Card notes", "Balance of the loans that would move.")
m("Colour Extra", "IF ( [Extra Allowance] > 0, [Colour Bad], [Colour Quiet] )", "", "Status", "Red when more allowance is needed.")
# ---- Movement
m("Charge This Year", "Local.Moved ( \"Charge\", [Year Start Index], [Latest Index] )", "rmS", "Movement", "Impairment charge to profit since the start of the year, in ringgit.")
m("Charge In Month", "Local.Moved ( \"Charge\", [Latest Index] - 1, [Latest Index] )", "rmS", "Movement", "Impairment charge to profit in the last month selected, in ringgit.")
m("Written Off This Year", "- Local.Moved ( \"Written off\", [Year Start Index], [Latest Index] )", "rm", "Movement", "Loans written off against the allowance since the start of the year, in ringgit.")
m("Written Off In Month", "- Local.Moved ( \"Written off\", [Latest Index] - 1, [Latest Index] )", "rm", "Movement", "Loans written off in the last month selected, in ringgit.")
m("Movement Step", "VAR StepKind = SELECTEDVALUE ( 'Cause'[Kind] )\nRETURN\n\tSWITCH ( StepKind, \"Opening\", [Allowance At Year Start], \"Charge\", [Charge This Year], \"Written off\", - [Written Off This Year] )", "rm", "Movement", "One step of the bridge from last December to the latest month end, in ringgit.")
m("Bridge Top", "VAR Highest = CALCULATE ( SUMX ( VALUES ( 'Cause'[Cause] ), MAX ( [Charge This Year], 0 ) ), REMOVEFILTERS ( 'Cause' ) )\nRETURN\n\t( [Allowance At Year Start] + Highest ) * ( 1 + Local.Setting ( \"Room above the bridge\" ) )", "rm", "Movement", "Top of the bridge chart axis: the highest possible step plus room for the labels, in ringgit.")
m("Movement Check", "[Allowance At Year Start] + [Charge This Year] - [Written Off This Year] - [Allowance]", "rm", "Movement", "Opening plus charge less write-offs less closing. Must be zero.")
m("Journal Debit", """VAR SideAmount =
	SUMX (
		'Journal Line',
		VAR ChargeAmount = [Charge In Month]
		RETURN
			SWITCH ( 'Journal Line'[Role], "Charge", MAX ( ChargeAmount, 0 ), "Allowance raised", MAX ( - ChargeAmount, 0 ), "Allowance used", [Written Off In Month] )
	)
RETURN
	IF ( SideAmount <> 0, SideAmount )""", "rm", "Movement", "Debit side of the month-end journal, in ringgit.")
m("Journal Credit", """VAR SideAmount =
	SUMX (
		'Journal Line',
		VAR ChargeAmount = [Charge In Month]
		RETURN
			SWITCH ( 'Journal Line'[Role], "Charge", MAX ( - ChargeAmount, 0 ), "Allowance raised", MAX ( ChargeAmount, 0 ), "Loans", [Written Off In Month] )
	)
RETURN
	IF ( SideAmount <> 0, SideAmount )""", "rm", "Movement", "Credit side of the month-end journal, in ringgit.")
m("Top Cause", "VAR Ranked = CALCULATETABLE ( TOPN ( 1, VALUES ( 'Cause'[Cause] ), [Charge This Year], DESC ), REMOVEFILTERS ( 'Cause' ) )\nRETURN\n\tMAXX ( Ranked, 'Cause'[Cause] )", "", "Movement", "The cause that added most to the allowance this year.")
m("Headline Movement", """VAR TopCause = [Top Cause]
VAR TopAmount = CALCULATE ( [Charge This Year], 'Cause'[Cause] = TopCause )
RETURN
	IF ( ISBLANK ( [Allowance] ), "No loans in this selection", "This year's charge to profit is " & Local.Millions ( [Charge This Year] ) & ". Largest cause: " & LOWER ( LEFT ( TopCause, 1 ) ) & MID ( TopCause, 2, 99 ) & " (" & Local.Millions ( TopAmount ) & ")" ) -- allowed: positions in a text""", "", "Headlines", "Headline of the Movement page.")
m("Ref Opening", "Local.ShareText ( [Allowance At Year Start], [Loans At Year Start], \"0.00%\", \" of loans\" )", "", "Card notes", "Opening allowance as a share of loans.")
m("Ref Charge", "Local.Millions ( [Charge In Month] ) & \" of it in \" & [Text Month]", "", "Card notes", "Charge of the last month.")
m("Settled This Year", "VAR StartIndex = [Year Start Index]\nVAR LastIndex = [Latest Index]\nRETURN\n\tCALCULATE ( COUNTROWS ( 'Settled Loan' ), REMOVEFILTERS ( 'Month' ), 'Month'[Month Index] > StartIndex, 'Month'[Month Index] <= LastIndex ) + 0", "int", "Movement", "Impaired loans settled this year.")
m("Ref Written Off", "\"On \" & [Settled This Year] + 0 & IF ( [Settled This Year] = 1, \" settled loan\", \" settled loans\" )", "", "Card notes", "Number of loans written off this year.")
m("Title Journal", "\"Journal for \" & [Text Month]", "", "Titles", "Title of the journal; names the month.")
m("Sub Bridge", "[Text Year Start] & \" to \" & [Text Month] & \", RM thousand\"", "", "Titles", "Period and unit of the bridge.")
# ---- Stages
m("Stage 2 Share At Year Start", "Local.StageShare ( [Loans At Year Start], [Loans At Year Start], \"Stage 2\" )", "pct1", "Book", "The Stage 2 share last December.")
m("Allowance On Stage 2", "Local.StageShare ( [Allowance], [Stage 2 Loans], \"Stage 2\" )", "pct1", "Allowance", "Allowance as a share of Stage 2 loans.")
m("Allowance On Stage 3", "Local.StageShare ( [Allowance], [Impaired Loans], \"Stage 3\" )", "pct1", "Allowance", "Allowance as a share of impaired loans.")
m("Loans Worse Since December", "CALCULATE ( [Loan Count], KEEPFILTERS ( 'Loan'[Stage Last December] = \"Stage 1\" ), KEEPFILTERS ( 'Stage'[Stage] <> \"Stage 1\" ) ) + 0", "int", "Book", "Loans in Stage 1 last December that are now in Stage 2 or 3. Latest month end only.")
m("Top Reason", "VAR Ranked = CALCULATETABLE ( TOPN ( 1, VALUES ( Reason[Reason] ), [Stage 2 Loans], DESC ), REMOVEFILTERS ( Reason ) )\nRETURN\n\tMAXX ( Ranked, Reason[Reason] )", "", "Book", "The reason that holds most Stage 2 loans.")
m("Headline Stages", """VAR TopReason = [Top Reason]
VAR ReasonShare = DIVIDE ( CALCULATE ( [Stage 2 Loans], Reason[Reason] = TopReason ), [Stage 2 Loans] )
RETURN
	IF (
		ISBLANK ( [Stage 2 Loans] ),
		"No loans in Stage 2 in this selection",
		"Stage 2 holds " & FORMAT ( [Stage 2 Share], "0.0%" ) & " of loans, against " & FORMAT ( [Stage 2 Share At Year Start] + 0, "0.0%" ) & " in " & [Text Year Start] & ". Main reason: " & LOWER ( TopReason ) & " (" & FORMAT ( ReasonShare, "0%" ) & ")"
	)""", "", "Headlines", "Headline of the Stages page.")
m("Ref Stage 2", "Local.PointsText ( [Stage 2 Share], [Stage 2 Share At Year Start] )", "", "Card notes", "Stage 2 share in December.")
m("Ref Worse Count", "\"Of \" & FORMAT ( CALCULATE ( [Loan Count], KEEPFILTERS ( 'Loan'[Stage Last December] = \"Stage 1\" ) ), \"#,0\" ) & \" still open\"", "", "Card notes", "Loans in Stage 1 last December and still open.")
m("Ref Cover", "IF ( ISBLANK ( [Allowance On Stage 3] ), \"No loans in Stage 3\", \"Stage 3: \" & FORMAT ( [Allowance On Stage 3], \"0.0%\" ) )", "", "Card notes", "Allowance on impaired loans.")
m("Colour Stage 2 Change", "IF ( [Stage 2 Share] > [Stage 2 Share At Year Start], [Colour Bad], [Colour Good] )", "", "Status", "Red when the Stage 2 share rose since December.")
m("Sub Month RM", "[Text Month] & \", RM thousand\"", "", "Titles", "Month and unit.")
m("Sub Matrix", "\"Number of loans still open in \" & [Text Month]", "", "Titles", "What the table counts.")
# ---- Watch list
m("Watch Count", "COUNTROWS ( 'Watch Loan' ) + 0", "int", "Watch list", "Loans with at least one warning sign, not impaired. Latest month end.")
m("Call First Count", "CALCULATE ( COUNTROWS ( 'Watch Loan' ), KEEPFILTERS ( 'Watch Loan'[Signs] >= Local.Setting ( \"Call first from this many warning signs\" ) ) ) + 0", "int", "Watch list", "Loans with two or more warning signs.")
m("Call First Balance", "CALCULATE ( SUM ( 'Watch Loan'[Balance] ), KEEPFILTERS ( 'Watch Loan'[Signs] >= Local.Setting ( \"Call first from this many warning signs\" ) ) )", "rm", "Watch list", "Balance of the loans to call first, in ringgit.")
m("Extra If Impaired", "CALCULATE ( SUM ( 'Watch Loan'[Extra If Impaired] ), KEEPFILTERS ( 'Watch Loan'[Signs] >= Local.Setting ( \"Call first from this many warning signs\" ) ) )", "rm", "Watch list", "Extra allowance if the loans to call first all become impaired, in ringgit.")
m("Top Five Loans", "SUMX ( TOPN ( Local.Setting ( \"Largest borrowers shown\" ), VALUES ( 'Loan'[Borrower] ), [Loans], DESC ), [Loans] )", "rm", "Watch list", "Loans of the largest borrowers, in ringgit.")
m("Top Five Share", "DIVIDE ( [Top Five Loans], [Loans] )", "pct1", "Watch list", "Share of all loans owed by the five largest borrowers.")
m("Largest Borrower", "MAXX ( VALUES ( 'Loan'[Borrower] ), [Loans] )", "rm", "Watch list", "Loans of the largest borrower, in ringgit.")
m("Headline Watch", "IF ( [Call First Count] = 0, \"No loan needs a first call in this selection\", \"Call \" & FORMAT ( [Call First Count], \"#,0\" ) & IF ( [Call First Count] = 1, \" loan first: \", \" loans first: \" ) & Local.Millions ( [Call First Balance] ) & \" with \" & Local.Setting ( \"Call first from this many warning signs\" ) & \" or more warning signs\" )", "", "Headlines", "Headline of the Watch list page.")
m("Ref Call First", "\"Of \" & FORMAT ( [Watch Count], \"#,0\" ) & \" with a warning sign\"", "", "Card notes", "Loans with any warning sign.")
m("Ref Call Balance", "Local.ShareText ( [Call First Balance], [Loans], \"0.0%\", \" of loans\" )", "", "Card notes", "Balance to call first as a share of loans.")
m("Ref Extra Impaired", "Local.ShareText ( [Extra If Impaired], [Allowance], \"+0%;-0%;0%\", \" on the booked allowance\" )", "", "Card notes", "Extra allowance as a share of the booked one.")
m("Ref Top Five", "\"Largest: \" & Local.Millions ( [Largest Borrower] )", "", "Card notes", "Loans of the largest borrower.")
# ---- Model check
m("Defaults Expected", "SUM ( 'Model Test'[Default Chance] )", "one", "Model check", "Defaults the model expected among the loans of October 2025, over 12 months.")
m("Defaults Happened", "SUM ( 'Model Test'[Defaulted] )", "int", "Model check", "Loans of October 2025 that became impaired within 12 months.")
m("Loans Tested", "COUNTROWS ( 'Model Test' )", "int", "Model check", "Loans in the test.")
m("Rate Expected", "DIVIDE ( [Defaults Expected], [Loans Tested] )", "pct1", "Model check", "Expected default rate.")
m("Rate Happened", "DIVIDE ( [Defaults Happened], [Loans Tested] )", "pct1", "Model check", "Default rate that happened.")
m("Ranking Score", "Local.Setting ( \"Ranking score, later loans\" )", "0.00", "Model check", "How well the model sorts later loans from risky to safe, all products together. 0.5 is guessing, 1 is perfect.")
m("Settled Expected", "SUM ( 'Settled Loan'[Expected Loss] )", "rm", "Model check", "Loss expected on impaired loans when they became impaired, in ringgit. Settled loans only.")
m("Settled Written Off", "SUM ( 'Settled Loan'[Written Off] )", "rm", "Model check", "Amount written off when those loans were settled, in ringgit.")
m("Settled Count", "COUNTROWS ( 'Settled Loan' )", "int", "Model check", "Impaired loans settled in the 36 months.")
m("Settled Gap", "[Settled Written Off] - [Settled Expected]", "rmS", "Model check", "Written off less expected. A minus means the losses were smaller than expected.")
m("Worst Product", "VAR Ranked = CALCULATETABLE ( TOPN ( 1, VALUES ( 'Product'[Product] ), [Defaults Happened] - [Defaults Expected], DESC ), ALLSELECTED ( 'Product' ) )\nRETURN\n\tMAXX ( Ranked, 'Product'[Product] )", "", "Model check", "The product where defaults passed the forecast most.")
m("Headline Model", """VAR WorstName = [Worst Product]
VAR WorstExpected = CALCULATE ( [Defaults Expected], 'Product'[Product] = WorstName )
VAR WorstHappened = CALCULATE ( [Defaults Happened], 'Product'[Product] = WorstName )
RETURN
	IF ( ISBLANK ( [Loans Tested] ), "No loans in this selection", "The model expected " & FORMAT ( WorstExpected, "0" ) & IF ( ROUND ( WorstExpected, 0 ) = 1, " default in ", " defaults in " ) & WorstName & "; " & WorstHappened & IF ( WorstHappened = 1, " loan", " loans" ) & " defaulted" )""", "", "Headlines", "Headline of the Model check page.")
m("Ref Tested", "\"Of \" & FORMAT ( [Loans Tested], \"#,0\" ) & \" loans, October 2025\"", "", "Card notes", "Loans in the test.")
m("Ref Happened", "FORMAT ( DIVIDE ( [Defaults Happened] - [Defaults Expected], [Defaults Expected] ), \"+0%;-0%;0%\" ) & \" on the forecast\"", "", "Card notes", "Defaults against the forecast.")
m("Ref Score", "FORMAT ( Local.Setting ( \"Ranking score, training loans\" ), \"0.00\" ) & \" in training; 0.50 is guessing\"", "", "Card notes", "The score on the training loans.")
m("Ref Settled", "Local.Millions ( [Settled Expected] ) & \" expected\"", "", "Card notes", "Loss expected on settled loans.")
m("Colour Happened", "IF ( [Defaults Happened] > [Defaults Expected], [Colour Bad], [Colour Good] )", "", "Status", "Red when more loans defaulted than expected.")
# ---- amounts on cards: in millions, or in thousands when a filter makes them small
for _n, _sign in [(x, 0) for x in ("Loans", "Allowance", "Worse Case Allowance", "Allowance At Year Start", "Written Off This Year", "Booked Allowance", "Stressed Allowance", "Call First Balance", "Extra If Impaired", "Settled Written Off")] + [("Charge This Year", 1), ("Extra Allowance", 1)]:
    m("Card " + _n, (f'IF ( ROUND ( [{_n}], -3 ) > 0, "+", "" ) & ' if _sign else "") + f"Local.Millions ( [{_n}] )", "", "Card figures", f"{_n}, as text for a card: millions, or thousands below one million.")
MEASURES = M
