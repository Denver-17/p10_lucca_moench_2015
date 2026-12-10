# Dataframe: `denver-17/p10_lucca_moench_2015:table_1_update` - Table 1 after the paper's sample


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T14:02:39+00:00" title="2026-12-10 14:02 UTC">2026-12-10</time></p>
```


One row per series. Columns: mean, standard deviation, maximum, minimum and number of observations, for pre-FOMC days and for all other days.


## DataFrame Glimpse

```text
Rows: 16
Columns: 11
$ pre mean          <f64> 0.11120509289402179, 0.1267178646698836, 0.206543315206741, 0.13943811626351277, 0.17275860626013975
$ pre sd            <f64> 1.15668009259273, 0.6122617571856943, 0.899002755156323, 0.6966690461834625, 0.8408604414301595
$ pre max           <f64> 4.63299975826062, 1.9263361343788254, 3.69227944580448, 2.5966879829127265, 3.610515552569993
$ pre min           <f64> -3.034995695354954, -1.8915264160985323, -3.2607592912132333, -1.4138425216295047, -2.624164535296991
$ pre n             <f64> 124.0, 124.0, 121.0, 124.0, 121.0
$ other mean        <f64> 0.04219283980494312, 0.041178591158087474, 0.02214098868958094, 0.007246424720909935, 0.00942975661081117
$ other sd          <f64> 1.08508652808544, 1.0154768766454527, 1.2352627498280606, 0.97005243320257, 1.2135387375324942
$ other max         <f64> 9.07083707216663, 6.8343611264282345, 10.41430995472421, 8.66682556225378, 8.05605997948149
$ other min         <f64> -12.676359641266044, -7.733028076138204, -13.054871331299367, -11.512411981288473, -13.098346887573165
$ other n           <f64> 3815.0, 3815.0, 3750.0, 3744.0, 3781.0
$ __index_level_0__ <str> 'SPX', 'SPX-2pm', 'DAX', 'FTSE100', 'CAC40'


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:table_1_update`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/table_1_update.parquet`                                                                 |
| Content                        | `sha256:d3e6ca713c82a5e9dbe10880370d1242662e106bd484609fd428ff4c0db3a198` · 8,397 bytes · 16 rows · 11 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 1 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Table 1 after the paper's sample                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [table_1_update](../denver-17--p10_lucca_moench_2015/table_1_update.md)                                       |
| Sources                        | CRSP index file for the S&P 500, WRDS Daily TAQ (SPY), Ken French's data library (risk-free rate), FRED (Treasury yields and VIX), WRDS Datastream futures (Eurodollar), WRDS Datastream (international stock indexes), Federal Reserve FOMC calendars, Databento (SOFR futures)                                          |
| Providers                      | WRDS, Ken French, FRED, Databento, Federal Reserve                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu, https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html, https://fred.stlouisfed.org, https://databento.com, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm                                   |
| Tags                           | Update, Table 1                                             |
| How is data pulled?            | src/update_tables_1_2_6.py, the replication's functions on April 2011 to END_DATE                                                   |
| Dataframe Path                 | `_data/table_1_update.parquet`                                                        |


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

