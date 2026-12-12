import pytest
from tabulafuse.errors import InputFailure
from tabulafuse.matching import match
from tabulafuse.pipeline import run
from conftest import audit, output, workbook


def test_priority_and_suggestions(cfg):
    cols = match(["Total Bayar", " Claim  Paid Amount ", "Claim Paid Amount", "Claim Paid Amoun"],
                 ["Claim Paid Amount"], {"total bayar": "Claim Paid Amount"}, cfg, ())
    assert [c.method for c in cols] == ["alias", "normalized", "exact", "unmatched"]
    assert [c.extra for c in cols] == [True, True, False, True]
    assert "Suggestion only" in cols[-1].note


def test_conflict_is_preserved_and_blocks_financial_signoff(cfg):
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar", "Claim Paid Amount"], [[99, 10]])
    result = run(cfg)
    assert result.status == "REVIEW REQUIRED"
    row, = output(result)
    assert row["Total Bayar"] == 99 and row["Claim Paid Amount"] == 10
    assert any("conflict" in w["Reason"] for w in audit(result, "Warnings"))


def test_error_conflict_rejects_entire_workbook(cfg):
    cfg.CONFLICT_POLICY = "error"
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Claim Paid Amount", "Total Bayar"], [[10, 99]])
    result = run(cfg)
    assert result.status == "INCOMPLETE"
    assert not list(result.directory.glob("Compiled*"))


def test_unknown_names_only_merge_on_observed_type_match(cfg):
    for name, value in [("a", 9), ("b", "note"), ("c", 42)]:
        workbook(cfg.INPUT_DIR / f"{name}.xlsx", ["Total Bayar", "Detail"], [[1, value]])
    result = run(cfg)
    data = output(result)
    assert [r.get("Detail") for r in data] == [9, None, 42]
    assert data[1]["Detail [2]"] == "note"
    assert {r["File count"] for r in audit(result, "Unmatched")} == {1, 2}


def test_duplicate_blank_headers_and_existing_provenance(cfg):
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar", "Tag", "Tag", None, "Sumber File"],
             [[1, "red", "blue", "loose", "original"]])
    row, = output(run(cfg))
    assert [row[k] for k in ("Tag", "Tag [2]", "Column 4", "Sumber File", "Sumber File [2]")] == [
        "red", "blue", "loose", "a.xlsx", "original"]


def test_late_column_without_header(cfg):
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[2], [3, None, "found"]])
    row = output(run(cfg))[1]
    assert row["Column 3"] == "found"


def test_template_controls_order_and_is_excluded(cfg):
    cfg.GROUPS = ("primary",)
    cfg.TEMPLATE_FILE = workbook(cfg.INPUT_DIR / "template.xlsx", ["City", "Claim Paid Amount", "Zip"], [])
    workbook(cfg.INPUT_DIR / "a.xlsx", ["City", "Total Bayar", "Extra"], [["Test", 6, True]])
    result = run(cfg)
    row, = output(result)
    assert list(row)[4:] == ["City", "Claim Paid Amount", "Zip", "Extra"]
    assert len(audit(result, "Password Status")) == 1
