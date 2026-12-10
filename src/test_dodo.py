"""Tests for dodo.py: the task graph must be complete, so that doit can build from a clean clone."""

import inspect
import sys
from pathlib import Path

from settings import config

BASE_DIR = Path(config("BASE_DIR"))
sys.path.insert(0, str(BASE_DIR))
import dodo  # noqa: E402


def all_tasks():
    """Every task and subtask in dodo.py, as name -> task dictionary."""
    tasks = {}
    for name, function in inspect.getmembers(dodo, inspect.isfunction):
        if not name.startswith("task_"):
            continue
        result = function()
        for item in [result] if isinstance(result, dict) else list(result):
            suffix = f":{item['name']}" if "name" in item else ""
            tasks[name.removeprefix("task_") + suffix] = item
    return tasks


def is_generated(path):
    """True for files that the pipeline writes (in DATA_DIR or OUTPUT_DIR)."""
    path = Path(path)
    return any(folder in path.parents for folder in (Path(dodo.DATA_DIR), Path(dodo.OUTPUT_DIR)))


def test_every_generated_input_is_built_by_some_task():
    """On a clean clone no data exists, so a task can only read what another task writes."""
    tasks = all_tasks()
    targets = {Path(target) for task in tasks.values() for target in task.get("targets", [])}
    missing = {
        (name, str(dep))
        for name, task in tasks.items()
        for dep in task.get("file_dep", [])
        if is_generated(dep) and Path(dep) not in targets
    }
    assert not missing, sorted(missing)


def test_every_source_file_a_task_names_exists():
    """A task that lists a deleted or misspelled script fails as soon as doit starts."""
    missing = {
        (name, str(dep))
        for name, task in all_tasks().items()
        for dep in task.get("file_dep", [])
        if not is_generated(dep) and not (BASE_DIR / dep).exists()
    }
    assert not missing, sorted(missing)


def test_no_two_tasks_write_the_same_file():
    seen, clashes = {}, []
    for name, task in all_tasks().items():
        for target in task.get("targets", []):
            if Path(target) in seen:
                clashes.append((str(target), seen[Path(target)], name))
            seen[Path(target)] = name
    assert not clashes, clashes


def test_site_is_built_after_every_registered_dataframe():
    """The site shows a dataframe as not built if its file is missing when the site is built."""
    site_inputs = {Path(dep) for dep in all_tasks()["build_chartbook_site"]["file_dep"]}
    registered = set(dodo.registered_dataframes())
    assert registered, "chartbook.toml registers no dataframes"
    assert registered <= site_inputs, sorted(str(path) for path in registered - site_inputs)
