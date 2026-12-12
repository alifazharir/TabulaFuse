"""Create bounded sheets and independently scan the serialized XLSX for reconciliation."""
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
import pickle

from openpyxl import Workbook
from openpyxl.worksheet._writer import WorksheetWriter

from .formatting import headers, text_cell
from .reader import book, rows


class LocalWriter(WorksheetWriter):
    def cleanup(self):
        Path(self.out).unlink(missing_ok=True)


@contextmanager
def output_book(path):
    wb = Workbook(write_only=True)
    try:
        yield wb
        wb.save(path)
    finally:
        for sheet in wb.worksheets:
            if sheet._writer is not None:
                if not sheet.closed:
                    sheet.close()
                sheet._writer.cleanup()
        wb.close()


def new_sheet(wb, title, fields, n_standard, cfg, temp):
    if len(fields) > 16384:
        raise ValueError("Output exceeds Excel's 16,384-column limit. Split the routing group.")
    sheet = wb.create_sheet(title)
    sheet.freeze_panes = "A2"
    sheet._writer = LocalWriter(sheet, out=str(temp / (uuid4().hex + ".xml")))
    sheet._writer.write_top()
    headers(sheet, fields, n_standard, cfg)
    return sheet


def write_group(path, sources, canonical, extras, cfg, temp):
    fields = canonical + extras
    index = {name: i for i, name in enumerate(fields)}
    with output_book(path) as wb:
        sheet = new_sheet(wb, "Data 1", fields, len(canonical), cfg, temp)
        written = 1
        for source in sources:
            positions = {c.position: index[c.target] for c in source.columns}
            winners = {c.target: c for c in source.columns if not c.extra}
            pairs = [(winners[c.candidate_for], c) for c in source.columns if c.candidate_for in winners] if cfg.SUMMARY_SHEETS["Candidate Comparison"] else []
            for winner, other in pairs:
                source.comparisons[winner.position, other.position] = ([0] * 5, [])
            with source.spool.open("rb") as stream:
                for _ in range(source.before.count):
                    row, values, period = pickle.load(stream)
                    for winner, other in pairs:
                        a, b = values.get(winner.position), values.get(other.position)
                        if a is None:
                            category = 4 if b is None else 3
                        elif b is None:
                            category = 2
                        else:
                            category = 0 if a == b and isinstance(a, bool) == isinstance(b, bool) else 1
                        counts, examples = source.comparisons[winner.position, other.position]
                        counts[category] += 1
                        if category in (1, 3) and len(examples) < 5:
                            examples.append((row, a, b))
                    if written == cfg.ROWS_PER_SHEET:
                        sheet.close()
                        sheet = new_sheet(wb, f"Data {len(wb.worksheets) + 1}", fields, len(canonical), cfg, temp)
                        written = 1
                    out = [None] * len(fields)
                    for pos, value in values.items():
                        out[positions[pos]] = text_cell(sheet, value)
                    if period is not None:
                        out[index["Bulan Lapor"]] = period
                    for key, value in zip(("Sumber File", "Sumber Sheet", "Baris Sumber"),
                                          (source.file, source.sheet, row)):
                        out[index[key]] = text_cell(sheet, value)
                    sheet.append(out)
                    written += 1


def verify(path, sources, cfg, temp):
    lookup = {(s.file, s.sheet): s for s in sources}
    with book(path, temp, cfg) as reader:
        for sheet in reader.wb.worksheets:
            with rows(reader, sheet) as stream:
                _, header = next(stream)
                fields = {c["value"]: c["column"] for c in header}
                names = {v: k for k, v in fields.items()}
                for _, cells in stream:
                    data = {c["column"]: c.get("decimal", c["value"]) for c in cells}
                    source = lookup[data[fields["Sumber File"]], data[fields["Sumber Sheet"]]]
                    if cfg.SUMMARY_SHEETS["Column Completeness"]:
                        for pos, value in data.items():
                            if value is not None and value != "":
                                name = names[pos]
                                source.filled[name] = source.filled.get(name, 0) + 1
                    source.after.add(int(data[fields["Baris Sumber"]]), data.get(fields.get(cfg.AMOUNT_FIELD)),
                                     cfg.CHECK_CLAIM_PAID_TOTAL)
