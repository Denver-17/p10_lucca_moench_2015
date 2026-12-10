"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import shutil
import sys
import tomllib

sys.path.insert(1, "./src/")

from pathlib import Path

from settings import config

DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}


BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")

##################################
## Begin rest of PyDoit tasks here
##################################


def task_config():
    """Create empty directories for data and output if they don't exist"""
    return {
        "actions": ["python ./src/settings.py"],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "file_dep": ["./src/settings.py"],
        "clean": [],
    }


def task_pull():
    """Pull data from external sources"""
    yield {
        "name": "other_series_fred",
        "doc": "Pull Treasury yields and VIX from FRED (Part 4)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_other_series.py",
        ],
        "targets": [DATA_DIR / "other_series_fred.parquet", DATA_DIR / "other_series_fred_monthly.parquet",],
        "file_dep": ["./src/settings.py", "./src/pull_other_series.py"],
        "clean": [],
    }
    yield {
        "name": "intl_indices",
        "doc": "Pull international stock index levels from WRDS Datastream (Part 4)",
        "actions": ["python ./src/settings.py", "python ./src/pull_intl_indices.py"],
        "targets": [DATA_DIR / "other_series_indices.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_intl_indices.py"],
        "clean": [],
    }
    yield {
        "name": "futures",
        "doc": "Pull Eurodollar and SOFR futures settlements from WRDS Datastream (Part 4)",
        "actions": ["python ./src/settings.py", "python ./src/pull_futures.py"],
        "targets": [
            DATA_DIR / "other_series_futures_ed.parquet",
            DATA_DIR / "other_series_futures_sofr.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_futures.py", "./src/pull_databento_sofr.py"],
        "clean": [],
    }
    yield {
        "name": "macro_release_dates",
        "doc": "Pull release dates of macroeconomic data from FRED/ALFRED (Table 7)",
        "actions": ["python ./src/settings.py", "python ./src/pull_macro_release_dates.py"],
        "targets": [DATA_DIR / "macro_release_dates_fred.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_macro_release_dates.py"],
        "clean": [],
    }
    yield {
        "name": "taq_spy_minute",
        "doc": "Pull SPY one-minute bars from WRDS Daily TAQ",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_taq_spy.py",
        ],
        "targets": [DATA_DIR / "taq_spy_minute"],
        "file_dep": ["./src/settings.py", "./src/pull_taq_spy.py"],
        "clean": [],
    }
    yield {
        "name": "databento_es_minute",
        "doc": "Pull E-mini S&P 500 one-minute bars from Databento",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_databento_es.py",
        ],
        "targets": [DATA_DIR / "databento_es_minute"],
        "file_dep": ["./src/settings.py", "./src/pull_databento_es.py"],
        "clean": [],
    }
    yield {
        "name": "crsp_daily",
        "doc": "Pull daily S&P 500 index and SPY data from CRSP",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_crsp_daily.py",
        ],
        "targets": [
            DATA_DIR / "crsp_sp500_daily.parquet",
            DATA_DIR / "crsp_spy_daily.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_crsp_daily.py"],
        "clean": [],
    }
    yield {
        "name": "compustat_daily",
        "doc": "Pull daily S&P 500 levels and SPY prices from Compustat (days after CRSP ends)",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_compustat_daily.py",
        ],
        "targets": [
            DATA_DIR / "comp_sp500_daily.parquet",
            DATA_DIR / "comp_spy_daily.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_compustat_daily.py"],
        "clean": [],
    }
    yield {
        "name": "french_rf",
        "doc": "Pull the daily risk-free rate from Ken French's data library",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_french_rf.py",
        ],
        "targets": [DATA_DIR / "french_factors_daily.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_french_rf.py"],
        "clean": [],
    }
    yield {
        "name": "fomc_dates",
        "doc": "Scrape the Fed's historical and current calendar pages for FOMC meeting dates",
        "actions": ["python ./src/settings.py", "python ./src/pull_fomc_dates.py"],
        "targets": [DATA_DIR / "fomc_scheduled_meetings.csv"],
        "file_dep": ["./src/settings.py", "./src/pull_fomc_dates.py"],
        "clean": [],
    }
    yield {
        "name": "fed_funds_futures_wrds",
        "doc": "Pull the daily fed funds futures from WRDS Datastream family 331, 1988-2015",
        "actions": ["python ./src/settings.py", "python ./src/pull_fed_funds_futures_wrds.py"],
        "targets": [DATA_DIR / "fed_funds_futures_wrds.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_fed_funds_futures_wrds.py"],
        "clean": [],
    }
    yield {
        "name": "fed_funds_futures_databento",
        "doc": "Pull ZQ settlements and 1:30-1:59pm minute bars, CME via Databento, 2010 onwards",
        "actions": ["python ./src/settings.py", "python ./src/pull_fed_funds_futures_databento.py"],
        "targets": [
            DATA_DIR / "fed_funds_settlements_databento.parquet",
            DATA_DIR / "fed_funds_minute_bars_databento.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_fed_funds_futures_databento.py"],
        "clean": [],
    }

