import os
from pathlib import Path
import shutil
import subprocess
import sys

from examples.make_demo import generate
from conftest import read_table


def test_main_only_entrypoint(tmp_path):
    root = Path(__file__).resolve().parents[1]
    for filename in ("main.py", "config.py"):
        shutil.copy(root / filename, tmp_path / filename)
    shutil.copytree(root / "schemas", tmp_path / "schemas")
    generate(tmp_path / "data/input")
    env = {**os.environ, "PYTHONPATH": str(root), "TABULAFUSE_PASSWORDS_JSON": "[]",
           "TABULAFUSE_FILE_PASSWORDS_JSON": "{}"}
    result = subprocess.run([sys.executable, "main.py"], cwd=tmp_path, env=env,
                            capture_output=True, text=True, check=True)
    assert "RECONCILED" in result.stdout
    folder, = (tmp_path / "data/output").iterdir()
    rows = read_table(folder / "Compilation_Summary.xlsx", "Overview")
    values = {r["Metric"]: r["Value"] for r in rows}
    assert values["Output records verified"] == values["Source records observed"] == 16
    assert values["Source amount (observed)"] == values["Output amount (verified)"] == "90.00"
    assert len(list(folder.glob("Compiled_*.xlsx"))) == 2
