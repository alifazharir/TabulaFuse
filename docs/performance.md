# Performance

The Windows x64 benchmark on CPython 3.13.15 reconciled 100,000 synthetic records in **184.42 seconds** with a **49.16 MiB peak process working set**. It measures source staging, writing both groups, reading back saved amounts and row numbers, and generating the summary. Fixture generation is outside the measured interval.

Run `python examples/benchmark.py --per-sheet 25000` after installing the development dependencies. Two plain XLSX files contain four worksheets in total, with seven source columns per sheet. The child process samples its own RSS every 50 milliseconds and includes the OS peak counter where available. Historical claims data, encrypted workbooks and production-scale style tables were outside this measurement.

## Resource model

Worksheet XML is consumed one physical row at a time. Completed XML nodes are detached. Shared strings use a disk-based SQLite index, a configurable page cache and 64 cached lookups. Each source is opened once for ingestion. Rows are staged until all output fields are known. Openpyxl write-only sheets and a separate readback pass implement output and reconciliation.

RAM also covers the interpreter, styles, workbook metadata, OLE sector tables, mappings and aggregated warnings. CACHE_MIB applies to SQLite. Disk usage includes row staging, shared strings, decrypted packages, temporary worksheet XML and final ZIP archives. Size the temporary and output volumes for expanded spreadsheet data.

Data sheets split at ROWS_PER_SHEET including their header, with a hard limit of 1,048,576. Audit sheets also split at the Excel limit. Groups exceeding 16,384 columns require a narrower schema or different routing. See mapping-policy.md for formula caches, dates and Excel numeric precision.
