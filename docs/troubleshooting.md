# Troubleshooting

| Symptom | Action |
| --- | --- |
| NO DATA | Check `INPUT_DIR` in main.py, configured groups, skipped sheet titles and the configured header row. Generate the demo for a known baseline. |
| Unclassified sheet | Inspect workbook and sheet names locally. Add an ordered route in config.py or select a known default group. |
| Password candidates exhausted | Check the exact basename and JSON list syntax. Verify that the correct candidate is available. |
| Unsupported encryption or workbook format | Use the source application to save an authorized OOXML copy in a supported format. Keep that copy private. |
| Corrupt workbook | Verify the source opens in Excel and download or export it again. Partial workbooks are rejected as a unit. |
| Missing template sheet or duplicate canonical header | Check template path, exact sheet titles and header row. Remove ambiguity in the template labels. |
| INCOMPARABLE | Inspect missing or nonnumeric amounts, numeric precision warnings and competing headers in Column Mapping. Only approve an alias after checking its business meaning. |
| MISMATCH | Inspect before/after counts, provenance and amounts in Reconciliation. Retain the run for investigation. |
| Formula without cache | Recalculate and save the source with an application that writes formula caches, then compile again. |
| Output failure | Check free disk space, folder permissions, worksheet column count, and locks on target paths. |
| RAM pressure | Lower CACHE_MIB, divide inputs into suitable groups and examine style metadata or exceptionally wide sheets. See performance.md. |

When reporting an issue, provide a synthetic reproducer, Python version and sanitized status text. The Warnings table aggregates by source, field and reason, recording the first physical row and the number of occurrences.
