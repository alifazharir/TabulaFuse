from dataclasses import dataclass, field
from difflib import get_close_matches

from .errors import InputFailure
from .header_units import analyze_header, conflicting_unit_case


def normalize(name):
    return analyze_header(name)[0]


@dataclass
class Column:
    position: int
    raw: str
    target: str
    method: str
    note: str = ""
    extra: bool = False
    candidate_for: str = ""
    types: set = field(default_factory=set)


def match(headers, canonical, aliases, cfg, reserved):
    by_key = {normalize(name): name for name in canonical}
    present = {normalize(str(h)) for h in headers if h is not None}
    alias_targets = {key: aliases[key] for key in present.intersection(aliases)
                     if aliases[key] in canonical and not conflicting_unit_case(key, aliases[key])}
    occupied = present | {normalize(target) for target in alias_targets.values()}

    def separator_key(name):
        return normalize(name.replace("_", " ").replace("-", " "))

    candidates = {}
    fuzzy_keys = {}
    for name in canonical:
        candidates.setdefault(separator_key(name), []).append(name)
        if cfg.FUZZY_SUGGESTIONS:
            key, units = analyze_header(name)
            fuzzy_keys.setdefault(units, []).append(key)
    columns = []
    for pos, raw in enumerate(headers, 1):
        name = str(raw) if raw is not None else ""
        key = normalize(name)
        if name in canonical:
            target, method = name, "exact"
        elif key in by_key:
            target, method = by_key[key], "normalized"
        elif key in alias_targets:
            target, method = alias_targets[key], "alias"
        else:
            target, method = name or f"Column {pos}", "unmatched"
        extra = method == "unmatched" or target in reserved
        note = "Input provenance retained separately" if target in reserved else ""
        options = candidates.get(separator_key(name), []) if "_" in name or "-" in name else []
        if method == "unmatched" and options:
            if len(options) > 1:
                note = "Ambiguous separator match"
            elif normalize(options[0]) in occupied:
                note = "Separator fallback skipped: target already matched"
            else:
                target, method, extra = options[0], "separator", options[0] in reserved
                note = "Matched by treating underscores and hyphens as spaces"
        elif method == "unmatched" and aliases.get(key) in canonical:
            note = "Alias skipped: conflicting unit symbol case"
        elif method == "unmatched" and cfg.FUZZY_SUGGESTIONS and name:
            units = analyze_header(name)[1]
            hints = get_close_matches(key, fuzzy_keys.get(units, ()), n=1, cutoff=cfg.FUZZY_CUTOFF)
            if hints:
                note = "Suggestion only: " + by_key[hints[0]]
        col = Column(pos, name, target, method, note, extra)
        if note.startswith("Separator fallback skipped"):
            col.candidate_for = options[0]
        columns.append(col)

    priority = {"exact": 0, "normalized": 1, "alias": 2, "separator": 3}
    claimed = set()
    for col in sorted((c for c in columns if not c.extra), key=lambda c: priority[c.method]):
        if col.target in claimed:
            if cfg.CONFLICT_POLICY == "error":
                raise InputFailure("Multiple headers map to one canonical field")
            col.candidate_for = col.target
            col.note = "Mapping conflict for " + col.target
            col.target, col.extra = col.raw, True
        else:
            claimed.add(col.target)
    return columns


def assign_extras(sources, canonical):
    """Only combine identical headers with identical, non-empty observed type sets."""
    used = {normalize(n) for n in canonical}
    registry = {}
    extras = []
    for source in sources:
        local = set()
        for c in source.columns:
            if not c.extra:
                continue
            key = (c.raw, frozenset(c.types))
            shareable = bool(c.raw and c.types and not c.note.startswith("Mapping conflict"))
            target = registry.get(key) if shareable else None
            if target is None or target in local:
                base = c.raw or f"Column {c.position}"
                target = base
                suffix = 1
                while normalize(target) in used:
                    suffix += 1
                    target = f"{base} [{suffix}]"
                used.add(normalize(target))
                extras.append(target)
                if shareable:
                    registry.setdefault(key, target)
            c.target = target
            local.add(target)
    return extras