def task_clean_daily_returns():
    """Clean daily S&P 500 and SPY returns and add the risk-free rate"""
    return {
        "actions": ["python ./src/clean_daily_returns.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/clean_daily_returns.py",
            DATA_DIR / "crsp_sp500_daily.parquet",
            DATA_DIR / "crsp_spy_daily.parquet",
            DATA_DIR / "comp_sp500_daily.parquet",
            DATA_DIR / "comp_spy_daily.parquet",
            DATA_DIR / "french_factors_daily.parquet",
        ],
        "targets": [
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "clean_spy_daily.parquet",
        ],
        "clean": [],
    }

def task_clean_intraday_prices():
    """Clean minute bars into daily open, 2pm and close prices"""
    return {
        "actions": ["python ./src/clean_intraday_prices.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/clean_intraday_prices.py",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [DATA_DIR / "clean_intraday_prices.parquet"],
        "task_dep": ["pull:taq_spy_minute", "pull:databento_es_minute"],
        "clean": [],
    }


def task_calc_intraday_window_returns():
    """Compute intraday window returns and relative volume"""
    return {
        "actions": ["python ./src/calc_intraday_window_returns.py"],
        "file_dep": [
            "./src/calc_intraday_window_returns.py",
            "./src/fomc_dates.py",
            DATA_DIR / "clean_intraday_prices.parquet",
            DATA_DIR / "clean_spy_daily.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "intraday_roll_check.parquet",
        ],
        "clean": [],
    }


def task_clean_other_series():
    """Clean the Part 4 series to one row per trading day"""
    return {
        "actions": ["python ./src/clean_other_series.py"],
        "targets": [DATA_DIR / "clean_other_series.parquet"],
        "file_dep": [
            "./src/settings.py",
            "./src/pull_other_series.py",
            "./src/pull_intl_indices.py",
            "./src/pull_futures.py",
            "./src/clean_futures.py",
            "./src/clean_other_series.py",
            DATA_DIR / "other_series_fred.parquet",
            DATA_DIR / "other_series_indices.parquet",
            DATA_DIR / "other_series_futures_ed.parquet",
            DATA_DIR / "other_series_futures_sofr.parquet",
        ],
        "clean": [],
    }


def task_validate_other_series():
    """Validate the Part 4 series and write the validation table and figure"""
    return {
        "actions": ["python ./src/validate_other_series.py"],

        "targets": [
            OUTPUT_DIR / "other_series_validation.tex",
            OUTPUT_DIR / "other_series_index_check.tex",
            OUTPUT_DIR / "other_series_coverage.png",
            OUTPUT_DIR / "other_series_ed4_check.tex",
            OUTPUT_DIR / "other_series_ed4_scatter.png",
        ],
        "file_dep": [
            "./src/validate_other_series.py",
            "./src/pull_futures.py",
            "./src/clean_other_series.py",
            "./src/paper_values.py",
            DATA_DIR / "other_series_fred.parquet",
            DATA_DIR / "other_series_fred_monthly.parquet",
            DATA_DIR / "other_series_futures_ed.parquet",
            DATA_DIR / "clean_other_series.parquet",
        ],
        "clean": [],
    }


def task_clean_macro_release_dates():
    """Clean the macro release dates to one row per release"""
    return {
        "actions": ["python ./src/clean_macro_release_dates.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/pull_macro_release_dates.py",
            "./src/clean_macro_release_dates.py",
            DATA_DIR / "macro_release_dates_fred.parquet",
        ],
        "targets": [DATA_DIR / "macro_release_dates.parquet"],
        "clean": [],
    }


def task_clean_fed_funds_futures():
    """Undupes the WRDS rows, builds the 2pm and 1:45 prices from minute bars"""
    return {
        "actions": ["python ./src/clean_fed_funds_futures.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/pull_fed_funds_futures_wrds.py",
            "./src/pull_fed_funds_futures_databento.py",
            "./src/clean_fed_funds_futures.py",
            DATA_DIR / "fed_funds_futures_wrds.parquet",
            DATA_DIR / "fed_funds_settlements_databento.parquet",
            DATA_DIR / "fed_funds_minute_bars_databento.parquet",
        ],
        "targets": [
            DATA_DIR / "fed_funds_wrds_clean.parquet",
            DATA_DIR / "fed_funds_databento_clean.parquet",
        ],
        "clean": [],
    }


def task_merge_fed_funds_futures():
    """Joins WRDS (before June 7, 2010) and Databento into the panel and selected series"""
    return {
        "actions": ["python ./src/merge_fed_funds_futures.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/merge_fed_funds_futures.py",
            DATA_DIR / "fed_funds_wrds_clean.parquet",
            DATA_DIR / "fed_funds_databento_clean.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            DATA_DIR / "fed_funds_futures_panel.parquet",
            DATA_DIR / "fed_funds_futures_selected.parquet",
        ],
        "clean": [],
    }


def task_fedwatch_expansion():
    """Builds CME FedWatch probabilities from the fed funds futures panel."""
    return {
        "actions": ["python ./src/fedwatch_expansion.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/merge_fed_funds_futures.py",
            "./src/fedwatch_expansion.py",
            DATA_DIR / "fed_funds_futures_panel.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            DATA_DIR / "fedwatch_meetings.parquet",
            DATA_DIR / "fedwatch_tree.parquet",
            DATA_DIR / "fedwatch_rate_path.parquet",
        ],
        "clean": [],
    }


def task_calc_policy_uncertainty():
    """Builds one row per FOMC meeting: the pre-FOMC return, the uncertainty measures at t-2 and the controls."""
    return {
        "actions": ["python ./src/calc_policy_uncertainty.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/clean_intraday_prices.py",
            "./src/merge_fed_funds_futures.py",
            "./src/fedwatch_expansion.py",
            "./src/calc_policy_uncertainty.py",
            DATA_DIR / "fedwatch_meetings.parquet",
            DATA_DIR / "fed_funds_futures_panel.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
            DATA_DIR / "clean_spy_daily.parquet",
            DATA_DIR / "other_series_fred.parquet",
        ],
        "task_dep": ["pull:taq_spy_minute", "pull:databento_es_minute"],
        "targets": [DATA_DIR / "policy_uncertainty_meetings.parquet"],
        "clean": [],
    }


def task_table_policy_uncertainty():
    """Extension: regressions of the pre-FOMC return on policy uncertainty; writes the tables and figures."""
    return {
        "actions": ["python ./src/table_policy_uncertainty.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/fomc_regression.py",
            "./src/calc_policy_uncertainty.py",
            "./src/table_policy_uncertainty.py",
            DATA_DIR / "policy_uncertainty_meetings.parquet",
        ],
        "targets": [
            OUTPUT_DIR / "table_policy_uncertainty.tex",
            OUTPUT_DIR / "table_policy_uncertainty_other_columns.tex",
            OUTPUT_DIR / "table_policy_uncertainty_robustness_2003_2008.tex",
            OUTPUT_DIR / "table_policy_uncertainty_robustness_2015_2026.tex",
            OUTPUT_DIR / "table_policy_uncertainty_robustness_no_unscheduled.tex",
            OUTPUT_DIR / "table_policy_uncertainty_measures.tex",
            OUTPUT_DIR / "table_policy_uncertainty_novix.tex",
            OUTPUT_DIR / "figure_policy_uncertainty_calibration.png",
            OUTPUT_DIR / "figure_policy_uncertainty_calibration.pdf",
            OUTPUT_DIR / "figure_policy_uncertainty_drift.png",
            OUTPUT_DIR / "figure_policy_uncertainty_drift.pdf",
            DATA_DIR / "table_policy_uncertainty.parquet",
            DATA_DIR / "table_policy_uncertainty_novix.parquet",
            DATA_DIR / "table_policy_uncertainty_summary.parquet",
            DATA_DIR / "table_policy_uncertainty_influence.parquet",
        ],
        "clean": True,
    }


sphinx_targets = [
    "./docs/index.html",
]


def task_chart_pre_fomc_drift():
    """Interactive charts for the ChartBook site"""
    return {
        "actions": ["python ./src/chart_pre_fomc_drift.py"],
        "file_dep": [
            "./src/chart_pre_fomc_drift.py",
            "./src/fomc_dates.py",
            DATA_DIR / "figure_1.parquet",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "figure_1_interactive.html",
            OUTPUT_DIR / "cumulative_fomc_day_return.html",
            DATA_DIR / "cumulative_fomc_day_return.parquet",
        ],
        "clean": True,
    }


# The notebook is kept as a plain Python file (jupytext "percent" format), so that Git
# shows readable changes. This task turns it into a notebook, runs it, and saves the
# run notebook and an HTML copy in OUTPUT_DIR. It reads only saved data, so it runs in
# well under a minute.
NOTEBOOK = "01_pre_fomc_drift_tour_ipynb"
NOTEBOOK_INPUTS = [
    "fomc_scheduled_meetings.csv",
    "clean_daily_returns.parquet",
    "intraday_window_returns.parquet",
    "clean_other_series.parquet",
    "macro_release_dates.parquet",
    "table_2.parquet",
    "table_7.parquet",
    "table_8.parquet",
]


NOTEBOOK_FED_FUNDS = "02_fed_funds_and_policy_uncertainty_ipynb"
NOTEBOOK_FED_FUNDS_INPUTS = [
    "fed_funds_futures_panel.parquet",
    "fed_funds_futures_selected.parquet",
    "fedwatch_meetings.parquet",
    "policy_uncertainty_meetings.parquet",
    "intraday_roll_check.parquet",
]


def notebook_task(notebook, inputs, sources):
    """The doit task that converts one notebook from its .py source, runs it and saves it in OUTPUT_DIR."""
    return {
        "actions": [
            f"jupytext --to notebook --output ./src/{notebook}.ipynb ./src/{notebook}.py",
            "jupyter nbconvert --execute --to notebook --inplace "
            f"--ClearMetadataPreprocessor.enabled=True ./src/{notebook}.ipynb",
            f"jupyter nbconvert --to html --output-dir={OUTPUT_DIR} ./src/{notebook}.ipynb",
            (shutil.move, [f"./src/{notebook}.ipynb", str(OUTPUT_DIR / f"{notebook}.ipynb")]),
        ],
        "file_dep": [f"./src/{notebook}.py", *sources, *[DATA_DIR / file for file in inputs]],
        "targets": [OUTPUT_DIR / f"{notebook}.ipynb", OUTPUT_DIR / f"{notebook}.html"],
        "clean": True,
    }


def task_run_notebook():
    """Run the notebook that tours the cleaned data and the analysis"""
    sources = ["./src/chart_pre_fomc_drift.py", "./src/fomc_dates.py", "./src/fomc_regression.py"]
    return notebook_task(NOTEBOOK, NOTEBOOK_INPUTS, sources)


def task_run_notebook_fed_funds():
    """Run the notebook that tours fed funds futures, FedWatch and the extension's table"""
    return notebook_task(NOTEBOOK_FED_FUNDS, NOTEBOOK_FED_FUNDS_INPUTS, ["./src/settings.py"])


def registered_dataframes():
    """Every data file registered in chartbook.toml, as a path in DATA_DIR.

    The site shows a registered dataframe as "not built" if its file does not exist when
    the site is built. Listing the files as inputs makes doit build the site after all
    of them, also on a clean clone, and rebuild it when one of them changes.
    """
    with open(Path(BASE_DIR) / "chartbook.toml", "rb") as file:
        catalog = tomllib.load(file)
    return sorted(Path(DATA_DIR) / Path(entry["path"]).name for entry in catalog["dataframes"].values())


def task_build_chartbook_site():
    """Build the ChartBook documentation site"""
    return {
        "actions": ["chartbook docs build -f"],
        "targets": sphinx_targets,
        "file_dep": [
            "./README.md",
            "./chartbook.toml",
            OUTPUT_DIR / f"{NOTEBOOK}.ipynb",
            OUTPUT_DIR / f"{NOTEBOOK_FED_FUNDS}.ipynb",
            OUTPUT_DIR / "figure_1_interactive.html",
            OUTPUT_DIR / "cumulative_fomc_day_return.html",
            *registered_dataframes(),
            *sorted(str(path) for path in Path("./docs_src").rglob("*.md")),
        ],
        "clean": True,
    }


def task_run_pytest():
    """Run pytest after every table is built and save results to OUTPUT_DIR

    The tests that compare our numbers with the paper's are skipped while the result
    files do not exist. The result files are therefore inputs of this task: doit builds
    them first, so on a clean clone no test is skipped, and the tests run again
    whenever a result changes.
    """
    src_py_files = list(Path("./src").glob("*.py"))
    result_files = [
        *[DATA_DIR / file for file in REPORT_NUMBER_SOURCES],
        *[OUTPUT_DIR / file for file in REPORT_TABLES + REPORT_FIGURES],
    ]
    test_output = OUTPUT_DIR / "pytest_results.xml"

    def run_pytest():
        import subprocess

        result = subprocess.run(
            ["pytest", f"--junitxml={test_output}"],
        )
        if result.returncode != 0:
            # Remove the XML so doit won't consider the target up-to-date
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"pytest failed with exit code {result.returncode}")

    return {
        "actions": [run_pytest],
        "targets": [test_output],
        "file_dep": [*src_py_files, *result_files],
        "clean": True,
        "verbosity": 2,
    }


