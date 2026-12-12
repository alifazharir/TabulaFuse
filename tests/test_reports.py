from conftest import workbook, audit
from tabulafuse.pipeline import run


def test_new_reports_and_switches(cfg):
    path = workbook(cfg.INPUT_DIR / "a.xlsx", ["Claim Paid Amount", "Claim_Paid_Amount"], [[0, 3], [None, 5], [2, 2]])
    cfg.SUMMARY_SHEETS["Perbandingan Antar-Run"] = True
    cfg.HASH_INPUTS = True
    first = run(cfg)
    row = next(r for r in audit(first, "Keterisian Kolom") if r["Output field"] == "Claim Paid Amount")
    assert (row["Filled"], row["Empty"]) == (2, 1)
    pair = audit(first, "Perbandingan Kandidat")[0]
    assert (pair["Equal"], pair["Different"], pair["Candidate only"]) == (1, 1, 1)
    assert audit(first, "Perbandingan Antar-Run")[0]["Change"] == "First baseline"
    path.rename(cfg.INPUT_DIR / "b.xlsx")
    for name in cfg.SUMMARY_SHEETS:
        cfg.SUMMARY_SHEETS[name] = name == "Perbandingan Antar-Run"
    second = run(cfg)
    assert any(r["Change"] == "Identical content, different name" for r in audit(second, "Perbandingan Antar-Run"))
    cfg.SUMMARY_SHEETS["Perbandingan Antar-Run"] = False
    last = run(cfg)
    assert not (last.directory / "Compilation_Summary.xlsx").exists()
    assert (last.directory / "Compiled_primary.xlsx").exists()
