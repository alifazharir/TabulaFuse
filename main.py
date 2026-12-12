"""Set your source and destination folders here, then run python main.py."""
from types import SimpleNamespace
import config
from tabulafuse.pipeline import main

INPUT_DIR = config.ROOT / "data/input"
OUTPUT_DIR = config.ROOT / "data/output"


# Compilation Summary Settings
is_overview_added = True
is_per_source_added = True
is_column_mapping_added = True
is_unmatched_added = True
is_warnings_added = True
is_password_status_added = True
is_reconciliation_added = True
is_column_completeness_added = True
is_candidate_comparison_added = True
is_run_comparison_added = False

# Hash input files to detect identical content under different names.
compare_file_hashes = False


def settings():
    policies = {k: v for k, v in vars(config).items() if k.isupper()}
    sheets = {
        "Overview": is_overview_added,
        "Per Source": is_per_source_added,
        "Pemetaan Kolom": is_column_mapping_added,
        "Unmatched": is_unmatched_added,
        "Warnings": is_warnings_added,
        "Password Status": is_password_status_added,
        "Reconciliation": is_reconciliation_added,
        "Keterisian Kolom": is_column_completeness_added,
        "Perbandingan Kandidat": is_candidate_comparison_added,
        "Perbandingan Antar-Run": is_run_comparison_added,
    }
    return SimpleNamespace(**policies, SUMMARY_SHEETS=sheets, HASH_INPUTS=compare_file_hashes, INPUT_DIR=INPUT_DIR, OUTPUT_DIR=OUTPUT_DIR)


if __name__ == "__main__":
    raise SystemExit(main(settings()))
