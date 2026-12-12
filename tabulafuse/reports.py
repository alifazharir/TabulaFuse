"""Optional summary sheets. Store only counts, bounded examples and header metadata."""
import hashlib
import json
from collections import defaultdict

from .schema import PROVENANCE


def coverage(sources, fields):
    for s in sources:
        if not s.committed:
            continue
        mapped = {c.target: c for c in s.columns}
        for name in dict.fromkeys([*fields[s.group], *mapped]):
            col = mapped.get(name)
            n = s.filled.get(name, 0)
            total = s.after.count
            method = col.method if col else None
            if not col and (name in PROVENANCE or name == "Bulan Lapor" and n):
                method = "generated"
            if not method:
                state = "Header absent"
            elif not total:
                state = "No records"
            else:
                state = "Empty" if not n else "Complete" if n == total else "Partial"
            yield (s.file, s.sheet, s.group, name, col.raw if col else None, method,
                   total, n, total - n, round(100*n/total, 2) if total else None, state)


def candidates(sources):
    for s in sources:
        if not s.committed:
            continue
        for (a, b), (counts, samples) in s.comparisons.items():
            winner, other = s.columns[a-1], s.columns[b-1]
            prefix = (s.file, s.sheet, winner.target, winner.raw, other.raw)
            yield (*prefix, *counts, None, None, None)
            for row, left, right in samples:
                yield (*prefix, *([None]*5), row, left, right)


def changes(stage, sources, files, cfg, status):
    headers = defaultdict(set)
    for s in sources:
        if s.committed:
            for c in s.columns:
                headers[s.group, s.sheet, c.target].add(c.raw)
    hashes = {}
    for f in files:
        digest = None
        if cfg.HASH_INPUTS and f.state == "Processed":
            with (cfg.INPUT_DIR / f.name).open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        hashes[f.name] = digest
    current = {"status": status, "files": hashes,
               "headers": [[*key, sorted(values)] for key, values in sorted(headers.items())]}
    manifest = "comparison.json"
    previous = sorted(p for p in cfg.OUTPUT_DIR.glob("*/" + manifest)
                      if not p.parent.name.startswith("."))
    (stage / manifest).write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")
    if not previous:
        yield "Run", None, None, None, None, status, "First baseline"
        return
    last = previous[-1]
    old = json.loads(last.read_text(encoding="utf-8"))
    yield "Run", None, None, None, last.parent.name, status, "Previous run status: " + old["status"]
    before = {(g,s,t): set(names) for g,s,t,names in old["headers"]}
    for key in sorted(before.keys() | headers.keys()):
        a, b = before.get(key, set()), headers.get(key, set())
        if a != b:
            yield "Header", *key, ", ".join(sorted(a)), ", ".join(sorted(b)), "Changed" if a and b else "Added" if b else "Removed"
    prior = old["files"]
    for name, digest in hashes.items():
        if name in prior:
            state = "Hash unavailable" if not digest or not prior[name] else "Identical" if digest == prior[name] else "Content changed"
            yield "File", None, None, None, name, name, state
        else:
            yield "File", None, None, None, None, name, "Added"
        if digest:
            for other, old_digest in prior.items():
                if digest == old_digest and name != other:
                    yield "File", None, None, None, other, name, "Identical content, different name"
    for name in sorted(prior.keys() - hashes.keys()):
        yield "File", None, None, None, name, None, "Removed"
