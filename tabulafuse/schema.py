import re
import yaml

from .errors import ConfigError
from .matching import normalize

PROVENANCE = ("Sumber File", "Sumber Sheet", "Baris Sumber")
META = ("Bulan Lapor", *PROVENANCE)


def load_schema(cfg, temp):
    from .reader import book, rows
    if (not cfg.GROUPS or len(set(cfg.GROUPS)) != len(cfg.GROUPS)
            or any(not re.fullmatch(r"[A-Za-z0-9_-]+", g) for g in cfg.GROUPS)):
        raise ConfigError("Choose unique, filesystem-safe group names.")
    if not 2 <= cfg.ROWS_PER_SHEET <= 1_048_576 or cfg.CACHE_MIB < 1 or cfg.HEADER_ROW < 1:
        raise ConfigError("Invalid row limit, header row or cache size.")
    if cfg.ON_FILE_ERROR not in {"stop", "skip"} or cfg.CONFLICT_POLICY not in {"preserve", "error"}:
        raise ConfigError("Unknown file error or mapping conflict policy.")
    if cfg.AMOUNT_FIELD in cfg.NULL_PLACEHOLDERS or cfg.AMOUNT_FIELD in (*cfg.PERCENT_FIELDS, *cfg.DATE_FIELDS, *cfg.ID_FIELDS):
        raise ConfigError("Amount field cannot have a value-changing transform.")
    root = cfg.SCHEMA_DIR
    data = yaml.safe_load((root / "aliases.yaml").read_text(encoding="utf-8")) or {}
    aliases = {}
    for key, val in data.items():
        if not isinstance(key, str) or not isinstance(val, str):
            raise ConfigError("Invalid or ambiguous alias table.")
        source = normalize(key)
        if source in aliases and aliases[source] != val:
            raise ConfigError("Invalid or ambiguous alias table.")
        aliases[source] = val
    fields = {}
    if cfg.TEMPLATE_FILE:
        with book(cfg.TEMPLATE_FILE, temp, cfg) as wb:
            for g in cfg.GROUPS:
                sheet = wb.wb[cfg.TEMPLATE_SHEETS[g]]
                with rows(wb, sheet) as stream:
                    cells = next((c for i, c in stream if i == cfg.HEADER_ROW), [])
                if not cells or [c["column"] for c in cells] != list(range(1, len(cells) + 1)):
                    raise ConfigError("Template headers must be contiguous.")
                fields[g] = [c["value"] for c in cells]
    else:
        for g in cfg.GROUPS:
            spec = yaml.safe_load((root / f"{g}.yaml").read_text(encoding="utf-8"))
            fields[g] = spec["canonical_columns"]
    for g, names in fields.items():
        if not names or any(not isinstance(n, str) or not n.strip() for n in names):
            raise ConfigError("Canonical fields must be nonempty names.")
        if len(set(map(normalize, names))) != len(names):
            raise ConfigError("Duplicate canonical header in template or schema.")
        canonical = [*META, *(n for n in names if n not in META)]
        if len(set(map(normalize, canonical))) != len(canonical):
            raise ConfigError("Ambiguous canonical names.")
        fields[g] = canonical
    return fields, aliases
