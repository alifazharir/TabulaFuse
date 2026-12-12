"""Generate audit tables from admitted sources, rejected sources and output readback."""
from collections import defaultdict
from decimal import Decimal, localcontext

from .formatting import text_cell
from .writer import new_sheet, output_book


def write_table(wb, title, names, records, cfg, temp):
    ws = new_sheet(wb, title, names, len(names), cfg, temp)
    for i, record in enumerate(records):
        if i and i % 1_048_575 == 0:
            ws.close()
            ws = new_sheet(wb, f"{title} {1 + i // 1_048_575}", names, len(names), cfg, temp)
        ws.append([text_cell(ws, v) for v in record])


def money(totals, check):
    # Store decimal totals as text so even long totals are exact in the audit workbook.
    return format(totals.amount, "f") if check and not totals.unknown else None


def report(path, status, files, sources, fields, extras, cfg, temp):
    check = cfg.CHECK_CLAIM_PAID_TOTAL
    ok = sum(f.state == "Processed" for f in files)
    failed = sum(f.state == "Failed" for f in files)
    before = [s.before for s in sources]
    after = [s.after for s in sources]
    def grand(totals):
        if not check or not totals or any(t.unknown for t in totals):
            return None
        with localcontext() as ctx:
            ctx.prec = 700
            return format(sum((t.amount for t in totals), Decimal(0)), "f")
    overview = [
        ("Status", status), ("Workbooks discovered", len(files)), ("Workbooks processed", ok),
        ("Workbooks failed", failed), ("Workbooks not attempted", sum(f.state == "Not attempted" for f in files)),
        ("Selected source sheets observed", len(sources)), ("Source records observed", sum(t.count for t in before)),
        ("Output records verified", sum(t.count for t in after)),
        ("Source amount (observed)", grand(before)), ("Output amount (verified)", grand(after)),
        ("Amount field", cfg.AMOUNT_FIELD), ("Amount check enabled", check),
    ]
    for group in fields:
        overview.extend([(f"Canonical fields including metadata: {group}", len(fields[group])),
                         (f"Unmatched fields: {group}", len(extras.get(group, [])))])
    if not any(cfg.SUMMARY_SHEETS.values()):
        return
    with output_book(path) as wb:
        def table(title, names, records):
            if not cfg.SUMMARY_SHEETS[title]:
                return
            write_table(wb, title, names, records, cfg, temp)
        table("Overview", ["Metric", "Value"], overview)
        table("Per Source", ["File", "Sheet", "Group", "Observed rows", "Output rows", "Missing observed rows",
                             "Source amount", "Output amount", "Check"],
              ((s.file, s.sheet, s.group, s.before.count, s.after.count, s.before.count - s.after.count,
                money(s.before, check), money(s.after, check), s.result(check)) for s in sources))
        table("Pemetaan Kolom", ["File", "Sheet", "Group", "Position", "Source header", "Target header",
                                 "Method", "Classification", "Reason / suggestion", "Workbook accepted"],
              ((s.file, s.sheet, s.group, c.position, c.raw, c.target, c.method,
                "Extra" if c.extra else "Canonical", c.note, s.committed) for s in sources for c in s.columns))
        locations = defaultdict(set)
        for s in sources:
            if s.committed:
                for c in s.columns:
                    if c.extra:
                        locations[s.group, c.target].add((s.file, s.sheet))
        table("Unmatched", ["Group", "Output header", "Source file", "Source sheet", "File count", "Sheet count"],
              ((g, name, f, sheet, len({loc[0] for loc in locs}), len(locs))
               for (g, name), locs in locations.items() for f, sheet in sorted(locs)))
        def warnings():
            for f in files:
                if f.reason:
                    yield f.name, None, None, None, f.reason, 1
            for s in sources:
                for (reason, col), (count, first) in s.warnings.items():
                    yield s.file, s.sheet, first, col, reason, count
        table("Warnings", ["File", "Sheet", "First source row", "Source column", "Reason", "Occurrences"], warnings())
        table("Password Status", ["File", "Open status", "Processing status", "Detail"],
              ((f.name, f.password, f.state, f.reason) for f in files))
        table("Reconciliation", ["File", "Sheet", "Group", "Source rows", "Saved rows", "Source amount",
                                 "Saved amount", "Unknown before", "Unknown after", "Row/amount sequence match", "Status"],
              ((s.file, s.sheet, s.group, s.before.count, s.after.count, money(s.before, check), money(s.after, check),
                s.before.unknown, s.after.unknown, s.before.fingerprint.digest() == s.after.fingerprint.digest(),
                s.result(check)) for s in sources))
        from .reports import coverage, candidates, changes
        table("Keterisian Kolom", ["File", "Sheet", "Group", "Output field", "Source header", "Method", "Rows", "Filled", "Empty", "Filled (%)", "Status"], coverage(sources, fields))
        table("Perbandingan Kandidat", ["File", "Sheet", "Field", "Selected", "Candidate", "Equal", "Different", "Selected only", "Candidate only", "Both empty", "Example row", "Selected value", "Candidate value"], candidates(sources))
        if cfg.SUMMARY_SHEETS["Perbandingan Antar-Run"]:
            table("Perbandingan Antar-Run", ["Scope", "Group", "Sheet", "Field", "Previous", "Current", "Change"], changes(path.parent, sources, files, cfg, status))
