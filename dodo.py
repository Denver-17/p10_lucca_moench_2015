"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import sys

sys.path.insert(1, "./src/")

import shutil
from os import environ
from pathlib import Path

from settings import config

DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}


BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")

## Helpers for handling Jupyter Notebook tasks
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"
def jupyter_to_md(notebook_path, output_dir=OUTPUT_DIR):
    """Requires jupytext"""
    return f"jupytext --to markdown --output-dir={output_dir} {notebook_path}"
def jupyter_clear_output(notebook_path):
    """Clear the output of a notebook"""
    return f"jupyter nbconvert --ClearOutputPreprocessor.enabled=True --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
# fmt: on


def mv(from_path, to_path):
    """Move a file to a folder"""
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {from_path} {to_path}"
    else:
        command = f"move {from_path} {to_path}"
    return command


def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file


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
        "name": "fred",
        "doc": "Pull data from FRED",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_fred.py",
        ],
        "targets": [DATA_DIR / "fred.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_fred.py"],
        "clean": [],
    }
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
        "name": "crsp_stock",
        "doc": "Pull CRSP stock data from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_stock.py",
        ],
        "targets": [DATA_DIR / "CRSP_monthly_stock.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_stock.py"],
        "clean": [],
    }
    yield {
        "name": "crsp_compustat",
        "doc": "Pull CRSP Compustat data from WRDS",
        "actions": [
            "python ./src/settings.py",
            "python ./src/pull_CRSP_Compustat.py",
        ],
        "targets": [DATA_DIR / "CRSP_Compustat.parquet"],
        "file_dep": ["./src/settings.py", "./src/pull_CRSP_Compustat.py"],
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
            DATA_DIR / "clean_intraday_prices.parquet",
            DATA_DIR / "clean_spy_daily.parquet",
        ],
        "targets": [DATA_DIR / "intraday_window_returns.parquet"],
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


def task_summary_stats():
    """Generate summary statistics tables"""
    file_dep = ["./src/example_table.py"]
    file_output = [
        "example_table.tex",
        "pandas_to_latex_simple_table1.tex",
    ]
    targets = [OUTPUT_DIR / file for file in file_output]

    return {
        "actions": [
            "python ./src/example_table.py",
            "python ./src/pandas_to_latex_demo.py",
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


def task_example_plot():
    """Example plots"""
    file_dep = [Path("./src") / file for file in ["example_plot.py", "pull_fred.py"]]
    file_output = ["example_plot.png"]
    targets = [OUTPUT_DIR / file for file in file_output]

    return {
        "actions": [
            "python ./src/example_plot.py",
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


notebook_tasks = {
    "01_example_notebook_interactive.ipynb.py": {
        "path": "./src/01_example_notebook_interactive.ipynb.py",
        "file_dep": [],
        "targets": [],
    },
    "02_example_with_dependencies.ipynb.py": {
        "path": "./src/02_example_with_dependencies.ipynb.py",
        "file_dep": ["./src/pull_fred.py"],
        "targets": [OUTPUT_DIR / "GDP_graph.png"],
    },
}


# fmt: off
def task_run_notebooks():
    """Preps the notebooks for presentation format.
    Execute notebooks if the script version of it has been changed.
    """
    for notebook in notebook_tasks.keys():
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix("")  # strips .py, leaves .ipynb
        notebook_name = notebook_path.stem  # e.g. "01_example_notebook_interactive"
        yield {
            "name": notebook,
            "actions": [
                """python -c "import sys; from datetime import datetime; print(f'Start """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                mv(notebook_path, OUTPUT_DIR),
                """python -c "import sys; from datetime import datetime; print(f'End """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "targets": [
                OUTPUT_DIR / f"{notebook_name}.html",
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
        }
# fmt: on

###############################################################
## Task below is for LaTeX compilation
###############################################################


def task_compile_latex_docs():
    """Compile the LaTeX documents to PDFs"""
    file_dep = [
        "./reports/report_example.tex",
        "./reports/my_article_header.sty",
        "./reports/slides_example.tex",
        "./reports/my_beamer_header.sty",
        "./reports/my_common_header.sty",
        "./reports/report_simple_example.tex",
        "./reports/slides_simple_example.tex",
        # Generated inputs. The reports typeset a placeholder for a missing one
        # instead of failing, so list them here to have doit build them first.
        OUTPUT_DIR / "example_plot.png",
        OUTPUT_DIR / "example_table.tex",
        OUTPUT_DIR / "pandas_to_latex_simple_table1.tex",
    ]
    targets = [
        "./reports/report_example.pdf",
        "./reports/slides_example.pdf",
        "./reports/report_simple_example.pdf",
        "./reports/slides_simple_example.pdf",
    ]

    return {
        "actions": [
            # My custom LaTeX templates
            "latexmk -xelatex -halt-on-error -cd ./reports/report_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report_example.tex",  # Clean
            "latexmk -xelatex -halt-on-error -cd ./reports/slides_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/slides_example.tex",  # Clean
            # Simple templates based on small adjustments to Overleaf templates
            "latexmk -xelatex -halt-on-error -cd ./reports/report_simple_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report_simple_example.tex",  # Clean
            "latexmk -xelatex -halt-on-error -cd ./reports/slides_simple_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/slides_simple_example.tex",  # Clean
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }

sphinx_targets = [
    "./docs/index.html",
]


def task_build_chartbook_site():
    """Compile Sphinx Docs"""
    notebook_scripts = [
        Path(notebook_tasks[notebook]["path"])
        for notebook in notebook_tasks.keys()
    ]
    file_dep = [
        "./README.md",
        "./chartbook.toml",
        *notebook_scripts,
    ]

    return {
        "actions": [
            "chartbook docs build -f",
        ],  # Use docs as build destination
        "targets": sphinx_targets,
        "file_dep": file_dep,
        "task_dep": [
            "run_notebooks",
        ],
        "clean": True,
    }


def task_run_pytest():
    """Run pytest and save results to OUTPUT_DIR"""
    src_py_files = list(Path("./src").glob("*.py"))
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
        "file_dep": src_py_files,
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
    "table_12_update.tex",
]
REPORT_FIGURES = [
    "other_series_coverage.png",
    "other_series_ed4_scatter.png",
    "figure_1.pdf",
    "figure_1_update.pdf",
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
