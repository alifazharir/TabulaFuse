"""Set your source and destination folders here, then run python main.py."""
from types import SimpleNamespace
import config
from tabulafuse.pipeline import main

INPUT_DIR = config.ROOT / "data/input"
OUTPUT_DIR = config.ROOT / "data/output"


def settings():
    policies = {k: v for k, v in vars(config).items() if k.isupper()}
    return SimpleNamespace(**policies, INPUT_DIR=INPUT_DIR, OUTPUT_DIR=OUTPUT_DIR)


if __name__ == "__main__":
    raise SystemExit(main(settings()))
