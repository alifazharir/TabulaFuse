# Changelog

## 0.2.2

### Unit symbols and header matching

- Label text can differ in case. Recognized unit symbols keep their capitalization, including in compound units. This distinguishes `mW` from `MW`, `Pa` from `pA`, and `MB` from `mB`. Letters inside a word such as `HAMWAR` remain ordinary text.
- A trailing unit can follow a space or appear in parentheses or square brackets. Spaces before the opening bracket and just inside either end are optional. For example, `Daya mW`, `Daya(mW)`, `Daya ( mW )` and `Daya[ mW ]` match one template column without an alias.
- The separator fallback can match `Daya_mW` or `Daya-mW` to `Daya(mW)` when that template field is available. Aliases, separator matches, extra columns and fuzzy suggestions respect unit case. [Examples and symbol coverage](README.md#case-sensitive-unit-symbols)

## 0.1.0

### Agrocomplex, engineering and healthcare aliases

Added 57 Indonesian and English header aliases for 19 fields in aquaculture, dairy cattle, forestry, machinery, electrical power, clinical vital signs and anthropometry. The entries specify units and, for milk production, litres per cow per day. Users can add or remove aliases in `schemas/aliases.yaml`. [Measurement definitions and sources](docs/mapping-policy.md#measurement-references)

### Broader alias coverage across sectors

Added 28 Indonesian and English source-header aliases for education, agriculture and logistics. Sector comments in `schemas/aliases.yaml` group these entries alongside finance and insurance claims. Examples include school and course codes, planting and harvest dates, areas in hectares, and gross and net weights in kilograms. Each alias applies when its canonical field is present in the active schema or template.

### English configuration update

The GitHub version now uses English names for four Python settings in `main.py`. The configuration comment and the examples in the Wiki were also translated. The new names are:

| Previous setting | English setting |
| --- | --- |
| `is_pemetaan_kolom_added` | `is_column_mapping_added` |
| `is_keterisian_kolom_added` | `is_column_completeness_added` |
| `is_perbandingan_kandidat_added` | `is_candidate_comparison_added` |
| `is_perbandingan_antar_run_added` | `is_run_comparison_added` |

### English audit worksheet names and bilingual header aliases

| Previous worksheet | Current worksheet |
| --- | --- |
| Pemetaan Kolom | Column Mapping |
| Keterisian Kolom | Column Completeness |
| Perbandingan Kandidat | Candidate Comparison |
| Perbandingan Antar-Run | Run Comparison |

Existing Indonesian aliases are retained alongside English header variants. Paid, billed and approved claim amounts map to separate fields.
