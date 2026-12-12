from datetime import datetime
from decimal import Decimal
from openpyxl import load_workbook
from tabulafuse.pipeline import run
from conftest import audit, output, workbook


def test_revisions_aliases_provenance_and_amounts(cfg):
    workbook(cfg.INPUT_DIR / "old.xlsx", ["Total Bayar", "IDAdmedika", "Revision"], [[1.1, "0004", "BEFORE"]])
    workbook(cfg.INPUT_DIR / "new.xlsx", ["Claims Id", "Claim Paid Amount", "Revision"], [["0004", -2.25, "AFTER"]])
    result = run(cfg)
    records = output(result)
    assert result.status == "RECONCILED"
    assert [r["Claims Id"] for r in records] == ["0004", "0004"]
    assert [r["Revision"] for r in records] == ["AFTER", "BEFORE"]
    assert [(r["Sumber File"], r["Sumber Sheet"], r["Baris Sumber"]) for r in records] == [
        ("new.xlsx", "Primary", 2), ("old.xlsx", "Primary", 2)]
    counts = audit(result, "Reconciliation")
    assert all(r["Source rows"] == r["Saved rows"] == 1 and r["Status"] == "MATCH" for r in counts)
    assert sum(Decimal(r["Saved amount"]) for r in counts) == Decimal("-1.15")


def test_date_id_percentage_null_period(cfg):
    cfg.PERCENT_FIELDS = ("Rate",)
    cfg.NULL_PLACEHOLDERS = {"Remarks": ("--",)}
    cfg.GROUPS = ("primary",)
    cfg.TEMPLATE_FILE = workbook(cfg.INPUT_DIR / "template.xlsx",
                                 ["Claims Id", "Payment Date", "Rate", "Claim Paid Amount", "Remarks"], [])
    path = workbook(cfg.INPUT_DIR / "old.xlsx",
                    ["IDAdmedika", "Tgl Bayar", "Rate", "Total Bayar", "Remarks", "Tahun", "Bulan"],
                    [[42, "04-JAN-2022", "12.5%", 13, "--", 2022, 1],
                     ["0009", "04/05/2022", "invalid", 9, "ok", "bad", 14]])
    wb = load_workbook(path)
    wb.active["A2"].number_format = "00000"
    wb.save(path)
    wb.close()
    result = run(cfg)
    a, b = output(result)
    assert (a["Claims Id"], a["Payment Date"], a["Rate"], a["Remarks"], a["Bulan Lapor"]) == (
        "00042", datetime(2022, 1, 4), 0.125, None, datetime(2022, 1, 1))
    assert (b["Claims Id"], b["Payment Date"], b["Bulan Lapor"]) == ("0009", "04/05/2022", None)
    assert any("ambiguous date" in r["Reason"] for r in audit(result, "Warnings"))


def test_missing_and_text_amounts_are_incomparable(cfg):
    workbook(cfg.INPUT_DIR / "mixed.xlsx", ["Total Bayar", "Claims Id"], [[None, "a"], ["1,200", "b"], [0, "c"]])
    result = run(cfg)
    rec, = audit(result, "Reconciliation")
    assert result.status == "REVIEW REQUIRED" and rec["Unknown before"] == 2
    assert rec["Source amount"] is None
    assert [r["Claim Paid Amount"] for r in output(result)] == [None, "1,200", 0]


def test_rollback_prior_sheet_on_failed_workbook(cfg):
    path = workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[5]])
    wb = load_workbook(path)
    wb.create_sheet("Bad").append(["Total Bayar", "Claim Paid Amount"])
    wb.save(path)
    wb.close()
    cfg.CONFLICT_POLICY = "error"
    workbook(cfg.INPUT_DIR / "b.xlsx", ["Total Bayar"], [[7]])
    result = run(cfg)
    assert result.status == "INCOMPLETE"
    assert [r["Claim Paid Amount"] for r in output(result)] == [7]
    assert any(r["Missing observed rows"] == 1 for r in audit(result, "Per Source"))


def test_readback_detects_compensating_financial_changes(cfg, monkeypatch):
    from tabulafuse import pipeline
    original = pipeline.write_group
    def modified(path, *args):
        original(path, *args)
        wb = load_workbook(path)
        col = [c.value for c in wb.active[1]].index("Claim Paid Amount") + 1
        for row, amount in [(2, 6), (3, 4)]:
            wb.active.cell(row, col, amount)
        wb.save(path)
        wb.close()
    monkeypatch.setattr(pipeline, "write_group", modified)
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[5], [5]])
    result = run(cfg)
    rec, = audit(result, "Reconciliation")
    assert result.status == "REVIEW REQUIRED" and rec["Status"] == "MISMATCH"
    assert rec["Saved amount"] == rec["Source amount"] == "10"


def test_check_disabled_explicit_status(cfg):
    cfg.CHECK_CLAIM_PAID_TOTAL = False
    workbook(cfg.INPUT_DIR / "a.xlsx", ["City"], [["Test"]])
    assert run(cfg).status == "ROWS VERIFIED"
