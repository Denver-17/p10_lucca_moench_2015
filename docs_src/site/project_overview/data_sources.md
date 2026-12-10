# Data Sources

Each series comes from the source closest to the one the paper names that we have
access to. The Dataframes section of this site lists every table the pipeline saves,
with its columns and the script that builds it.

| Series | Source | Difference from the paper |
|--------|--------|---------------------------|
| Scheduled FOMC meetings and release times | Federal Reserve Board website | None for the dates |
| S&P 500 daily returns | CRSP index file (WRDS), continued with Compustat for the most recent months | None that we know of |
| Risk-free rate | Ken French's data library | Same source |
| Intraday stock prices | SPY one-minute prices from Daily TAQ (WRDS); E-mini S&P 500 futures from Databento | The paper has intraday index data from 1994. Ours start in September 2003 |
| International stock indexes | Datastream (WRDS) | The paper uses Bloomberg |
| Treasury yields and VIX | FRED | Daily closing values, constant-maturity yields. The paper uses 2pm values of on-the-run issues |
| Eurodollar and SOFR futures | Datastream (WRDS) and Databento | Daily settlement prices only |
| Fed funds futures | Datastream (WRDS) and Databento | Daily settlement prices before 2010 |
| Release dates of other economic news | ALFRED (Federal Reserve Bank of St. Louis) | The paper does not name its source. Jobless claims and ISM dates follow a calendar rule |

WRDS and Databento need an account. The README lists the variables the `.env` file
needs. No raw data is stored in the repository.
