# Dataframe: `denver-17/p10_lucca_moench_2015:fedwatch_meetings` - FedWatch meeting probabilities


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T14:01:45+00:00" title="2026-12-10 14:01 UTC">2026-12-10</time></p>
```


Columns: date, meeting, rank (1 = next meeting, up to N_MEETINGS), expected_hikes, move_lo_bp, p_lo, move_hi_bp, p_hi (percent), certainty (0 to 1), noise_multiplier, unscheduled_move (True from the day of an unscheduled move in the meeting's month, or in the month without a meeting its start is copied from; False does not rule out other rate noise).


## DataFrame Glimpse

```text
Rows: 19196
Columns: 11
$ date             <datetime[ns]> 1988-10-03 00:00:00, 1988-10-03 00:00:00, 1988-10-04 00:00:00, 1988-10-04 00:00:00, 1988-10-05 00:00:00
$ meeting          <datetime[ns]> 1988-11-01 00:00:00, 1988-12-14 00:00:00, 1988-11-01 00:00:00, 1988-12-14 00:00:00, 1988-11-01 00:00:00
$ rank                      <f64> 1.0, 2.0, 1.0, 2.0, 1.0
$ expected_hikes            <f64> 1.96286, -0.44286, 1.83429, -0.35429, 1.60857
$ move_lo_bp                <f64> 25.0, -25.0, 25.0, -25.0, 25.0
$ p_lo                      <f64> 3.713999999999995, 44.286, 16.571, 35.429, 39.143
$ move_hi_bp                <f64> 50.0, 0.0, 50.0, 0.0, 50.0
$ p_hi                      <f64> 96.286, 55.714, 83.429, 64.571, 60.857
$ certainty                 <f64> 0.92572, 0.11427999999999994, 0.66858, 0.29142, 0.2171400000000001
$ noise_multiplier          <f64> 1.0, 2.2142857142857144, 1.0, 2.2142857142857144, 1.0
$ unscheduled_move         <bool> False, False, False, False, False


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:fedwatch_meetings`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/fedwatch_meetings.parquet`                                                                 |
| Content                        | `sha256:a9819710618fc86608d3dff8e8b1361b0000def12e4faa952f251e7469583272` · 368,530 bytes · 19,196 rows · 11 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 10 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | FedWatch meeting probabilities                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [fedwatch_meetings](../denver-17--p10_lucca_moench_2015/fedwatch_meetings.md)                                       |
| Sources                        | Databento GLBX.MDP3 (30-Day Federal Funds futures settlements), WRDS Datastream futures (family 331), Federal Reserve FOMC calendars                                          |
| Providers                      | Databento, WRDS, Federal Reserve                                        |
| Provider Links                 | https://databento.com, https://wrds-www.wharton.upenn.edu, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm                                   |
| Tags                           | Fed Funds Futures, Fomc, Fedwatch, Probabilities                                             |
| How is data pulled?            | src/pull_fed_funds_futures_wrds.py, src/pull_fed_funds_futures_databento.py and src/pull_fomc_dates.py, then src/clean_fed_funds_futures.py, src/merge_fed_funds_futures.py and src/fedwatch_expansion.py                                                   |
| Data available up to (min)     | 2026-11-27 00:00:00                                                             |
| Data available up to (max)     | 2026-11-27 00:00:00                                                             |
| Dataframe Path                 | `_data/fedwatch_meetings.parquet`                                                        |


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

