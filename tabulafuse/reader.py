"""Stream worksheet XML and index shared strings on disk (openpyxl 3.1.5 adapter)."""
from contextlib import closing, contextmanager
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from defusedxml.ElementTree import iterparse
from openpyxl.cell.text import Text
from openpyxl.reader.excel import ExcelReader, SHARED_STRINGS
from openpyxl.xml.constants import SHEET_MAIN_NS
from openpyxl.worksheet._reader import WorkSheetParser, FORMULA_TAG, VALUE_TAG

NS = "{" + SHEET_MAIN_NS + "}"


def elements(stream, tag, container):
    """Detach completed rows/items, including their XML nodes, from the parent."""
    parent = None
    for event, node in iterparse(stream, events=("start", "end")):
        if event == "start" and node.tag == container:
            parent = node
        elif event == "end" and node.tag == tag and parent is not None:
            yield node
            parent.remove(node)
            node.clear()
        elif event == "end" and node.tag == container:
            break


class Strings:
    def __init__(self, db, stream):
        db.execute("CREATE TABLE strings (id INTEGER PRIMARY KEY, value TEXT)")
        items = elements(stream, NS + "si", NS + "sst")
        db.executemany("INSERT INTO strings VALUES (?,?)",
                       ((i, Text.from_tree(node).content) for i, node in enumerate(items)))
        db.commit()

        @lru_cache(maxsize=64)
        def get(index):
            item = db.execute("SELECT value FROM strings WHERE id=?", (index,)).fetchone()
            if item is None:
                raise ValueError("Invalid shared-string index")
            return item[0]
        self.get = get

    def __getitem__(self, index):
        return self.get(index)


class Reader(ExcelReader):
    def read_strings(self):
        part = self.package.find(SHARED_STRINGS)
        if part:
            with self.archive.open(part.PartName.lstrip("/")) as xml:
                self.shared_strings = Strings(self.database, xml)


@contextmanager
def book(path, temp, cfg):
    with TemporaryDirectory(dir=temp) as scratch, closing(sqlite3.connect(Path(scratch) / "strings.db")) as db:
        db.execute(f"PRAGMA cache_size={-1024 * int(cfg.CACHE_MIB)}")
        reader = Reader(path, read_only=True, data_only=True, keep_links=False)
        try:
            reader.database = db
            reader.read()
            yield reader
        finally:
            reader.archive.close()


class Parser(WorkSheetParser):
    def parse_cell(self, element):
        cell = super().parse_cell(element)
        formula = element.find(FORMULA_TAG)
        cell["warning"] = None
        if formula is not None and cell["value"] is None:
            cell["value"] = "=" + (formula.text or "[formula]")
            cell["warning"] = "Formula without cache retained as text"
        elif cell["data_type"] == "n" and cell["value"] is not None:
            cell["decimal"] = Decimal(element.findtext(VALUE_TAG))
        return cell


@contextmanager
def rows(reader, sheet):
    with sheet._get_source() as xml:
        parser = Parser(xml, reader.shared_strings, data_only=True, epoch=reader.wb.epoch,
                        date_formats=reader.wb._date_formats, timedelta_formats=reader.wb._timedelta_formats)
        def generate():
            for node in elements(xml, NS + "row", NS + "sheetData"):
                result = parser.parse_row(node)
                parser.row_dimensions.clear()
                yield result
        yield generate()


def number_format(wb, style):
    from openpyxl.styles.numbers import BUILTIN_FORMATS
    fmt = wb._cell_styles[style].numFmtId
    return BUILTIN_FORMATS.get(fmt, "") if fmt < 164 else wb._number_formats[fmt - 164]
