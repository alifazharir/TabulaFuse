# TabulaFuse

TabulaFuse is a local-first, auditable, memory-efficient Python tool for consolidating heterogeneous Excel workbooks through configurable schema matching, source tracking, visual column classification, and automated reconciliation.

One run produces a workbook per selected group and an audit workbook that compares source records with the saved output. The included profiles model health-claims fields. Other domains can supply their own YAML schemas, template sheets, group names and routing rules.

**New to TabulaFuse?** Follow the demo, configure your folders, choose reports and verify your results in the [TabulaFuse Wiki](https://github.com/alifazharir/TabulaFuse/wiki/Home).

## Windows quick start

Use Python 3.11 or newer. The source checkout runs locally without Microsoft Excel or a service account.

```powershell
cd "D:\Documents\Project Github\TabulaFuse"
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python examples/make_demo.py
python main.py
```

The demo generator creates two synthetic files in `data/input` and refuses to replace an existing sample. For a production run, set `INPUT_DIR` in `main.py` to a folder containing only the intended sources. Set `OUTPUT_DIR` there as well. If PowerShell activation is restricted, invoke `.\.venv\Scripts\python.exe main.py` directly.

## Configure a run

| Location | Settings |
| --- | --- |
| `main.py` | Input and output paths, application entrypoint |
| `config.py` | Groups, ordered file/sheet globs, skipped sheets, header row, template, colors, date formats, amount checks, conflict policy, logging, temp path, cache budget and sheet size |
| `schemas/<group>.yaml` | Ordered canonical business fields |
| `schemas/aliases.yaml` | Editable Indonesian and English header aliases, grouped by sector. Examples cover claims, education, crops, dairy cattle, aquaculture, forestry, logistics, engineering and healthcare. [Use sector aliases with a custom schema](docs/mapping-policy.md#using-sector-aliases). |
| `.env` | Optional password candidates |

Routing evaluates the relative input path and worksheet title together, in rule order. Write a specific rule for mixed workbooks or filenames without a group indicator. A group omitted from `GROUPS` is excluded. An unclassified sheet fails its workbook. The default rules look for `Primary` or `Secondary` in the sheet name first, then in the file path. Customize `ROUTES` for your own naming convention. Hidden rows and worksheets participate unless the sheet is excluded.

For a reference workbook, set `TEMPLATE_FILE` and the exact group-to-sheet names in `TEMPLATE_SHEETS`. Template headers must occupy a contiguous configured header row. Four provenance/reporting fields appear first, followed by the remaining template fields in order. The historical 2025 template was unavailable during the build. The bundled YAML profiles describe the fields identified in the scaffold and supplied mapping, and can be used immediately.

## Header matching priority

Within each sheet, exact canonical headers take priority, followed by normalized matches (label case and whitespace), approved aliases, and finally separator matches. A source header containing underscores or hyphens can use the separator fallback when treating those characters as spaces identifies one available canonical field. The mapping report records this method as `separator`.

For example, `Provider-Name` can populate `Provider Name`. If a sheet contains both `Claim_Paid_Amount` and `CLAIM PAID AMOUNT`, the uppercase header wins as a `normalized` match regardless of column order. The underscore column stays separate with a pink header. If only `Claim_Paid_Amount` is present, it populates `Claim Paid Amount` through the separator fallback.

### Case-sensitive unit symbols

In version 0.2.2, letter case can change in the column label while a recognized unit keeps its capitalization. A template may contain both `Power (mW)` and `Power (MW)`. Each receives its own values.

A recognized unit at the end of a header can follow a space or appear in parentheses or square brackets. `Daya mW`, `Daya(mW)` and `Daya[ mW ]` match the same template column without an alias, whichever spelling the template uses. `Daya MW` maps to a separate megawatt column. Compound units follow the same rule: `Rate MiB/s` matches `Rate[MiB/s]`. Use one template column per unit. A bare unit needs a separating space: `DayamW` stays a single word. Ordinary qualifiers such as `Status draft` and `Status(draft)` remain distinct.

| Source header | Template header | Result |
| --- | --- | --- |
| `POWER (mW)` | `Power (mW)` | Normalized match |
| `POWER (mW)` | `Power (MW)` | Separate extra column |
| `Reading_Pa` | `Reading Pa` | Separator match |
| `Reading_pA` | `Reading Pa` | Separate extra column |
| `Payload [mB]` | `Payload [MB]` | Separate extra column |
| `hamwar` | `HAMWAR` | Normalized match |

The detector reads whole tokens, including symbols in parentheses, square brackets and compound expressions such as `mg/L`, `N·m` and `m/s²`. An underscore or hyphen can separate the label from a unit. Letters embedded in a word such as `HAMWAR` are ordinary text. In a label such as `As Of Date`, `as` is a word. At the end of a header, `Duration as` uses the SI spelling for attoseconds and matches `Duration (as)`.

| Family | Examples of spellings kept distinct |
| --- | --- |
| Power, voltage and current | `mW` / `MW`, `mV` / `MV`, `mA` / `MA` |
| Pressure, frequency and conductance | `Pa` / `pA`, `mHz` / `MHz`, `ms` / `mS` |
| Mass, volume and concentration | `mg` / `Mg`, `mL` / `ML`, `mg/L` / `Mg/L` |
| Data size and rate | `MB` / `mB` / `Mb`, `MiB/s` / `Mib/s` |
| Energy and charge | `mWh` / `MWh`, `mAh` / `MAh` |

The catalog combines SI prefixes with unit symbols, binary prefixes with data units, and common workbook spellings such as `rpm`, `mmHg`, `NTU` and `kWh`. The micro sign `µ` and Greek small mu `μ` compare alike, as do the typographic forms `Ω` / `Ω` and `K` / `K`. Unlisted abbreviations follow ordinary label matching. [Symbol catalog](tabulafuse/header_units.py) · [NIST SI writing guide](https://www.nist.gov/pml/owm/writing-si-metric-system-units) · [SI prefixes](https://www.nist.gov/pml/owm/metric-si-prefixes) · [IEC binary prefixes](https://webstore.iec.ch/en/publication/87379)

Alias lookup and the separator fallback use the same unit-case rule. If an alias changes the capitalization of a shared unit symbol, **Column Mapping** records the source as an extra unless another valid match exists. Fuzzy suggestions require the same sequence of recognized symbols. Matching preserves the original cell values.

## Summary switches in main.py

Each `is_*_added` boolean independently includes its worksheet. Nine default to True. Run Comparison defaults to False. With all switches False the run produces compiled data without a summary workbook. Reconciliation still runs.

Column Completeness counts saved values, including zero. Candidate Comparison compares selected and competing staged values and includes up to five differing or candidate-only source rows per pair. When enabled, Run Comparison compares header sets by group and sheet and relative input filenames with the previous run containing comparison.json in the output folder. Its first run creates a baseline. Set compare_file_hashes in main.py on both runs to identify identical files even after renaming.

## Read the output

Each invocation creates a new run directory under `OUTPUT_DIR`. Paths are printed at completion.

| File | Contents |
| --- | --- |
| `Compiled_primary.xlsx`, `Compiled_secondary.xlsx` | Rows for each observed selected group. Navy headers identify metadata and canonical fields, pink headers identify additional source fields. |
| `Compilation_Summary.xlsx` | Nine default sheets covering run totals, source records, mappings, extra fields, warnings, opening status, reconciliation, column completeness and competing candidates. Enable Run Comparison for the tenth sheet. |
| `data/logs/<run>.log` | Aggregate status and workbook count when enabled. |

In the default demo, the two input workbooks each contain two sheets with four rows apiece. The compiled result contains 8 rows per group, 16 overall, and a total paid amount of 90. Repeated IDs and BEFORE/AFTER rows survive. `Total Bayar` and `Claim Paid Amount` share the canonical amount column. `Legacy note` and `New note` remain available on the right.

`RECONCILED` covers selected sources whose row counts, comparable amounts and per-source sequence checks agree. `ROWS VERIFIED` indicates that amount checking was disabled. `REVIEW REQUIRED`, `INCOMPLETE` and `NO DATA` produce exit code 2. A configuration or output failure uses exit code 1. Warnings can accompany a reconciled run, including date parsing or intentionally preserved input values. Scope exclusions appear in the audit.

## Passwords and privacy

Copy `.env.example` to `.env`. Store candidate lists as JSON in the two documented variables. The reader checks for a plain ZIP workbook first. For supported encrypted packages it tries distinct file-specific candidates, then global candidates, stopping after successful verification. Decrypted data, row staging and shared strings live on local disk for the duration of the run. [Privacy and encryption](docs/security.md)

## Development

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
python examples/benchmark.py --per-sheet 25000
```

The benchmark generates its own inputs and measures the full engine including output readback. See [architecture](docs/architecture.md), [mapping and transformations](docs/mapping-policy.md), [performance](docs/performance.md), [troubleshooting](docs/troubleshooting.md) and [contributing](CONTRIBUTING.md).

## Design references

- Approved alias-table design draws on the `mapping_table` example. The upstream root contained no license file at review. [Sven-Bo / merge-excel-files-different-headers](https://github.com/Sven-Bo/merge-excel-files-different-headers)
- Batch discovery, source attribution, summary reporting and CLI tests informed the audit design. The upstream repository distributes its implementation under MIT. [lucas-cr-dev / excel-batch-tool](https://github.com/lucas-cr-dev/excel-batch-tool)
- Union-of-columns handling and schema warnings informed retention of additional fields. The upstream root contained no license file at review. [desikanv / Excel-Consolidator](https://github.com/desikanv/Excel-Consolidator)

TabulaFuse contains an original implementation. [MIT license](LICENSE)
