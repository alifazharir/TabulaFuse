# Mapping and transformation policy

1. Match an exact canonical spelling.
2. Match after removing a leading BOM, folding case and collapsing whitespace. Punctuation remains significant.
3. Match an explicitly approved alias whose target exists in the active group schema.
4. For a source header containing underscores or hyphens, treat these separators as spaces when comparing with canonical names. A unique target still available after exact, normalized and approved alias matches is recorded as separator. This decision applies per sheet, regardless of header order.
5. Retain everything else. Fuzzy suggestions appear in the mapping report for review.

When a source presents two candidates for one target, exact spelling takes precedence, followed by normalized and alias matches. Source order breaks ties. The default preserves remaining candidates under separate pink headers. Strict conflict policy rejects the workbook. Incoming fields named like generated provenance are retained separately.

The extras union uses identical original spelling and equal nonempty observed type sets across sheets. Uncertain or conflicting types receive distinct names, such as `Detail [2]`. Multiple occurrences within one sheet remain distinct. Missing labels receive position-based names. The Unmatched tab lists locations and counts.

Canonical fields use navy `#17365D` and white text. Additional fields use pink `#FFC0CB` and dark text. Only headers receive the classification style.

## Using sector aliases

The comments in `schemas/aliases.yaml` mark sections for finance and insurance claims, education, agriculture, and logistics. All entries share one lookup table. For identifiers, confirm the issuing authority and code system across sources before combining records. Choose the canonical fields for your dataset in its schema or template. For example, to compile a batch of agricultural workbooks, create `schemas/agriculture.yaml`:

```yaml
canonical_columns:
  - "Planted Area (ha)"
  - "Harvested Area (ha)"
```

For a batch where every included sheet belongs to this dataset, use these settings in `config.py`:

```python
GROUPS = ("agriculture",)
ROUTES = [("*", "*", "agriculture")]
TEMPLATE_FILE = None
CHECK_CLAIM_PAID_TOTAL = False
```

Run `python main.py` and open **Column Mapping**. A source column named `Luas Panen (ha)` maps to `Harvested Area (ha)` with method `alias`. A column named `Luas Tanam (ha)` maps to `Planted Area (ha)`. A column named `Luas Panen (m²)` remains a separate extra column in this example. Alias matching moves values into columns without converting their units.

## Values

- A record is a nonempty physical row after the configured header row. Physical row numbers survive in `Baris Sumber`. Repeated IDs, repeated rows, revisions, gaps in the data and hidden records are supported.
- Dates use explicitly configured parse formats. Defaults accept ISO dates and English month abbreviations on an English date locale. Ambiguous strings stay visible and produce a warning. Native Excel dates use the workbook epoch.
- String identifiers retain their original characters. Numeric IDs with a simple zero mask such as `000000` regain display padding. Leading zeros already lost upstream require a known width.
- Valid numeric year/month values produce the first day of the reporting month when `Bulan Lapor` is absent. The source component fields remain available. Invalid components produce a warning.
- Text-to-percentage conversion and null replacements require opt-in per canonical field. The configured financial comparison field is protected against these transforms.
- Numeric amounts retain the input value. If the writer cannot represent the original numeric digits, the program stores those digits as text and flags the row. Financial sign-off then requires review.
- Formulas use the saved cache. An absent cache retains formula text as a literal with a warning. Shared formula followers without an expression use a literal marker. There is no Excel calculation engine. Formula-like input strings remain inert. Excel errors are retained as visible text.
- The output is a table of values. Input visual styling, macros, comments, original formula logic and charts are outside the compilation format.
