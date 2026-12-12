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

@pytest.mark.parametrize("headers,expected", [
    (["Claim_Paid_Amount"], [("separator", False)]),
    (["Claim_Paid_Amount", "CLAIM PAID AMOUNT"], [("unmatched", True), ("normalized", False)]),
    (["Claim Paid Amount", "Claim_Paid_Amount"], [("exact", False), ("unmatched", True)]),
])
def test_paid_underscore_fallback(cfg, headers, expected):
    cfg.CONFLICT_POLICY = "error"
    cols = match(headers, ["Claim Paid Amount"], {}, cfg, ())
    assert [(c.method, c.extra) for c in cols] == expected
    assert [c.target for c in cols if not c.extra] == ["Claim Paid Amount"]


@pytest.mark.parametrize("name", ["Provider_Name", "provider-name", "Provider_-_Name"])
def test_separator_generalizes(cfg, name):
    col, = match([name], ["Provider Name"], {}, cfg, ())
    assert (col.target, col.method, col.extra) == ("Provider Name", "separator", False)
    col, = match([name], ["Provider Name", "Provider-Name"], {}, cfg, ())
    if name == "provider-name":
        assert col.method == "normalized"
    else:
        assert col.extra


def test_bilingual_financial_aliases(cfg):
    workbook(cfg.INPUT_DIR / "a.xlsx", ["Total Bayar", "Billed", "Accepted"], [[7, 12, 9]])
    workbook(cfg.INPUT_DIR / "b.xlsx", ["Paid Claim Amount", "Billed Amount", "Approved Claim Amount"], [[5, 11, 8]])
    result = run(cfg)
    assert result.status == "RECONCILED"
    assert [(r["Claim Paid Amount"], r["Bill. Amount"], r["Claim Approved"]) for r in output(result)] == [
        (7, 12, 9), (5, 11, 8)]
    mappings = audit(result, "Column Mapping")
    assert len(mappings) == 6 and all(row["Method"] == "alias" for row in mappings)


@pytest.mark.parametrize(
    "group,target,indonesian,english,other,value,other_value",
    [
        ("education", "Student Name", "Nama Siswa", "Name of Student", "Nama Sekolah",
         "Sample Student", "Sample School"),
        ("agriculture", "Harvested Area (ha)", "Luas Panen (ha)", "Area Harvested (ha)",
         "Luas Panen (m²)", 2.5, 25000),
        ("logistics", "Net Weight (kg)", "Berat Bersih (kg)", "Net Weight (kilograms)",
         "Berat Kotor (kg)", 4, 5),
        ("aquaculture", "Dissolved Oxygen (mg/L)", "Oksigen Terlarut (mg/L)", "DO (mg/L)",
         "DO", 7.2, 81),
        ("aquaculture", "Dissolved Oxygen (mg/L)", "Oksigen Terlarut (mg/L)",
         "Dissolved Oxygen Concentration (mg/L)", "Dissolved Oxygen Saturation (%)", 7.2, 88),
        ("aquaculture", "Water Turbidity (NTU)", "Kekeruhan Air (NTU)", "Water Turbidity [NTU]",
         "Water Turbidity (FNU)", 3.2, 4.1),
        ("dairy", "Milk Yield (L/cow/day)", "Produksi Susu Sapi (L/ekor/hari)",
         "Milk Production (L/cow/day)", "Milk Yield (L/cow/milking)", 14, 7),
        ("dairy", "Cow Calving Interval (months)", "Jarak Beranak Sapi (bulan)",
         "Cattle Calving Interval (months)", "Jarak Beranak Sapi (hari)", 14, 426),
        ("forestry", "Total Tree Height (m)", "Tinggi Total Pohon (m)", "Tree Height, Total (m)",
         "Tinggi Bebas Cabang (m)", 24, 9),
        ("machinery", "Torque (N·m)", "Torsi (Nm)", "Torque [Nm]",
         "Torque (% rated)", 40, 80),
        ("machinery", "Process Temperature (K)", "Suhu Proses (K)", "Process temperature [K]",
         "Air temperature [K]", 310, 300),
        ("electrical", "Active Power (kW)", "Daya Aktif (kW)", "Real Power (kW)",
         "Daya Semu (kVA)", 8, 10),
        ("clinical", "Systolic Blood Pressure (mmHg)", "Tekanan Darah Sistolik (mmHg)",
         "SBP (mmHg)", "Blood Pressure (mmHg)", 118, "118/76"),
        ("clinical", "Diastolic Blood Pressure (mmHg)", "Tekanan Darah Diastolik (mmHg)",
         "Diastolic BP (mmHg)", "Invasive Diastolic BP (mmHg)", 76, 74),
        ("clinical", "Body Mass Index (kg/m²)", "Indeks Massa Tubuh (kg/m²)", "BMI (kg/m2)",
         "BMI-for-age z-score", 21, 0.4),
    ],
)
def test_sector_aliases_with_custom_template(cfg, tmp_path, group, target, indonesian, english,
                                            other, value, other_value):
    cfg.GROUPS = (group,)
    cfg.ROUTES = [("*", "Records", group)]
    cfg.CHECK_CLAIM_PAID_TOTAL = False
    cfg.TEMPLATE_FILE = workbook(tmp_path / "template.xlsx", [target], [], "Fields")
    cfg.TEMPLATE_SHEETS = {group: "Fields"}

    workbook(cfg.INPUT_DIR / "a.xlsx", [indonesian, other], [[value, other_value]], "Records")
    workbook(cfg.INPUT_DIR / "b.xlsx", [english], [[value]], "Records")
    result = run(cfg)

    assert result.status == "ROWS VERIFIED"
    first, second = output(result, group=group)
    assert first[target] == second[target] == value
    assert first[other] == other_value
    mapping = {r["Source header"]: r for r in audit(result, "Column Mapping")}
    normalized_headers = {"Water Turbidity [NTU]", "Process temperature [K]"}
    for header in (indonesian, english):
        expected_method = "normalized" if header in normalized_headers else "alias"
        assert mapping[header]["Method"] == expected_method
        assert mapping[header]["Target header"] == target
    assert mapping[other]["Method"] == "unmatched"
    assert mapping[other]["Classification"] == "Extra"
