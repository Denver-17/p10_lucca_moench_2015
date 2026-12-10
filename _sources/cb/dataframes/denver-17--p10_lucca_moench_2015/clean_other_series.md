# Dataframe: `denver-17/p10_lucca_moench_2015:clean_other_series` - Other series, cleaned (Part 4)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T14:01:24+00:00" title="2026-12-10 14:01 UTC">2026-12-10</time></p>
```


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



## DataFrame Glimpse

```text
Rows: 16840
Columns: 14
$ date    <datetime[ns]> 1960-01-04 00:00:00, 1960-01-05 00:00:00, 1960-01-06 00:00:00, 1960-01-07 00:00:00, 1960-01-08 00:00:00
$ tsy_3m           <f64> null, 0.031126205155965536, 0.134935426969851, -0.05190886040360887, -0.04151753000996816
$ tsy_2y           <f64> null, null, null, null, null
$ tsy_5y           <f64> null, null, null, null, null
$ tsy_10y          <f64> null, null, null, null, null
$ vix              <f64> null, null, null, null, null
$ dax              <f64> null, null, null, null, null
$ ftse             <f64> null, null, null, null, null
$ cac              <f64> null, null, null, null, null
$ ibex             <f64> null, null, null, null, null
$ smi              <f64> null, null, null, null, null
$ tsx              <f64> null, null, null, null, null
$ nikkei           <f64> null, 0.7871623479745793, 1.8319824592305523, 1.4660920759205, 0.737120340896791
$ ed4              <f64> null, null, null, null, null


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:clean_other_series`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/clean_other_series.parquet`                                                                 |
| Content                        | `sha256:860e2dff66757eaad51d64346e57b0cfe2b780e7367cb623c9b288382f5267ed` · 1,156,694 bytes · 16,840 rows · 14 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 13 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Other series, cleaned (Part 4)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [clean_other_series](../denver-17--p10_lucca_moench_2015/clean_other_series.md)                                       |
| Sources                        | FRED (Federal Reserve Bank of St. Louis), Refinitiv Datastream via WRDS                                          |
| Providers                      | FRED, WRDS                                        |
| Provider Links                 | https://fred.stlouisfed.org, https://wrds-www.wharton.upenn.edu                                   |
| Tags                           | Treasury Yields, Vix, Equity Indices, Futures, Cleaned                                             |
| How is data pulled?            | src/pull_other_series.py, src/pull_intl_indices.py and src/pull_futures.py, then src/clean_other_series.py                                                   |
| Data available up to (min)     | 2026-11-30 00:00:00                                                             |
| Data available up to (max)     | 2026-11-30 00:00:00                                                             |
| Dataframe Path                 | `_data/clean_other_series.parquet`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | p10_lucca_moench_2015                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [denver-17/p10_lucca_moench_2015](../../../index.md)              |
| Maintainer                      | C. Denver Shepherd               |
| Contributors                    | Jonas Lu, Defne Özus, C. Denver Shepherd, Zhengtai Zheng |
| Repository                     | https://github.com/Denver-17/p10_lucca_moench_2015                  |
| Pipeline Web Page               | <a href="file:///Users/jonaslu/code/p10_final/docs/index.html">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [denver-17/p10_lucca_moench_2015:clean_daily_returns](../../dataframes/denver-17--p10_lucca_moench_2015/clean_daily_returns.md)<br>  [denver-17/p10_lucca_moench_2015:clean_intraday_prices](../../dataframes/denver-17--p10_lucca_moench_2015/clean_intraday_prices.md)<br>  [denver-17/p10_lucca_moench_2015:clean_other_series](../../dataframes/denver-17--p10_lucca_moench_2015/clean_other_series.md)<br>  [denver-17/p10_lucca_moench_2015:clean_spy_daily](../../dataframes/denver-17--p10_lucca_moench_2015/clean_spy_daily.md)<br>  [denver-17/p10_lucca_moench_2015:comp_sp500_daily](../../dataframes/denver-17--p10_lucca_moench_2015/comp_sp500_daily.md)<br>  [denver-17/p10_lucca_moench_2015:comp_spy_daily](../../dataframes/denver-17--p10_lucca_moench_2015/comp_spy_daily.md)<br>  [denver-17/p10_lucca_moench_2015:crsp_sp500_daily](../../dataframes/denver-17--p10_lucca_moench_2015/crsp_sp500_daily.md)<br>  [denver-17/p10_lucca_moench_2015:crsp_spy_daily](../../dataframes/denver-17--p10_lucca_moench_2015/crsp_spy_daily.md)<br>  [denver-17/p10_lucca_moench_2015:cumulative_fomc_day_return](../../dataframes/denver-17--p10_lucca_moench_2015/cumulative_fomc_day_return.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_databento_clean](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_databento_clean.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_futures_panel](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_futures_panel.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_futures_selected](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_futures_selected.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_futures_wrds](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_futures_wrds.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_minute_bars_databento](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_minute_bars_databento.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_settlements_databento](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_settlements_databento.md)<br>  [denver-17/p10_lucca_moench_2015:fed_funds_wrds_clean](../../dataframes/denver-17--p10_lucca_moench_2015/fed_funds_wrds_clean.md)<br>  [denver-17/p10_lucca_moench_2015:fedwatch_meetings](../../dataframes/denver-17--p10_lucca_moench_2015/fedwatch_meetings.md)<br>  [denver-17/p10_lucca_moench_2015:fedwatch_rate_path](../../dataframes/denver-17--p10_lucca_moench_2015/fedwatch_rate_path.md)<br>  [denver-17/p10_lucca_moench_2015:fedwatch_tree](../../dataframes/denver-17--p10_lucca_moench_2015/fedwatch_tree.md)<br>  [denver-17/p10_lucca_moench_2015:figure_1](../../dataframes/denver-17--p10_lucca_moench_2015/figure_1.md)<br>  [denver-17/p10_lucca_moench_2015:figure_1_update](../../dataframes/denver-17--p10_lucca_moench_2015/figure_1_update.md)<br>  [denver-17/p10_lucca_moench_2015:fomc_scheduled_meetings](../../dataframes/denver-17--p10_lucca_moench_2015/fomc_scheduled_meetings.md)<br>  [denver-17/p10_lucca_moench_2015:french_factors_daily](../../dataframes/denver-17--p10_lucca_moench_2015/french_factors_daily.md)<br>  [denver-17/p10_lucca_moench_2015:intraday_roll_check](../../dataframes/denver-17--p10_lucca_moench_2015/intraday_roll_check.md)<br>  [denver-17/p10_lucca_moench_2015:intraday_window_returns](../../dataframes/denver-17--p10_lucca_moench_2015/intraday_window_returns.md)<br>  [denver-17/p10_lucca_moench_2015:macro_release_dates](../../dataframes/denver-17--p10_lucca_moench_2015/macro_release_dates.md)<br>  [denver-17/p10_lucca_moench_2015:macro_release_dates_fred](../../dataframes/denver-17--p10_lucca_moench_2015/macro_release_dates_fred.md)<br>  [denver-17/p10_lucca_moench_2015:other_series_fred](../../dataframes/denver-17--p10_lucca_moench_2015/other_series_fred.md)<br>  [denver-17/p10_lucca_moench_2015:other_series_fred_monthly](../../dataframes/denver-17--p10_lucca_moench_2015/other_series_fred_monthly.md)<br>  [denver-17/p10_lucca_moench_2015:other_series_futures_ed](../../dataframes/denver-17--p10_lucca_moench_2015/other_series_futures_ed.md)<br>  [denver-17/p10_lucca_moench_2015:other_series_futures_sofr](../../dataframes/denver-17--p10_lucca_moench_2015/other_series_futures_sofr.md)<br>  [denver-17/p10_lucca_moench_2015:other_series_indices](../../dataframes/denver-17--p10_lucca_moench_2015/other_series_indices.md)<br>  [denver-17/p10_lucca_moench_2015:policy_uncertainty_meetings](../../dataframes/denver-17--p10_lucca_moench_2015/policy_uncertainty_meetings.md)<br>  [denver-17/p10_lucca_moench_2015:table_12](../../dataframes/denver-17--p10_lucca_moench_2015/table_12.md)<br>  [denver-17/p10_lucca_moench_2015:table_12_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_12_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_1_post1980](../../dataframes/denver-17--p10_lucca_moench_2015/table_1_post1980.md)<br>  [denver-17/p10_lucca_moench_2015:table_1_post1994](../../dataframes/denver-17--p10_lucca_moench_2015/table_1_post1994.md)<br>  [denver-17/p10_lucca_moench_2015:table_1_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_1_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_2](../../dataframes/denver-17--p10_lucca_moench_2015/table_2.md)<br>  [denver-17/p10_lucca_moench_2015:table_2_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_2_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_4](../../dataframes/denver-17--p10_lucca_moench_2015/table_4.md)<br>  [denver-17/p10_lucca_moench_2015:table_4_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_4_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_5](../../dataframes/denver-17--p10_lucca_moench_2015/table_5.md)<br>  [denver-17/p10_lucca_moench_2015:table_5_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_5_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_6_post1980](../../dataframes/denver-17--p10_lucca_moench_2015/table_6_post1980.md)<br>  [denver-17/p10_lucca_moench_2015:table_6_post1994](../../dataframes/denver-17--p10_lucca_moench_2015/table_6_post1994.md)<br>  [denver-17/p10_lucca_moench_2015:table_6_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_6_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_6_update_nikkei](../../dataframes/denver-17--p10_lucca_moench_2015/table_6_update_nikkei.md)<br>  [denver-17/p10_lucca_moench_2015:table_7](../../dataframes/denver-17--p10_lucca_moench_2015/table_7.md)<br>  [denver-17/p10_lucca_moench_2015:table_7_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_7_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_8](../../dataframes/denver-17--p10_lucca_moench_2015/table_8.md)<br>  [denver-17/p10_lucca_moench_2015:table_8_update](../../dataframes/denver-17--p10_lucca_moench_2015/table_8_update.md)<br>  [denver-17/p10_lucca_moench_2015:table_8_update_announcement_day](../../dataframes/denver-17--p10_lucca_moench_2015/table_8_update_announcement_day.md)<br>  [denver-17/p10_lucca_moench_2015:table_policy_uncertainty](../../dataframes/denver-17--p10_lucca_moench_2015/table_policy_uncertainty.md)<br>  [denver-17/p10_lucca_moench_2015:table_policy_uncertainty_influence](../../dataframes/denver-17--p10_lucca_moench_2015/table_policy_uncertainty_influence.md)<br>  [denver-17/p10_lucca_moench_2015:table_policy_uncertainty_novix](../../dataframes/denver-17--p10_lucca_moench_2015/table_policy_uncertainty_novix.md)<br>  [denver-17/p10_lucca_moench_2015:table_policy_uncertainty_summary](../../dataframes/denver-17--p10_lucca_moench_2015/table_policy_uncertainty_summary.md)<br>  [denver-17/p10_lucca_moench_2015:update_meetings](../../dataframes/denver-17--p10_lucca_moench_2015/update_meetings.md)<br>  |


**Build Commands:**
```
conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit

```

