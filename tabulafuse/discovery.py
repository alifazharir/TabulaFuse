from fnmatch import fnmatchcase


def matches(value, pattern):
    return fnmatchcase(value.casefold(), pattern.casefold())


def discover(cfg):
    if not cfg.INPUT_DIR.is_dir():
        raise ValueError("Input directory is missing.")
    excluded = [p.resolve() for p in (cfg.OUTPUT_DIR, cfg.TEMP_DIR, cfg.LOG_DIR)]
    template = cfg.TEMPLATE_FILE and cfg.TEMPLATE_FILE.resolve()
    return sorted((p for p in cfg.INPUT_DIR.rglob("*") if p.is_file()
                   and not p.name.startswith("~$") and p.suffix.lower() in {".xlsx", ".xlsm", ".xlsb", ".xls"}
                   and p.resolve() != template and not any(p.resolve().is_relative_to(d) for d in excluded)),
                  key=lambda p: p.as_posix().casefold())


def route(cfg, filename, sheet):
    for file_pattern, sheet_pattern, group in cfg.ROUTES:
        if matches(filename, file_pattern) and matches(sheet, sheet_pattern):
            return group
    return cfg.DEFAULT_GROUP
