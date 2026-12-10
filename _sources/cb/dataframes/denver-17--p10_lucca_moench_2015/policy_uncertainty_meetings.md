# Dataframe: `denver-17/p10_lucca_moench_2015:policy_uncertainty_meetings` - Policy uncertainty before FOMC meetings (extension)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T14:01:57+00:00" title="2026-12-10 14:01 UTC">2026-12-10</time></p>
```


Columns: meeting, release_time, prev_meeting, date_t2; measures rv5, rv10, rv20, rv_m2m (realized vol of the expected move, bp per day; n_ = changes used), gradient, certainty, predicted_miss_bp, cert_gradient, cert_vol, rv20_contract; controls vix, expected_move_bp; returns r_spy, r_es, ret, ret_source, window_end, es_roll; surprise kuttner_bp, abs_kuttner_bp; FedWatch flags noise_multiplier, noise_max_20, unscheduled_move; sample flags zlb, post, dropped, in_sample. Built by src/calc_policy_uncertainty.py.


## DataFrame Glimpse

```text
Rows: 185
Columns: 36
$ meeting           <datetime[ns]> 2003-09-16 00:00:00, 2003-10-28 00:00:00, 2003-12-09 00:00:00, 2004-01-28 00:00:00, 2004-03-16 00:00:00
$ release_time      <datetime[ns]> 2003-09-16 14:15:00, 2003-10-28 14:15:00, 2003-12-09 14:15:00, 2004-01-28 14:15:00, 2004-03-16 14:15:00
$ prev_meeting      <datetime[ns]> 2003-08-12 00:00:00, 2003-09-16 00:00:00, 2003-10-28 00:00:00, 2003-12-09 00:00:00, 2004-01-28 00:00:00
$ date_t2           <datetime[ns]> 2003-09-12 00:00:00, 2003-10-24 00:00:00, 2003-12-05 00:00:00, 2004-01-26 00:00:00, 2004-03-12 00:00:00
$ rv5                        <f64> 0.4192627457812106, 0.24753272510922672, 0.0896123596386123, 0.0, 0.0
$ n_rv5                      <i64> 5, 5, 5, 5, 5
$ rv10                       <f64> 0.30651390669919043, 0.30316443557910944, 0.17117655359306658, 0.175111125431824, 0.223606797749979
$ n_rv10                     <i64> 10, 10, 10, 10, 10
$ rv20                       <f64> 0.4356010072302405, 0.4105540083229002, 0.2390258681084539, 0.2475886331195356, 0.223606797749979
$ n_rv20                     <i64> 20, 20, 20, 20, 20
$ rv_m2m                     <f64> 0.415329264231733, 0.3533486304340653, 0.228405373017092, 0.26310305919556415, 0.254000254000381
$ n_rv_m2m                   <i64> 22, 27, 26, 31, 31
$ gradient                   <f64> -0.0216498305873934, -0.2044797839359692, -0.18149837265848182, -0.2858907279597107, -0.258198889747161
$ certainty                  <f64> 0.91696, 1.0, 0.96858, 0.95572, 0.96
$ predicted_miss_bp          <f64> 1.98980448, 0.0, 0.773159795, 1.08249102, 0.980000000000001
$ expected_move_bp           <f64> 1.038, 0.0, 0.39275, 0.5535, -0.5
$ noise_multiplier           <f64> 1.875, 1.1071428571428572, 1.0, 1.1071428571428572, 1.0
$ unscheduled_move          <bool> False, False, False, False, False
$ noise_max_20               <f64> 1.875, 1.1071428571428572, 1.0, 1.1071428571428572, 1.0
$ window_end                 <str> '14:00', '14:00', '14:00', '14:00', '14:00'
$ r_spy                      <f64> 0.6341794024026903, 0.5005304510855346, 0.2239015768857655, 0.08688852749267895, 0.0179340029174746
$ r_es                       <f64> null, null, null, null, null
$ es_roll                   <bool> False, False, False, False, False
$ vix                        <f64> 18.68, 17.71, 17.09, 14.55, 18.3
$ kuttner_bp                 <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ cert_gradient              <f64> -0.0669599999999999, 0.13286, -0.017139999999999933, 0.0, 0.0
$ cert_vol                   <f64> 0.029638578913301458, 0.03284432066583202, 0.014664147435156245, 0.01980709064956287, 0.017888543819998333
$ rv20_contract              <f64> 0.4031128874150015, 0.19364916731056164, 0.0, 0.15811388300827517, 0.0
$ n_rv20_contract            <i64> 20, 20, 20, 20, 20
$ ret                        <f64> 0.6341794024026903, 0.5005304510855346, 0.2239015768857655, 0.08688852749267895, 0.0179340029174746
$ ret_source                 <str> 'spy', 'spy', 'spy', 'spy', 'spy'
$ abs_kuttner_bp             <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ zlb                       <bool> False, False, False, False, False
$ post                       <f64> 0.0, 0.0, 0.0, 0.0, 0.0
$ dropped                   <bool> False, False, False, False, False
$ in_sample                 <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `denver-17/p10_lucca_moench_2015:policy_uncertainty_meetings`, of pipeline `denver-17/p10_lucca_moench_2015`     |
| Where                          | `_data/policy_uncertainty_meetings.parquet`                                                                 |
| Content                        | `sha256:27ee9de59dbde1586fae90494f422fce4c3f4f3be5837d5e513269427cc83abb` · 51,618 bytes · 185 rows · 36 columns                                                               |
| Built by                       | `conda env create -f environment.yml
conda activate p10_lucca_moench_2015
doit
` in `denver-17/p10_lucca_moench_2015`                                 |
| Series                         | 35 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Policy uncertainty before FOMC meetings (extension)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [policy_uncertainty_meetings](../denver-17--p10_lucca_moench_2015/policy_uncertainty_meetings.md)                                       |
| Sources                        | Databento GLBX.MDP3 (30-Day Federal Funds futures settlements; E-mini S&P 500 minute bars), WRDS Datastream futures (family 331), WRDS Daily TAQ (SPY minute bars), CRSP (SPY daily returns), Kenneth French data library (risk-free rate), FRED (VIXCLS), Federal Reserve FOMC calendars                                          |
| Providers                      | Databento, WRDS, CRSP, Kenneth French, FRED, Federal Reserve                                        |
| Provider Links                 | https://databento.com, https://wrds-www.wharton.upenn.edu, https://www.crsp.org, https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html, https://fred.stlouisfed.org/series/VIXCLS, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm                                   |
| Tags                           | Fomc, Fed Funds Futures, Fedwatch, Policy Uncertainty, Pre-Fomc Drift                                             |
| How is data pulled?            | src/pull_fed_funds_futures_wrds.py, src/pull_fed_funds_futures_databento.py, src/pull_fomc_dates.py, src/pull_taq_spy.py, src/pull_databento_es.py, src/pull_crsp_daily.py, src/pull_french_rf.py and src/pull_other_series.py, then the clean and merge steps, src/fedwatch_expansion.py and src/calc_policy_uncertainty.py                                                   |
| Data available up to (min)     | 2026-10-28 00:00:00                                                             |
| Data available up to (max)     | 2026-10-28 00:00:00                                                             |
| Dataframe Path                 | `_data/policy_uncertainty_meetings.parquet`                                                        |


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

