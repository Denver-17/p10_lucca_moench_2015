## Description

Daily Treasury yield changes, the VIX level, and international stock index returns, one row per NYSE trading day.

Yield changes are measured between NYSE trading days, so each one spans the same window as a stock close-to-close return (the Monday after Good Friday is measured from Thursday). On days when stocks trade but the bond market is closed, the yield change is NaN and the next day's change spans both days.

The VIX is the closing level. The paper uses the previous day's VIX at 2pm, which needs intraday data we do not have.

Index returns are close-to-close log returns in percent, in local currency and ex-dividend (price indices), as in the paper. Each return is measured between the index's own consecutive trading days and kept on NYSE trading days, so it is NaN on a day when NYSE is open and the foreign market is closed, and the next local day's return spans the closure. The paper used Bloomberg; we use Yahoo Finance, whose history starts later than the paper's for DAX, CAC, IBEX and SMI.

## Data Dictionary

- **date**: `datetime64[ns]` NYSE trading day
- **tsy_3m**: `float64` Daily change in the 3-month constant-maturity Treasury yield, percentage points (FRED DGS3MO)
- **tsy_2y**: `float64` Daily change in the 2-year yield, percentage points (FRED DGS2)
- **tsy_5y**: `float64` Daily change in the 5-year yield, percentage points (FRED DGS5)
- **tsy_10y**: `float64` Daily change in the 10-year yield, percentage points (FRED DGS10)
- **vix**: `float64` CBOE VIX closing level (FRED VIXCLS)
- **dax**: `float64` DAX daily log return, percent (Yahoo ^GDAXI)
- **ftse**: `float64` FTSE 100 daily log return, percent (Yahoo ^FTSE)
- **cac**: `float64` CAC 40 daily log return, percent (Yahoo ^FCHI)
- **ibex**: `float64` IBEX 35 daily log return, percent (Yahoo ^IBEX)
- **smi**: `float64` SMI daily log return, percent (Yahoo ^SSMI)
- **tsx**: `float64` S&P/TSX Composite daily log return, percent (Yahoo ^GSPTSE)
- **nikkei**: `float64` Nikkei 225 daily log return, percent (Yahoo ^N225)