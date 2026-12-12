from itertools import zip_longest
import pytest
from openpyxl import Workbook, load_workbook
from main import settings


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    for key in ("TABULAFUSE_PASSWORDS_JSON", "TABULAFUSE_FILE_PASSWORDS_JSON"):
        monkeypatch.delenv(key, raising=False)
    c = settings()
    c.INPUT_DIR = tmp_path / "input"
    c.OUTPUT_DIR = tmp_path / "output"
    c.TEMP_DIR = tmp_path / "temp"
    c.LOG_DIR = tmp_path / "logs"
    c.ENV_FILE = tmp_path / ".env"
    c.INPUT_DIR.mkdir()
    c.DEFAULT_GROUP = "primary"
    return c


def workbook(path, headers, records, title="Primary"):
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(headers)
    for row in records:
        ws.append(row)
    wb.save(path)
    wb.close()
    return path


def read_table(path, name):
    wb = load_workbook(path, read_only=True)
    try:
        rows = wb[name].values
        header = next(rows)
        return [dict(zip_longest(header, row)) for row in rows]
    finally:
        wb.close()


def audit(result, sheet):
    return read_table(result.directory / "Compilation_Summary.xlsx", sheet)


def output(result, sheet="Data 1", group="primary"):
    return read_table(result.directory / f"Compiled_{group}.xlsx", sheet)
