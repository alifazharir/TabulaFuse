from openpyxl import load_workbook
from tabulafuse.pipeline import run
from conftest import audit, output, workbook


def test_colors_and_split(cfg):
    cfg.ROWS_PER_SHEET = 3
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Side", "Total Bayar"], [[n, n] for n in range(5)])
    result = run(cfg)
    wb = load_workbook(result.directory / "Compiled_primary.xlsx")
    try:
        assert [s.max_row for s in wb] == [3, 3, 2]
        for ws in wb:
            assert ws["A1"].fill.fgColor.rgb == "FF17365D"
            assert ws[1][-1].value == "Side"
            assert ws[1][-1].fill.fgColor.rgb == "FFFFC0CB"
            assert ws[1][-2].fill.fgColor.rgb == "FF17365D"
        assert result.status == "RECONCILED"
    finally:
        wb.close()


def test_literal_equals_kept_inert_and_no_cached_formula(cfg):
    path = workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar", "Memo"], [["=1+1", "=literal"]])
    wb = load_workbook(path)
    wb.active["B2"].data_type = "s"
    wb.save(path)
    wb.close()
    result = run(cfg)
    assert result.status == "REVIEW REQUIRED"
    assert output(result)[0]["Claim Paid Amount"] == "=1+1"
    wb = load_workbook(result.directory / "Compiled_primary.xlsx")
    try:
        assert all(c.data_type != "f" for c in wb.active[2])
    finally:
        wb.close()
    assert any("without cache" in r["Reason"] for r in audit(result, "Warnings"))


def test_group_routing_and_repeated_run(cfg):
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar"], [[1]])
    workbook(cfg.INPUT_DIR / "b.xlsx", ["Total Bayar"], [[5]], "Monthly Secondary")
    results = [run(cfg), run(cfg)]
    assert results[0].directory != results[1].directory
    for result in results:
        assert output(result)[0]["Claim Paid Amount"] == 1
        assert output(result, group="secondary")[0]["Claim Paid Amount"] == 5


def test_empty_input_reports_no_data(cfg):
    result = run(cfg)
    assert result.status == "NO DATA"
    wb = load_workbook(result.directory / "Compilation_Summary.xlsx", read_only=True)
    assert wb.sheetnames == ["Overview", "Per Source", "Column Mapping", "Unmatched", "Warnings",
                              "Password Status", "Reconciliation", "Column Completeness", "Candidate Comparison"]
    wb.close()
