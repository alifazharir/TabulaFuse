# TabulaFuse Wiki: your first compilation

## 1. Run the demo

Open PowerShell in the repository folder. These commands install the dependencies, create two sample workbooks and compile them.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe examples/make_demo.py
.\.venv\Scripts\python.exe main.py
```

Open the output directory printed by the last command. With the defaults, Overview in Compilation_Summary.xlsx should show 16 saved records and a total amount of 90. Generate the samples once. To repeat the compilation, run only the last command.

## 2. Point main.py at your own folders

Replace the two existing path assignments in main.py with your actual folders. The paths can use different drives.

```python
from pathlib import Path

INPUT_DIR = Path(r"C:\Reports\Incoming")
OUTPUT_DIR = Path(r"D:\Reports\Compiled")
```

The input folder must exist. TabulaFuse searches its subfolders and creates a new output directory for each run. Use a separate input folder for the demo files.

## 3. Route sheets and match headers

In config.py, each ROUTES entry contains a file pattern, a sheet pattern and a group. For example, put `("monthly/*.xlsx", "Claims", "primary")` before broader rules to send the Claims sheets under monthly to the primary group. The first matching rule wins. Configure routing for each sheet you intend to process.

Canonical column order comes from `schemas/<group>.yaml` or the configured template. TabulaFuse includes starter aliases in `schemas/aliases.yaml`. You can add or remove entries there to match the headers in your files.

In TabulaFuse 0.2.2, a recognized trailing unit can follow a space or appear in parentheses or square brackets. All three forms match automatically, and label text can differ in case. Unit symbols remain case-sensitive. See the [unit matching examples in the README](../../README.md#case-sensitive-unit-symbols).

A header such as Claim-Paid-Amount can use the separator fallback when the canonical field is available. With both CLAIM PAID AMOUNT and Claim_Paid_Amount in one sheet, the former supplies the canonical amount and the latter is preserved as an extra.

## 4. Choose the summary sheets

Edit the existing assignments under **Compilation Summary Settings** in main.py. Python uses capitalized `True` and `False`. Each switch controls the worksheet in the same row.

| Switch | Worksheet | Default | What to look for |
| --- | --- | --- | --- |
| is_overview_added | Overview | True | Run status and totals |
| is_per_source_added | Per Source | True | Counts per workbook and sheet |
| is_column_mapping_added | Column Mapping | True | Original header, output header and matching method |
| is_unmatched_added | Unmatched | True | Extra columns and their sources |
| is_warnings_added | Warnings | True | Reasons, occurrence counts and first affected row |
| is_password_status_added | Password Status | True | Which workbooks opened successfully |
| is_reconciliation_added | Reconciliation | True | Source counts and amounts compared with saved values |
| is_column_completeness_added | Column Completeness | True | Filled and empty counts, including absent headers |
| is_candidate_comparison_added | Candidate Comparison | True | Conflicting values and examples with source row numbers |
| is_run_comparison_added | Run Comparison | False | Changes against an earlier compilation |

To compare monthly deliveries, enable the following settings before compiling both deliveries into the same output root:

```python
is_run_comparison_added = True
compare_file_hashes = True
```

The first enabled run writes comparison.json as its baseline. The next enabled run compares against the previous saved baseline. Hashing reads each successfully processed input file and can identify identical bytes under a new name. Keep comparison.json with its run directory.

## 5. Check the result

Start with Overview, then use Per Source and Reconciliation to check which sheets and amounts were verified. In a compiled workbook, blue headers are canonical or metadata fields and pink headers retain extra source fields. Use Sumber File, Sumber Sheet and Baris Sumber to trace a value back to its original cell's row. Column Completeness counts numeric zero as filled. Candidate Comparison shows up to five examples per candidate pair where values differ or only the candidate is populated.

For a failed or partially processed run, open Password Status and Warnings before using the totals. [Troubleshooting](../troubleshooting.md) · [Mapping policy](../mapping-policy.md)
