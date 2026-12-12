import pytest

from conftest import audit, output, workbook
from tabulafuse.matching import match
from tabulafuse.pipeline import run


@pytest.mark.parametrize("unit,other", [
    ("mW", "MW"), ("Pa", "pA"), ("MB", "mB"), ("MB", "Mb"), ("MiB/s", "Mib/s"),
    ("mg/L", "Mg/L"), ("mmol/L", "Mmol/L"), ("ms", "mS"), ("mV", "MV"),
    ("mA", "MA"), ("mHz", "MHz"), ("nm", "Nm"), ("pF", "PF"), ("kg", "KG"),
    ("mPa·s", "MPa·s"), ("mWh", "MWh"), ("m²", "M²"), ("cm2", "Cm2"),
    ("°C", "°c"), ("Rbit/s", "rbit/s"), ("kΩ", "KΩ"), ("mmHg", "MMHG"),
])
def test_symbol_case_at_each_automatic_matching_stage(cfg, unit, other):
    target = f"Sensor Reading {unit}"
    for label, symbol, expected in [
        ("SENSOR READING", unit, "normalized"), ("sensor-reading", unit, "separator"),
        ("SENSOR READING", other, "unmatched"), ("sensor_reading", other, "unmatched"),
    ]:
        raw = f"{label} {symbol}"
        col, = match([raw], [target], {}, cfg, ())
        assert (col.method, col.target) == (expected, raw if expected == "unmatched" else target)
        if col.extra:
            assert "Suggestion only" not in col.note


@pytest.mark.parametrize("raw,target", [
    ("hamwar ID", "HAMWAR Id"), ("xxmw01", "xxMW01"), ("mbank", "MBANK"),
    ("AS OF DATE", "As Of Date"), ("CREATED AT", "Created At"),
    ("a claim", "A Claim"), ("aVERAGE (daily)", "Average (DAILY)"),
    ("Claim_Paid_Amount", "Claim Paid Amount"),
    ("pressure [Pa]", "Pressure [Pa]"), ("mW reading", "mW Reading"),
    ("flow (µL/s)", "Flow (μL/s)"), ("resistance (kΩ)", "Resistance (kΩ)"),
])
def test_label_text_and_typographic_unit_variants(cfg, raw, target):
    col, = match([raw], [target], {}, cfg, ())
    assert not col.extra and col.target == target


@pytest.mark.parametrize("unit", ["mW", "MW", "pA", "Pa", "MB", "mB", "MHz", "MiB/s",
                                  "mg/L", "N·m", "m/s²", "°C", "µA", "L/cow/day", "N m", "mg / L", "aS", "as", "%", "‰", "°"])
def test_optional_space_at_unit_annotation(cfg, unit):
    for opening, closing in [("(", ")"), ("[", "]")]:
        for before, left, right in [("", " ", " "), ("  ", "", ""), (" ", " ", ""), ("", "", "\t")]:
            padded = "Daya" + before + opening + left + unit + right + closing
            compact = f"DAYA({unit})"
            bare = f"Daya {unit}"
            for source, target in [(padded, compact), (compact, padded), (bare, padded), (padded, bare)]:
                col, = match([source], [target], {}, cfg, ())
                assert (col.target, col.method, col.extra) == (target, "normalized", False)


def test_optional_unit_space_keeps_symbol_case_and_ordinary_qualifiers(cfg):
    for raw, target in [("DAYA(mW)", "Daya (MW)"), ("DAYA( mW )", "Daya(MW)"),
                        ("Daya mW", "Daya[MW]"), ("Daya(MW)", "Daya mW"),
                        ("Duration AS", "Duration(as)"), ("Duration aS", "Duration(as)"),
                        ("DayamW", "Daya(mW)"), ("Status draft", "Status(draft)"),
                        ("Daya[ mW ]", "Daya[MW]"), ("Daya[ mW ]", "Daya(MW)"),
                        ("Status[draft]", "Status(draft)"), ("Status( draft )", "Status(draft)"),
                        ("Status(draft)", "Status (draft)")]:
        col, = match([raw], [target], {}, cfg, ())
        assert col.extra and col.method == "unmatched"


def test_suggestions_keep_the_same_unit(cfg):
    col, = match(["Powre (mW)"], ["Power (MW)", "Power (mW)"], {}, cfg, ())
    assert col.extra and col.note == "Suggestion only: Power (mW)"


def test_units_survive_alias_loading_template_validation_and_excel_output(cfg, tmp_path):
    cfg.GROUPS = ("meter",)
    cfg.ROUTES = [("*", "Measurements", "meter")]
    cfg.CHECK_CLAIM_PAID_TOTAL = False
    cfg.SCHEMA_DIR = tmp_path / "schemas"
    cfg.SCHEMA_DIR.mkdir()
    (cfg.SCHEMA_DIR / "aliases.yaml").write_text(
        '"Daya (mW)": "Load Power (mW)"\n'
        '"Daya(mW)": "Load Power (mW)"\n'
        '"Daya (MW)": "Load Power (MW)"\n'
        '"Other Power (mW)": "Load Power (MW)"\n',
        encoding="utf-8",
    )
    fields = ["Load Power (mW)", "Load Power (MW)", "HAMWAR", "Reading (Pa)"]
    cfg.TEMPLATE_FILE = workbook(tmp_path / "template.xlsx", fields, [], "Fields")
    cfg.TEMPLATE_SHEETS = {"meter": "Fields"}

    workbook(cfg.INPUT_DIR / "a.xlsx",
             ["DAYA(mW)", "daya (MW)", "Daya (mw)", "Other Power (mW)",
              "hamwar", "Reading (pA)", "READING (Pa)"],
             [[12, 45, 6, 8, "A", 4, 7]], "Measurements")
    workbook(cfg.INPUT_DIR / "b.xlsx", ["Load_Power[ mW ]", "LOAD POWER MW"],
             [[3, 9]], "Measurements")

    result = run(cfg)
    assert result.status == "ROWS VERIFIED"
    first, second = output(result, group="meter")
    assert [first[k] for k in fields] == [12, 45, "A", 7]
    assert first["Reading (pA)"] == 4
    assert [second[k] for k in fields[:2]] == [3, 9]
    assert first["Daya (mw)"] == 6 and first["Other Power (mW)"] == 8
    mappings = {row["Source header"]: row for row in audit(result, "Column Mapping")}
    for header, target, method in [
        ("DAYA(mW)", fields[0], "alias"), ("daya (MW)", fields[1], "alias"),
        ("Load_Power[ mW ]", fields[0], "separator"), ("LOAD POWER MW", fields[1], "normalized"),
        ("Daya (mw)", "Daya (mw)", "unmatched"),
        ("Other Power (mW)", "Other Power (mW)", "unmatched"),
        ("Reading (pA)", "Reading (pA)", "unmatched"), ("READING (Pa)", fields[3], "normalized"),
    ]:
        assert (mappings[header]["Target header"], mappings[header]["Method"]) == (target, method)
