## Description

Daily changes in U.S. Treasury yields and the VIX level, one row per NYSE trading day. Yield changes are measured between NYSE trading days, so each one spans the same window as a stock close-to-close return (the Monday after Good Friday is measured from Thursday). On days when stocks trade but the bond market is closed, the yield change is NaN and the next day's change spans both days.

The VIX is the closing level. The paper uses the previous day's VIX at 2pm, which needs intraday data we do not have.

## Data Dictionary

- **date**: `datetime64[ns]` NYSE trading day
- **tsy_3m**: `float64` Daily change in the 3-month constant-maturity Treasury yield, percentage points (FRED DGS3MO)
- **tsy_2y**: `float64` Daily change in the 2-year yield, percentage points (FRED DGS2)
- **tsy_5y**: `float64` Daily change in the 5-year yield, percentage points (FRED DGS5)
- **tsy_10y**: `float64` Daily change in the 10-year yield, percentage points (FRED DGS10)
- **vix**: `float64` CBOE VIX closing level (FRED VIXCLS)