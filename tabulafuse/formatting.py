from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill


def text_cell(ws, value):
    if isinstance(value, str):
        cell = WriteOnlyCell(ws, value=value)
        cell.data_type = "s"  # Preserve literal strings beginning with '=' and Excel error tokens.
        return cell
    return value


def headers(ws, names, standard_count, cfg):
    result = []
    for i, name in enumerate(names):
        standard = i < standard_count
        cell = text_cell(ws, name)
        fill = cfg.MATCHED_HEADER_COLOR if standard else cfg.UNMATCHED_HEADER_COLOR
        font = cfg.HEADER_FONT_COLOR if standard else cfg.EXTRA_FONT_COLOR
        cell.fill = PatternFill("solid", fgColor="FF" + fill.lstrip("#"))
        cell.font = Font(name="Calibri", bold=True, color="FF" + font.lstrip("#"))
        result.append(cell)
    ws.append(result)
