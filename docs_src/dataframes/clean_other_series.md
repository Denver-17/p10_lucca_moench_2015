## Description

Daily Treasury yield changes, the VIX level, and international stock index returns, one row per NYSE trading day.

The 3-month yield change comes from FRED's constant-maturity series (DGS3MO), which starts in September 1981; the paper's post-1980 panel starts in January 1980, so earlier days use the 3-month bill rate (DTB3) converted to a bond-equivalent yield. Changes are never taken across the switch.

Yield changes are measured between NYSE trading days, so each one spans the same window as a stock close-to-close return (the Monday after Good Friday is measured from Thursday). On days when stocks trade but the bond market is closed, the yield change is NaN and the next day's change spans both days.

The VIX is the closing level. The paper uses the previous day's VIX at 2pm, which needs intraday data we do not have.

Index returns are close-to-close log returns in percent, in local currency, as in the paper. Each return is measured between the index's own consecutive trading days and kept on NYSE trading days, so it is NaN on a day when NYSE is open and the foreign market is closed, and the next local day's return spans the closure. ED4 is the daily change in the implied rate (percentage points) of the fourth quarterly Eurodollar futures contract, measured each day on the same contract that is fourth that day, so contract rolls do not create jumps. After Eurodollar futures stop trading in April 2023 the fifth quarterly SOFR (SR3) contract is used instead, because an SR3 contract expires at the end of its reference period and a Eurodollar contract at the start, so the fifth SR3 contract covers the same period as the fourth Eurodollar contract. The two are different instruments, so the series is spliced rather than continuous.

The paper used Bloomberg; we use Refinitiv Datastream through WRDS (`pi_` in `tr_ds_equities.ds2indexdata`), which starts early enough for the paper's post-1980 panel for all seven indices. The DAX is Datastream's performance DAX (dividends reinvested), not its price ('Kurs') version: the paper's text says ex-dividend, but its DAX mean (0.028) matches the performance index (about 0.027) and not the price index (about 0.015). DAX returns before 2001 also differ from Yahoo's, and neither source reproduces the paper's minimum DAX return (-9.79); the other six indices match the paper's maxima and minima.

## Data Dictionary

- **date**: `datetime64[ns]` NYSE trading day
- **tsy_3m**: `float64` Daily change in the 3-month Treasury yield, percentage points (FRED DGS3MO from 1981-09-02; before that FRED DTB3 converted from a discount rate to a bond-equivalent yield)
- **tsy_2y**: `float64` Daily change in the 2-year yield, percentage points (FRED DGS2)
- **tsy_5y**: `float64` Daily change in the 5-year yield, percentage points (FRED DGS5)
- **tsy_10y**: `float64` Daily change in the 10-year yield, percentage points (FRED DGS10)
- **vix**: `float64` CBOE VIX closing level (FRED VIXCLS)
- **dax**: `float64` DAX daily log return, percent (Datastream 13095, performance index)
- **ftse**: `float64` FTSE 100 daily log return, percent (Datastream 36888)
- **cac**: `float64` CAC 40 daily log return, percent (Datastream 35252)
- **ibex**: `float64` IBEX 35 daily log return, percent (Datastream 37778)
- **smi**: `float64` SMI daily log return, percent (Datastream 47832)
- **tsx**: `float64` S&P/TSX Composite daily log return, percent (Datastream 48552)
- **nikkei**: `float64` Nikkei 225 daily log return, percent (Datastream 38502)
- **ed4**: `float64` Daily change in the implied rate of the fourth quarterly Eurodollar futures contract (fifth SOFR contract after Eurodollar stops), percentage points (Datastream classes 3907 and 4368; Databento SR3 after April 2026)
