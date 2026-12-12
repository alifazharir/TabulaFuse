# Architecture

```mermaid
flowchart TD
  A[main.py input and output paths] --> B[Pipeline]
  C[Policies, schema and approved aliases] --> B
  B --> D[Discover workbooks and select sheets]
  D --> E[Open plain workbook or decrypt to disk]
  E --> F[Stream rows and index shared strings]
  F --> G[Match headers, transform and spool records]
  G --> H[Admit complete workbook]
  H --> I[Resolve group-wide extra columns]
  I --> J[Write split XLSX sheets]
  J --> K[Read saved data and compare with source]
  K --> L[Publish run directory and audit workbook]
```

Discovery walks the input tree once. Source paths are relative to that tree, so identically named files in different directories have distinct provenance. Year/month and aliases are configured independently. Each admitted source tracks its original sheet and physical row positions, including gaps.

A workbook is a transaction boundary. A corrupt later worksheet rejects the earlier sheets in that workbook. Per Source records partial observed counts where available. Password failures and unopened files have unknown source counts. The overview labels source counts as observed. The report records exclusions and unattempted files after a stop.

Row payloads are sequential private staging files. Source worksheet data is consumed once, and the staged data makes the union of extra columns available before writing. A read-only pass over the produced XLSX independently accumulates counts, exact decimal totals and a per-source digest of original row numbers and monetary values. This catches offsetting amount changes with the same grand total.

Audit money totals are decimal strings to retain all significant digits. Blank, text, boolean and error amounts are incomparable. Unknown amounts suppress the affected total. Duplicate field candidates for the amount field require review even when their values happen to agree.

Data and audit workbooks are assembled in a unique staging directory on the output volume. A final directory rename publishes the group together. Completed and explicitly partial runs have distinct directories and statuses. An output-stage exception removes the unpublished result; other runs keep their own paths.
