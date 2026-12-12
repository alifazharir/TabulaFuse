# Codex Build Spec — TabulaFuse 0.1

Implementation record: the original scaffold requirements below are retained for provenance.
The project now runs through `python main.py`. The operator corrected the original entrypoint requirement during implementation: input and output paths belong in `main.py`, processing policies in `config.py`.
The historical reference workbook was unavailable during validation. The supplied claims profiles cover the known scaffold fields and approved aliases; configured template sheets determine the authoritative order.
The acceptance and verification details are in README.md and docs/performance.md.

## Required
1. Windows-compatible Python >=3.11, no paid API or cloud required.
2. Choose multiple files/directories recursively; groups: Primary and Secondary.
3. Use `main.py` for the input/output locations and entrypoint; use `config.py` for policies.
4. Load password candidates from ignored `.env` (JSON list + per-file JSON mapping).
   Attempt per-file, global, then unencrypted; stop at first success, redact secrets.
5. For encrypted XLSX use a legitimate decryptor, storing decrypted content to
   protected disk temp; avoid reading whole hundreds-of-MB workbook into RAM.
   Remove temp in `finally`.
6. Stream source rows and write output incrementally. Do not read into one
   gigantic pandas DataFrame. Limit Excel output to <=1,048,576 rows per sheet,
   including header; split automatically into parts.
7. Populate canonical complete header order from reference Header Worksheet 2025
   for both groups. The shipped starter schemas support the known fields; configure the actual template to obtain its complete order.
8. Map exact, normalized and manually approved alias headers only. Fuzzy matching
   is suggested in review reports, NOT silently accepted.
9. Handle header collisions safely: no overwrites; show review/error when two
   input columns map to one target. Appended unmatched columns retain their names.
10. Output canonical headers blue (#17365D) with white text; unmatched extras
    pink (#FFC0CB), located to right of canonical columns.
11. Keep all claims, revisions BEFORE/AFTER and cross-source repeats.
    Never auto-dedupe. Preserve original source file, sheet and row index.
12. Explicit old-format aliases, e.g. Total Bayar -> Claim Paid Amount and
    IDAdmedika -> Claims Id; derive Bulan Lapor from Tahun + Bulan only when
    well-defined, otherwise flag missing values.
13. Use appropriate data types: ID as text if needed, Excel dates with consistent
    formatting; test numeric paid amounts; don't silently change claim amount.
14. Summary workbook tabs: Overview, Per Source, Column Mapping, Unmatched,
    Warnings, Password Status, Reconciliation. Count rows and sum Claim Paid
    Amount by file/sheet/target; explain mismatch, empty IDs, errors.
15. Provide user-friendly actionable error messages for bad password, unsupported
    encryption, invalid xlsx, duplicate headers, missing schema, output limits.
16. Ship tests with **only synthetic workbooks**:
    * blue/pink headers and extra columns
    * alias and conflict handling
    * two wrong passwords before correct one (encrypted fixture)
    * wrong password with skip/report
    * read-only streaming and temp deletion on errors
    * reconciliation of row count and Claim Paid Amount
    * revision retention, source provenance
    * blank/missing columns and type-sensitive values
    * output split across sheet limit (mock threshold)
17. Benchmark memory use with large synthetic files and document behavior.
18. Do not commit real source files or any user secrets.

## Project references
- Sven-Bo/merge-excel-files-different-headers (manual alias map)
- lucas-cr-dev/excel-batch-tool (batch combine, provenance, summary)
- desikanv/Excel-Consolidator (union of all columns and UI concept)

Review licenses before reusing code; implement original code and cite inspirations.

## Acceptance criteria
- A single `python main.py` performs end-to-end compile on synthetic test files.
- Pink columns preserved, no numeric loss, row totals and financial totals match.
- No raw protected data or clear-text passwords in logs or version control.
- Memory footprint bounded; encrypted data is disk-backed and cleaned up.
