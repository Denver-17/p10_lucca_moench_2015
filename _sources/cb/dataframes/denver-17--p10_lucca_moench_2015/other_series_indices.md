# Dataframe: `denver-17/p10_lucca_moench_2015:other_series_indices` - International stock index levels (raw)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T12:38:03+00:00" title="2026-12-10 12:38 UTC">2026-12-10</time></p>
```


Raw closing levels by local trading date, one column per index (dax, ftse, cac, ibex, smi, tsx, nikkei). Each market's holidays are gaps. Returns are computed in src/clean_other_series.py.


## DataFrame Glimpse

```text
Rows: 17373
Columns: 8
$ dax             <f64> null, null, null, null, null
$ ftse            <f64> null, null, null, null, null
$ cac             <f64> null, null, null, null, null
$ ibex            <f64> null, null, null, null, null
$ smi             <f64> null, null, null, null, null
$ tsx             <f64> null, null, null, null, null
$ nikkei          <f64> 869.33985, 876.20997, 892.40992, 905.58985, 912.2898
$ date   <datetime[ns]> 1960-01-04 00:00:00, 1960-01-05 00:00:00, 1960-01-06 00:00:00, 1960-01-07 00:00:00, 1960-01-08 00:00:00


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:other_series_indices`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/other_series_indices.parquet`                                                                 |
| Content                        | `sha256:82645a0dad8111ac528d5e605b730544f893bf311f296bf85551731b300193fc` · 748,354 bytes · 17,373 rows · 8 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 7 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | International stock index levels (raw)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [other_series_indices](../denver-17--p10_lucca_moench_2015/other_series_indices.md)                                       |
| Sources                        | Refinitiv Datastream via WRDS (tr_ds_equities.ds2indexdata)                                          |
| Providers                      | WRDS                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu                                   |
| Tags                           | Equity Indices, Raw                                             |
| How is data pulled?            | wrds, src/pull_intl_indices.py                                                   |
| Data available up to (min)     | 2026-11-30 00:00:00                                                             |
| Data available up to (max)     | 2026-11-30 00:00:00                                                             |
| Dataframe Path                 | `_data/other_series_indices.parquet`                                                        |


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

