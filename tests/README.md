# Automated checks

Run `python -m pytest -q` from the checkout. Fixtures are synthetic. Tests create plain OOXML, password-encrypted Office documents, corrupt containers, sparse sheets, stored shared strings and tampered outputs in temporary directories. The memory benchmark is a separate reproducible command documented in the root README.
