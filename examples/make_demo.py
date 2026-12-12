"""Generate two synthetic workbooks; refuse to replace existing workbooks."""
import argparse
from pathlib import Path
from openpyxl import Workbook


def generate(folder, count=4):
    folder.mkdir(parents=True, exist_ok=True)
    for legacy in (True, False):
        path = folder / ("demo_old.xlsx" if legacy else "demo_new.xlsx")
        if path.exists():
            raise FileExistsError(path)
        wb = Workbook(write_only=True)
        for group in ("Primary", "Secondary"):
            sheet = wb.create_sheet(group)
            sheet.append(["IDAdmedika" if legacy else "Claims Id", "Total Bayar" if legacy else "Claim Paid Amount",
                          "Tgl Bayar" if legacy else "Payment Date", "Revision", "Tahun", "Bulan",
                          "Legacy note" if legacy else "New note"])
            for i in range(count):
                sheet.append([f"{i // 2:06d}", (i % 100 + 1) * 2.25, "04-Jan-2022",
                              "AFTER" if i % 2 else "BEFORE", 2022, 1, "Synthetic"])
        wb.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("data/input"))
    parser.add_argument("--rows", type=int, default=4, help="Records per workbook per group")
    args = parser.parse_args()
    generate(args.folder, args.rows)
