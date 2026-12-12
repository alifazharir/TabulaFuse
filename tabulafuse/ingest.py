"""Validate and spool one source sheet before admitting its workbook to output."""
from datetime import date, time, timedelta
from decimal import Decimal
import pickle

from .errors import InputFailure
from .matching import Column, match
from .reader import number_format, rows
from .schema import PROVENANCE
from .transform import converted, reporting_period


def value_kind(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float, Decimal)):
        return "number"
    if isinstance(value, (date, time, timedelta)):
        return "date/time"
    return "text"


def ingest(reader, ws, source, canonical, aliases, cfg):
    columns = source.columns
    year_name, month_name = cfg.PERIOD_FIELDS
    with rows(reader, ws) as stream, source.spool.open("wb") as out:
        found_header = False
        for row, cells in stream:
            if row < cfg.HEADER_ROW:
                continue
            if row == cfg.HEADER_ROW:
                width = max((c["column"] for c in cells if c["value"] is not None), default=0)
                if width > 16384:
                    raise InputFailure("Source exceeds Excel column limit")
                headers = [None] * width
                for c in cells:
                    if c["column"] <= width:
                        headers[c["column"] - 1] = c["value"]
                columns.extend(match(headers, canonical, aliases, cfg, PROVENANCE))
                for col in columns:
                    if col.note.startswith("Mapping conflict"):
                        source.warn(col.note, row, col.raw)
                        if col.note == "Mapping conflict for " + cfg.AMOUNT_FIELD:
                            source.ambiguous_amount = True
                found_header = bool(width)
                continue
            cells = [c for c in cells if c["value"] is not None]
            if not cells:
                continue
            if not found_header:
                raise InputFailure("Missing configured header row")
            data = {}
            period = {}
            paid = None
            has_period = False
            has_id = False
            for cell in cells:
                pos = cell["column"]
                if not 1 <= pos <= 16384:
                    raise InputFailure("Invalid source column position")
                while len(columns) < pos:
                    i = len(columns) + 1
                    columns.append(Column(i, "", f"Column {i}", "unmatched", "Missing header", True))
                col = columns[pos - 1]
                if col.extra:
                    col.types.add(value_kind(cell["value"]))
                elif col.target == cfg.AMOUNT_FIELD:
                    paid = cell.get("decimal", cell["value"])
                if col.raw in (year_name, month_name):
                    period[col.raw] = cell["value"]
                fmt = number_format(reader.wb, cell["style_id"]) if col.target in cfg.ID_FIELDS else ""
                val = converted(cell, col, fmt, cfg, source, row)
                data[pos] = val
                if not col.extra and col.target == "Bulan Lapor":
                    has_period = val is not None
                if not col.extra and col.target == "Claims Id":
                    has_id = val is not None
            derived = None
            if not has_period:
                derived = reporting_period(period.get(year_name), period.get(month_name))
                source.warn("Reporting period derived" if derived else "Reporting period unavailable", row)
            if "Claims Id" in canonical and not has_id:
                source.warn("Missing claim ID", row)
            if cfg.CHECK_CLAIM_PAID_TOTAL and (not isinstance(paid, (Decimal, int, float)) or isinstance(paid, bool)):
                source.warn("Amount unavailable or nonnumeric", row, cfg.AMOUNT_FIELD)
            source.before.add(row, paid, cfg.CHECK_CLAIM_PAID_TOTAL)
            pickle.dump((row, data, derived), out, protocol=5)
        if not found_header:
            source.warn("Empty sheet or header", cfg.HEADER_ROW)
