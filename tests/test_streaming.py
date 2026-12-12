import sqlite3
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from openpyxl import load_workbook
import pytest
from tabulafuse.reader import Strings, book, rows
from tabulafuse.pipeline import run
from conftest import output, workbook


def test_disk_string_index(tmp_path):
    xml = b'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' + b"".join(
        f"<si><t>value-{n}</t></si>".encode() for n in range(3000)) + b"</sst>"
    db = sqlite3.connect(tmp_path / "strings.db")
    try:
        s = Strings(db, BytesIO(xml))
        assert s[2500] == "value-2500"
        assert db.execute("select count(*) from strings").fetchone()[0] == 3000
    finally:
        db.close()


def test_shared_string_workbook_and_sparse_rows(cfg, tmp_path):
    path = workbook(tmp_path / "source.xlsx", ["Total Bayar", "Memo"], [[1, "Unique"]])
    with ZipFile(path) as src, ZipFile(cfg.INPUT_DIR / "shared.xlsx", "w", ZIP_DEFLATED) as out:
        for name in src.namelist():
            data = src.read(name)
            if name == "[Content_Types].xml":
                data = data.replace(b"</Types>", b'<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
            if name == "xl/worksheets/sheet1.xml":
                data = data.replace(b't="inlineStr"><is><t>Unique</t></is>', b't="s"><v>0</v>')
                data = data.replace(b'r="2"', b'r="4002"').replace(b'r="A2"', b'r="A4002"').replace(b'r="B2"', b'r="B4002"')
            out.writestr(name, data)
        out.writestr("xl/sharedStrings.xml", '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Unique</t></si></sst>')
    result = run(cfg)
    row, = output(result)
    assert row["Memo"] == "Unique" and row["Baris Sumber"] == 4002


def test_read_only_iteration(cfg, tmp_path):
    path = workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[n] for n in range(1000)])
    with book(path, tmp_path, cfg) as wb:
        assert wb.read_only
        with rows(wb, wb.wb.active) as stream:
            assert iter(stream) is stream
            assert sum(1 for _ in stream) == 1001


def test_output_failure_is_atomic(cfg, monkeypatch):
    from tabulafuse import pipeline
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[2]])
    def fail(*args):
        raise OSError("Synthetic disk failure")
    monkeypatch.setattr(pipeline, "report", fail)
    with pytest.raises(OSError):
        run(cfg)
    assert not list(cfg.TEMP_DIR.iterdir()) and not list(cfg.OUTPUT_DIR.iterdir())
