from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re

from openpyxl.compat.strings import safe_string


def converted(cell, col, fmt, cfg, source, row):
    value = cell["value"]
    numeric = cell.get("decimal")
    target = col.target
    def note(msg):
        source.warn(msg, row, col.raw)
    if cell["warning"]:
        note(cell["warning"])
    if cell["data_type"] == "e":
        note("Excel error retained as text")
    if not col.extra and value is not None:
        if value in cfg.NULL_PLACEHOLDERS.get(target, ()):
            note("Configured null placeholder")
            return None
        if target in cfg.ID_FIELDS and numeric is not None:
            note("Numeric identifier rendered as text")
            if numeric == numeric.to_integral_value() and re.fullmatch(r"0+", fmt):
                return str(int(numeric)).zfill(len(fmt))
            return format(numeric, "f")
        if target in cfg.DATE_FIELDS and isinstance(value, str):
            for pattern in cfg.DATE_FORMATS:
                try:
                    result = datetime.strptime(value, pattern)
                except ValueError:
                    continue
                note("Text date converted")
                return result
            note("Unrecognized or ambiguous date retained")
        if target in cfg.PERCENT_FIELDS and isinstance(value, str) and value.endswith("%"):
            try:
                n = Decimal(value[:-1]) / 100
                if n.is_finite():
                    note("Text percentage converted")
                    return n
            except InvalidOperation:
                pass
            note("Invalid percentage retained")
    if numeric is not None and Decimal(safe_string(value)) != numeric:
        note("Numeric precision exceeds writer precision; exact digits retained as text")
        return str(numeric)
    return value


def reporting_period(year, month):
    if not re.fullmatch(r"[0-9]{4}", str(year)) or not re.fullmatch(r"[0-9]{1,2}", str(month)):
        return None
    try:
        return date(int(year), int(month), 1)
    except ValueError:
        return None
