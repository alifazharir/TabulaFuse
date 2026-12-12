# Privacy and encryption

Run against a user-private input directory and place temp, output and logs on storage suitable for the sensitivity of the inputs. Shared-string indexes, decrypted packages, row staging, output XML and audit provenance may contain private information. The output workbooks are ordinary unencrypted XLSX files.

Copy `.env.example` to `.env` and set these JSON values locally.

```dotenv
TABULAFUSE_PASSWORDS_JSON=["demo-global"]
TABULAFUSE_FILE_PASSWORDS_JSON={"demo.xlsx":["demo-file"]}
```

File-specific entries use the exact basename. Process environment variables override the corresponding dotenv settings. Values are parsed without variable interpolation. Empty candidate lists are valid. Error messages and reports contain fixed diagnostics, open status and processing state. Runtime aggregate logs contain a status and a file count.

Plain XLSX/XLSM containers include workbooks with worksheet editing protection. Password-based Office Agile AES-CBC OOXML containers are supported. The password verifier comes from msoffcrypto-tool. Package data travels through a disk-backed ciphertext stream and 4 KiB decryption segments with HMAC verification before ingestion. Standard, Extensible, certificate-only and legacy binary workbook encryption are outside this implementation.

Each run uses temporary directories, with cleanup on normal completion and handled exceptions. Windows ACLs should restrict the configured parent directories. Interrupted power or process termination can leave stale artifacts. Remove a stale run directory only after verifying its owner process has stopped. File unlinking does not guarantee forensic erasure on SSDs or backups.

Input, output, temp, logs, Excel files, database files, archives, keys and local dotenv settings are ignored by Git. Review the actual staged files before publication. Keep patient data, account details, private templates and real credentials out of issues, commits, examples and test fixtures. All samples in this project are generated locally from synthetic constants.
