# Synthetic demonstration

Run `python examples/make_demo.py` from the repository root. It creates `data/input/demo_old.xlsx` and `data/input/demo_new.xlsx`. Both have Primary and Secondary sheets. Each sheet has four rows with synthetic IDs, revision markers, amounts and date values. Use an empty demo folder to avoid mixing synthetic and business data.

Run `python main.py`. Open the printed output directory and compare the group workbooks with Compilation_Summary.xlsx. The demo expects 16 records, 90 total paid and 4 source sheets. Repeated runs generate separate output directories. The generator accepts an explicit destination and `--rows N` per sheet.
