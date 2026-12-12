from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from hashlib import sha256
from pathlib import Path


@dataclass
class Totals:
    count: int = 0
    amount: Decimal = Decimal(0)
    unknown: int = 0
    fingerprint: object = field(default_factory=sha256, repr=False)

    def add(self, row, amount, check):
        self.count += 1
        token = ""
        if check:
            if isinstance(amount, (Decimal, float, int)) and not isinstance(amount, bool):
                number = Decimal(str(amount))
                with localcontext() as ctx:
                    ctx.prec = 700  # Excel numeric exponent range plus row count
                    self.amount += number
                    token = str(number.normalize()) if number else "0"
            else:
                self.unknown += 1
                token = "?"
        self.fingerprint.update(f"{row}|{token}\n".encode("ascii"))


@dataclass
class Source:
    file: str
    sheet: str
    group: str
    spool: Path
    columns: list = field(default_factory=list)
    before: Totals = field(default_factory=Totals)
    after: Totals = field(default_factory=Totals)
    warnings: dict = field(default_factory=dict)
    filled: dict = field(default_factory=dict)
    comparisons: dict = field(default_factory=dict)
    committed: bool = False
    ambiguous_amount: bool = False

    def warn(self, reason, row, column=""):
        key = (reason, column)
        if key not in self.warnings:
            self.warnings[key] = [0, row]
        self.warnings[key][0] += 1

    def result(self, check):
        if not self.committed:
            return "FILE FAILED"
        a, b = self.before, self.after
        if a.count != b.count or a.fingerprint.digest() != b.fingerprint.digest():
            return "MISMATCH"
        if check and (a.unknown or b.unknown or self.ambiguous_amount):
            return "INCOMPARABLE"
        if check and a.amount != b.amount:
            return "MISMATCH"
        return "MATCH" if check else "ROWS ONLY"


@dataclass
class FileStatus:
    name: str
    password: str = "Not attempted"
    state: str = "Not attempted"
    reason: str = ""
