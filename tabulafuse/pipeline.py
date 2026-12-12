"""Run from main.py. Each finished run is published as a single immutable directory."""
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
import shutil
from uuid import uuid4
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException
from defusedxml.common import DefusedXmlException
from .audit import FileStatus, Source
from .discovery import discover, matches, route
from .errors import InputFailure, ConfigError
from .ingest import ingest
from .matching import assign_extras
from .passwords import candidates, opened
from .reader import book
from .schema import load_schema
from .summary import report
from .writer import write_group, verify


@dataclass(frozen=True)
class Result:
    status: str
    directory: Path


def process(path, info, cfg, options, schemas, aliases, temp, sources):
    staged = []
    skipped = []
    try:
        with opened(path, options(path.name), temp) as (plain, state):
            info.password = state
            with book(plain, temp, cfg) as reader:
                for sheet in reader.wb.worksheets:
                    if any(matches(sheet.title, p) for p in cfg.SKIP_SHEETS):
                        skipped.append(sheet.title)
                        continue
                    group = route(cfg, info.name, sheet.title)
                    if group is None:
                        raise InputFailure("Unclassified sheet; configure ROUTES or DEFAULT_GROUP")
                    if group not in schemas:
                        skipped.append(sheet.title)
                        continue
                    source = Source(info.name, sheet.title, group, temp / (uuid4().hex + ".rows"))
                    staged.append(source)
                    ingest(reader, sheet, source, schemas[group], aliases, cfg)
        for source in staged:
            source.committed = True
        info.state = "Processed" if staged else "Excluded"
        if skipped:
            info.reason = "Excluded by configuration: " + ", ".join(skipped)
    except (InputFailure, BadZipFile, ParseError, DefusedXmlException, InvalidFileException,
            KeyError, IndexError, TypeError, ValueError, EOFError, PermissionError) as exc:
        info.state = "Failed"
        info.reason = str(exc) if isinstance(exc, InputFailure) else "Unreadable workbook, invalid sheet data or file access denied"
        if info.password == "Not attempted":
            info.password = info.reason
    finally:
        sources.extend(staged)


def run(cfg):
    if any(cfg.INPUT_DIR.resolve().is_relative_to(p.resolve()) for p in (cfg.OUTPUT_DIR, cfg.TEMP_DIR, cfg.LOG_DIR)):
        raise ConfigError("Input must be outside the output, temp and log directories.")
    paths = discover(cfg)
    options = candidates(cfg.ENV_FILE)
    cfg.TEMP_DIR.mkdir(parents=True, exist_ok=True)
    cfg.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:10]
    final = cfg.OUTPUT_DIR / run_id
    stage = Path(mkdtemp(prefix=".incomplete-", dir=cfg.OUTPUT_DIR))
    try:
        with TemporaryDirectory(dir=cfg.TEMP_DIR, prefix="run-") as tmp:
            temp = Path(tmp)
            fields, aliases = load_schema(cfg, temp)
            files = [FileStatus(p.relative_to(cfg.INPUT_DIR).as_posix()) for p in paths]
            sources = []
            for path, info in zip(paths, files):
                process(path, info, cfg, options, fields, aliases, temp, sources)
                if info.state == "Failed" and cfg.ON_FILE_ERROR == "stop":
                    break
            extras = {}
            for group, canonical in fields.items():
                subset = [s for s in sources if s.committed and s.group == group]
                if subset:
                    extras[group] = assign_extras(subset, canonical)
                    target = stage / f"Compiled_{group}.xlsx"
                    write_group(target, subset, canonical, extras[group], cfg, temp)
                    verify(target, subset, cfg, temp)
            if any(f.state in {"Failed", "Not attempted"} for f in files):
                status = "INCOMPLETE"
            elif not any(s.after.count for s in sources):
                status = "NO DATA"
            elif any(s.result(cfg.CHECK_CLAIM_PAID_TOTAL) not in {"MATCH", "ROWS ONLY"} for s in sources):
                status = "REVIEW REQUIRED"
            else:
                status = "RECONCILED" if cfg.CHECK_CLAIM_PAID_TOTAL else "ROWS VERIFIED"
            report(stage / "Compilation_Summary.xlsx", status, files, sources, fields, extras, cfg, temp)
        os.rename(stage, final)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    if cfg.LOG_ENABLED:
        cfg.LOG_DIR.mkdir(parents=True, exist_ok=True)
        (cfg.LOG_DIR / f"{run_id}.log").write_text(f"{status}\nWorkbooks: {len(paths)}\n", encoding="utf-8")
    return Result(status, final)


def main(cfg):
    try:
        result = run(cfg)
    except (OSError, ValueError, KeyError, InputFailure) as exc:
        detail = str(exc) if isinstance(exc, (InputFailure, ConfigError)) else type(exc).__name__
        print(f"Run failed ({detail}). Check paths, schema, output limits and available disk space.")
        return 1
    print(f"{result.status} | {result.directory}")
    return 0 if result.status in {"RECONCILED", "ROWS VERIFIED"} else 2
