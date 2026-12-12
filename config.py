"""Compilation policies. Edit input/output paths in main.py."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMP_DIR = ROOT / "data/temp"
LOG_DIR = ROOT / "data/logs"
LOG_ENABLED = True  # Aggregate run status only
SCHEMA_DIR = ROOT / "schemas"
ENV_FILE = ROOT / ".env"

GROUPS = ("primary", "secondary")
# First matching rule wins. Patterns match relative path and sheet, case-insensitive.
# Add specific historical file/sheet rules here before processing a mixed workbook.
ROUTES = [
    ("*", "*secondary*", "secondary"),
    ("*", "*primary*", "primary"),
    ("*secondary*", "*", "secondary"),
    ("*primary*", "*", "primary"),
]
DEFAULT_GROUP = None  # Set to a selected group for other domains or unlabelled inputs.
SKIP_SHEETS = ("Ringkasan", "Pemetaan Kolom", "Column Mapping", "Overview")
# Optional workbook overriding YAML field order. Example: ROOT / "Header Worksheet 2025.xlsx"
TEMPLATE_FILE = None
TEMPLATE_SHEETS = {"primary": "Primary", "secondary": "Secondary"}
HEADER_ROW = 1  # Applies to input sheets and template.
MATCHED_HEADER_COLOR = "#17365D"
UNMATCHED_HEADER_COLOR = "#FFC0CB"
HEADER_FONT_COLOR = "#FFFFFF"
EXTRA_FONT_COLOR = "#292029"
ROWS_PER_SHEET = 1_000_000  # Includes header. Maximum 1,048,576.
CACHE_MIB = 8  # SQLite shared-string page cache; processing holds one data row at a time.
CONFLICT_POLICY = "preserve"  # preserve as separate pink column, or error (reject workbook)
FUZZY_SUGGESTIONS = True
FUZZY_CUTOFF = 0.82
ON_FILE_ERROR = "skip"  # stop or skip. Either produces a non-success run status.
CHECK_CLAIM_PAID_TOTAL = True
AMOUNT_FIELD = "Claim Paid Amount"
DATE_FIELDS = ("DOB", "Payment Date", "Event Start Date", "Event End Date", "Start Policy", "End Policy")
DATE_FORMATS = ("%Y-%m-%d", "%d-%b-%Y")
ID_FIELDS = ("Claims Id", "Claim No", "Member No", "Policy No", "Hospital Invoice No")
PERCENT_FIELDS = ()  # Opt in to converting '12.5%' to 0.125.
NULL_PLACEHOLDERS = {}  # Per-field literal placeholders, e.g. {"Remarks": ("N/A",)}
PERIOD_FIELDS = ("Tahun", "Bulan")  # Derive Bulan Lapor only from valid year/month.
