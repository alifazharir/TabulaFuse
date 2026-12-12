# Mapping and transformation policy

1. Match an exact canonical spelling.
2. Match after removing a leading BOM, folding label case and collapsing whitespace. Recognized unit symbols retain their case. Punctuation remains significant.
3. Match an explicitly approved alias whose target exists in the active group schema and has compatible unit capitalization.
4. For a source header containing underscores or hyphens, treat these separators as spaces when comparing with canonical names. A unique target still available after exact, normalized and approved alias matches is recorded as separator. This decision applies per sheet, regardless of header order.
5. Retain everything else. Fuzzy suggestions with the same ordered unit symbols appear in the mapping report for review.

When a source presents two candidates for one target, exact spelling takes precedence, followed by normalized and alias matches. Source order breaks ties. The default preserves remaining candidates under separate pink headers. Strict conflict policy rejects the workbook. Incoming fields named like generated provenance are retained separately.

The extras union uses identical original spelling and equal nonempty observed type sets across sheets. Uncertain or conflicting types receive distinct names, such as `Detail [2]`. Multiple occurrences within one sheet remain distinct. Missing labels receive position-based names. The Unmatched tab lists locations and counts.

Canonical fields use navy `#17365D` and white text. Additional fields use pink `#FFC0CB` and dark text. Only headers receive the classification style.

## Using sector aliases

The comments in `schemas/aliases.yaml` group the entries by sector. All entries share one lookup table. For identifiers, confirm the issuing authority and code system across sources before combining records. Choose the canonical fields for your dataset in its schema or template. For example, to compile a batch of agricultural workbooks, create `schemas/agriculture.yaml`:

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

### Measurement references

The bundled spellings are curated from the concepts and units below. Before adding an alias, check what each row measures and how its unit, time period, site and method are recorded. TabulaFuse compares the header text and preserves the cell value. It preserves case in recognized unit symbols, so a template can contain both `Power (mW)` and `Power (MW)`. [Unit matching rules and examples](../README.md#case-sensitive-unit-symbols)

| Area | What the headers distinguish | References |
| --- | --- | --- |
| Aquaculture | Water temperature in °C, turbidity in NTU and dissolved oxygen in mg/L. Oxygen saturation has a separate percentage scale. | [Manokwari fish pond measurements](https://ejournal.pnc.ac.id/index.php/jppl/article/download/1477/431/) · [USGS field measurements](https://pubs.usgs.gov/wri/wri024030/text/table02.htm) |
| Dairy cattle | Milk volume per cow per day and months between successive calvings. Per-milking volume and lactation totals have different time bases. | [Daily milk production in Lembang](https://jurnal.unpad.ac.id/jsdh/article/view/48548) · [Calving intervals in Kotabumi, Table 2](https://jurnal.umko.ac.id/index.php/agrimals/article/download/614/310#page=6) |
| Forestry | Total tree height in metres. Forestry inventories also record commercial height or height to the first branch. | [FAO field forms](https://www.fao.org/4/ae578e/AE578E05.htm) · [Indonesian tree measurement guide](https://jdih.menlhk.go.id/kiosk/files/P.33%20%289%29.pdf#page=76) |
| Machinery | Rotational speed in rpm, torque in N·m, and separate air and process temperatures in kelvin. The bracketed English headers follow the AI4I data dictionary. | [UCI AI4I variables](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) |
| Electrical power | Active power in kW, reactive power in kvar and apparent power in kVA. Preserve phase or meter qualifiers when present. | [Schneider Electric meter guide](https://productinfo.se.com/pm1130h_pm1140h_em6438h/pm1130h_pm1140h_em6438h-user-manual/English/BM_PM1130H_PM1140H_EM6438H_0000149806.ditamap.xml/%24/C_Measurements_RealReactiveApparentPower-PQS_0000034202) · [Indonesian electricity glossary](https://jdih.esdm.go.id/common/dokumen-external/permen-esdm-04-2009.pdf#page=45) |
| Healthcare | Systolic and diastolic pressures have distinct fields. Heart and respiratory rates count different events per minute. BMI in kg/m² is a separate quantity from a BMI percentile or z-score. Preserve measurement site and method when recorded. | [FHIR vital signs](https://hl7.org/fhir/R4/observation-vitalsigns.html) · [HL7 blood pressure example](https://github.com/HL7/US-Core/blob/e69164b1049b993a50e5d0285e100842ee3c951f/input/examples-yaml/blood-pressure.yml) · [SATUSEHAT anthropometry](https://satusehat.kemkes.go.id/platform/docs/id/interoperability/gizi/) |

## Values

- A record is a nonempty physical row after the configured header row. Physical row numbers survive in `Baris Sumber`. Repeated IDs, repeated rows, revisions, gaps in the data and hidden records are supported.
- Dates use explicitly configured parse formats. Defaults accept ISO dates and English month abbreviations on an English date locale. Ambiguous strings stay visible and produce a warning. Native Excel dates use the workbook epoch.
- String identifiers retain their original characters. Numeric IDs with a simple zero mask such as `000000` regain display padding. Leading zeros already lost upstream require a known width.
- Valid numeric year/month values produce the first day of the reporting month when `Bulan Lapor` is absent. The source component fields remain available. Invalid components produce a warning.
- Text-to-percentage conversion and null replacements require opt-in per canonical field. The configured financial comparison field is protected against these transforms.
- Numeric amounts retain the input value. If the writer cannot represent the original numeric digits, the program stores those digits as text and flags the row. Financial sign-off then requires review.
- Formulas use the saved cache. An absent cache retains formula text as a literal with a warning. Shared formula followers without an expression use a literal marker. There is no Excel calculation engine. Formula-like input strings remain inert. Excel errors are retained as visible text.
- The output is a table of values. Input visual styling, macros, comments, original formula logic and charts are outside the compilation format.
