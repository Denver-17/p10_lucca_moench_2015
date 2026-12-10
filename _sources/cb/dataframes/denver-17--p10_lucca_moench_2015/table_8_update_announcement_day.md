# Dataframe: `denver-17/p10_lucca_moench_2015:table_8_update_announcement_day` - Table 8 after the paper's sample, dummy on the announcement day


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T14:02:36+00:00" title="2026-12-10 14:02 UTC">2026-12-10</time></p>
```


One regression per instrument: the pre-FOMC dummy, its standard error and t-statistic, the constant, observations and number of meetings.


## DataFrame Glimpse

```text
Rows: 7
Columns: 7
$ FF                <f64> -0.0009188958825071574, 0.0011812327759372879, -0.777912619109328, -0.00025045895620247636, 0.00012766027003296225
$ ED4               <f64> -0.00915184723067608, 0.00641662022158606, -1.426272229715027, 0.0012486698113207775, 0.0008687050309986194
$ TSY-3M            <f64> -0.00836319717805846, 0.002315217704330454, -3.61227247114415, 0.001347068145800319, 0.00042537859303561375
$ TSY-2Y            <f64> -0.00995232861305665, 0.005953884902031326, -1.671568862485257, 0.0013232963549920777, 0.000744321569731487
$ TSY-5Y            <f64> -0.014491164391731938, 0.00670232594918777, -2.1621097663100177, 0.0011040676175383011, 0.000845154103154998
$ TSY-10Y           <f64> -0.012212310209089654, 0.005497858427113024, -2.2212849550406575, 0.0007606973058637124, 0.000845468883911478
$ __index_level_0__ <str> 'pre-FOMC dummy', 'pre-FOMC dummy s.e.', 't-stat', 'Const.', 'Const. s.e.'


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:table_8_update_announcement_day`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/table_8_update_announcement_day.parquet`                                                                 |
| Content                        | `sha256:c6a5d04242ebccf184f2c4a7007ff35714b33d6dc15432a7087dbb4498ea50e6` · 5,167 bytes · 7 rows · 7 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 7 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Table 8 after the paper's sample, dummy on the announcement day                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [table_8_update_announcement_day](../denver-17--p10_lucca_moench_2015/table_8_update_announcement_day.md)                                       |
| Sources                        | FRED (Treasury yields), WRDS Datastream futures (Eurodollar), Databento (SOFR futures), Databento GLBX.MDP3 (30-Day Federal Funds futures), Federal Reserve FOMC calendars                                          |
| Providers                      | FRED, WRDS, Databento, Federal Reserve                                        |
| Provider Links                 | https://fred.stlouisfed.org, https://wrds-www.wharton.upenn.edu, https://databento.com, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm                                   |
| Tags                           | Update, Table 8                                             |
| How is data pulled?            | src/update_tables_7_8.py, the replication's functions on April 2011 to END_DATE                                                   |
| Dataframe Path                 | `_data/table_8_update_announcement_day.parquet`                                                        |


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