def task_table_4_alternative_samples():
    """Table 4: pre-FOMC dummy regressions in alternative samples"""
    return {
        "actions": ["python ./src/table_4_alternative_samples.py"],
        "file_dep": [
            "./src/table_4_alternative_samples.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [OUTPUT_DIR / "table_4.tex", DATA_DIR / "table_4.parquet"],
        "clean": True,
    }


def task_table_2_main_regression():
    """Table 2: daily S&P 500 returns around scheduled FOMC announcements"""
    return {
        "actions": ["python ./src/table_2_main_regression.py"],
        "file_dep": [
            "./src/table_2_main_regression.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            "./src/paper_values.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_2.tex",
            OUTPUT_DIR / "table_2_vs_paper.tex",
            DATA_DIR / "table_2.parquet",
        ],
        "clean": True,
    }


def task_figure_1_cumulative_returns():
    """Figure 1: cumulative returns around FOMC announcements"""
    return {
        "actions": ["python ./src/figure_1_cumulative_returns.py"],
        "file_dep": [
            "./src/figure_1_cumulative_returns.py",
            "./src/fomc_dates.py",
            DATA_DIR / "clean_intraday_prices.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "figure_1.png",
            OUTPUT_DIR / "figure_1.pdf",
            DATA_DIR / "figure_1.parquet",
        ],
        "clean": True,
    }


def task_table_5_event_window():
    """Table 5: returns before, at and after the FOMC news"""
    return {
        "actions": ["python ./src/table_5_event_window.py"],
        "file_dep": [
            "./src/table_5_event_window.py",
            "./src/table_4_alternative_samples.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [OUTPUT_DIR / "table_5.tex", DATA_DIR / "table_5.parquet"],
        "clean": True,
    }


def task_update_equity_exhibits():
    """Update of Figure 1 and Tables 4, 5 and 12 through END_DATE"""
    return {
        "actions": ["python ./src/update_equity_exhibits.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/update_equity_exhibits.py",
            "./src/figure_1_cumulative_returns.py",
            "./src/table_4_alternative_samples.py",
            "./src/table_5_event_window.py",
            "./src/table_12_out_of_sample.py",
            "./src/clean_intraday_prices.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "clean_intraday_prices.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_4_update.tex",
            OUTPUT_DIR / "table_5_update.tex",
            OUTPUT_DIR / "table_12_update.tex",
            OUTPUT_DIR / "figure_1_update.png",
            OUTPUT_DIR / "figure_1_update.pdf",
            DATA_DIR / "table_4_update.parquet",
            DATA_DIR / "table_5_update.parquet",
            DATA_DIR / "table_12_update.parquet",
            DATA_DIR / "figure_1_update.parquet",
            DATA_DIR / "update_meetings.parquet",
        ],
        "clean": True,
    }


def task_update_tables_1_2_6():
    """Update of Tables 1, 2 and 6 through END_DATE"""
    return {
        "actions": ["python ./src/update_tables_1_2_6.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/update_tables_1_2_6.py",
            "./src/update_equity_exhibits.py",
            "./src/table_1_summary_stats.py",
            "./src/table_2_main_regression.py",
            "./src/table_6_international.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "clean_other_series.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_1_update.tex",
            OUTPUT_DIR / "table_2_update.tex",
            OUTPUT_DIR / "table_6_update.tex",
            DATA_DIR / "table_1_update.parquet",
            DATA_DIR / "table_2_update.parquet",
            DATA_DIR / "table_6_update.parquet",
            DATA_DIR / "table_6_update_nikkei.parquet",
        ],
        "clean": True,
    }


def task_update_tables_7_8():
    """Update of Tables 7 and 8 through END_DATE"""
    return {
        "actions": ["python ./src/update_tables_7_8.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/update_tables_7_8.py",
            "./src/update_equity_exhibits.py",
            "./src/table_7_other_news.py",
            "./src/table_8_fixed_income.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "clean_other_series.parquet",
            DATA_DIR / "macro_release_dates.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_7_update.tex",
            OUTPUT_DIR / "table_8_update.tex",
            OUTPUT_DIR / "table_8_update_announcement_day.tex",
            DATA_DIR / "table_7_update.parquet",
            DATA_DIR / "table_8_update.parquet",
            DATA_DIR / "table_8_update_announcement_day.parquet",
        ],
        "clean": True,
    }


def task_table_12_out_of_sample():
    """Table 12: rolling and exponentially weighted regressions"""
    return {
        "actions": ["python ./src/table_12_out_of_sample.py"],
        "file_dep": [
            "./src/table_12_out_of_sample.py",
            "./src/table_4_alternative_samples.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [OUTPUT_DIR / "table_12.tex", DATA_DIR / "table_12.parquet"],
        "clean": True,
    }


def task_table_1_summary_stats():
    """Table 1: summary statistics on pre-FOMC days and other days"""
    return {
        "actions": ["python ./src/table_1_summary_stats.py"],
        "file_dep": [
            "./src/table_1_summary_stats.py",
            "./src/fomc_dates.py",
            "./src/paper_values.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "intraday_window_returns.parquet",
            DATA_DIR / "clean_other_series.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_1_post1994.tex",
            OUTPUT_DIR / "table_1_post1980.tex",
            OUTPUT_DIR / "table_1_vs_paper.tex",
            DATA_DIR / "table_1_post1994.parquet",
            DATA_DIR / "table_1_post1980.parquet",
        ],
        "clean": True,
    }


def task_table_6_international():
    """Table 6: pre-FOMC dummy regressions on international stock indexes"""
    return {
        "actions": ["python ./src/table_6_international.py"],
        "file_dep": [
            "./src/table_6_international.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            "./src/paper_values.py",
            DATA_DIR / "clean_other_series.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_6_post1994.tex",
            OUTPUT_DIR / "table_6_post1980.tex",
            OUTPUT_DIR / "table_6_vs_paper.tex",
            DATA_DIR / "table_6_post1994.parquet",
            DATA_DIR / "table_6_post1980.parquet",
        ],
        "clean": True,
    }


def task_table_7_other_news():
    """Table 7: S&P 500 returns on the day before other economic news"""
    return {
        "actions": ["python ./src/table_7_other_news.py"],
        "file_dep": [
            "./src/table_7_other_news.py",
            "./src/fomc_regression.py",
            "./src/paper_values.py",
            DATA_DIR / "clean_daily_returns.parquet",
            DATA_DIR / "macro_release_dates.parquet",
        ],
        "targets": [
            OUTPUT_DIR / "table_7.tex",
            OUTPUT_DIR / "table_7_vs_paper.tex",
            DATA_DIR / "table_7.parquet",
        ],
        "clean": True,
    }


def task_table_8_fixed_income():
    """Table 8: pre-FOMC dummy regressions on Treasury yields and money market futures"""
    return {
        "actions": ["python ./src/table_8_fixed_income.py"],
        # The fed funds futures panel is read when it exists (see the script). Add it
        # here once the task that builds it is in this file.
        "file_dep": [
            "./src/table_8_fixed_income.py",
            "./src/fomc_dates.py",
            "./src/fomc_regression.py",
            "./src/paper_values.py",
            DATA_DIR / "clean_other_series.parquet",
            DATA_DIR / "fomc_scheduled_meetings.csv",
        ],
        "targets": [
            OUTPUT_DIR / "table_8.tex",
            OUTPUT_DIR / "table_8_announcement_day.tex",
            OUTPUT_DIR / "table_8_vs_paper.tex",
            DATA_DIR / "table_8.parquet",
        ],
        "clean": True,
    }


REPORT_TABLES = [
    "other_series_validation.tex",
    "other_series_index_check.tex",
    "other_series_ed4_check.tex",
    "table_1_post1994.tex",
    "table_1_post1980.tex",
    "table_1_vs_paper.tex",
    "table_2.tex",
    "table_2_vs_paper.tex",
    "table_4.tex",
    "table_5.tex",
    "table_6_post1994.tex",
    "table_6_post1980.tex",
    "table_6_vs_paper.tex",
    "table_7.tex",
    "table_7_vs_paper.tex",
    "table_8.tex",
    "table_8_announcement_day.tex",
    "table_8_vs_paper.tex",
    "table_12.tex",
    "table_1_update.tex",
    "table_2_update.tex",
    "table_4_update.tex",
    "table_5_update.tex",
    "table_6_update.tex",
    "table_7_update.tex",
    "table_8_update.tex",
    "table_8_update_announcement_day.tex",
    "table_12_update.tex",
    "table_policy_uncertainty.tex",
    "table_policy_uncertainty_other_columns.tex",
    "table_policy_uncertainty_measures.tex",
    "table_policy_uncertainty_robustness_2003_2008.tex",
    "table_policy_uncertainty_robustness_2015_2026.tex",
    "table_policy_uncertainty_robustness_no_unscheduled.tex",
    "table_policy_uncertainty_novix.tex",
]
REPORT_FIGURES = [
    "other_series_coverage.png",
    "other_series_ed4_scatter.png",
    "figure_1.pdf",
    "figure_1_update.pdf",
    "figure_policy_uncertainty_calibration.pdf",
    "figure_policy_uncertainty_drift.pdf",
]
# Saved results that the numbers quoted in the text of the report are read from.
REPORT_NUMBER_SOURCES = [
    "fomc_scheduled_meetings.csv",
    "macro_release_dates.parquet",
    "intraday_window_returns.parquet",
    "figure_1.parquet",
    "table_2.parquet",
    "table_4.parquet",
    "table_5.parquet",
    "table_6_post1994.parquet",
    "table_7.parquet",
    "table_8.parquet",
    "table_12.parquet",
    "intraday_roll_check.parquet",
    "update_meetings.parquet",
    "figure_1_update.parquet",
    "table_2_update.parquet",
    "table_4_update.parquet",
    "table_5_update.parquet",
    "table_6_update.parquet",
    "table_6_update_nikkei.parquet",
    "table_7_update.parquet",
    "table_8_update.parquet",
    "table_8_update_announcement_day.parquet",
    "table_12_update.parquet",
    "policy_uncertainty_meetings.parquet",
    "table_policy_uncertainty.parquet",
    "table_policy_uncertainty_summary.parquet",
    "table_policy_uncertainty_novix.parquet",
    "table_policy_uncertainty_influence.parquet",
]


def task_report_numbers():
    """Write the numbers quoted in the text of the report to a LaTeX file"""
    return {
        "actions": ["python ./src/report_numbers.py"],
        "file_dep": [
            "./src/report_numbers.py",
            "./src/paper_values.py",
            "./src/settings.py",
            *[DATA_DIR / file for file in REPORT_NUMBER_SOURCES],
        ],
        "targets": [OUTPUT_DIR / "report_numbers.tex"],
        "clean": True,
    }


def task_compile_report():
    """Compile the project report (reports/report.pdf)"""
    return {
        "actions": [
            "latexmk -xelatex -halt-on-error -cd ./reports/report.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report.tex",  # Clean
        ],
        "file_dep": [
            "./reports/report.tex",
            "./reports/bibliography.bib",
            "./reports/my_article_header.sty",
            "./reports/my_common_header.sty",
            OUTPUT_DIR / "report_numbers.tex",
            *[OUTPUT_DIR / file for file in REPORT_TABLES + REPORT_FIGURES],
        ],
        "targets": ["./reports/report.pdf"],
        "clean": True,
    }
