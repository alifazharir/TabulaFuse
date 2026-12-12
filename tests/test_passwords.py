import json
import olefile
import pytest
from openpyxl import load_workbook
from msoffcrypto.format.ooxml import OOXMLFile
from tabulafuse.errors import ConfigError
from tabulafuse.passwords import candidates, opened
from tabulafuse.pipeline import run
from conftest import audit, workbook

GOOD = "synthetic-unit-fixture"


@pytest.fixture
def encrypted(cfg, tmp_path):
    clear = workbook(tmp_path / "clear.xlsx", ["Total Bayar"], [[42]])
    path = cfg.INPUT_DIR / "protected.xlsx"
    with clear.open("rb") as src, path.open("wb") as out:
        OOXMLFile(src).encrypt(GOOD, out)
    return path


def test_password_order_and_real_decryption(cfg, encrypted, monkeypatch, capsys):
    cfg.ENV_FILE.write_text("TABULAFUSE_FILE_PASSWORDS_JSON=" + json.dumps({encrypted.name: ["wrong1", "wrong2"]})
                            + "\nTABULAFUSE_PASSWORDS_JSON=" + json.dumps(["wrong1", GOOD, "unused"]))
    attempts = []
    original = OOXMLFile.load_key
    def track(self, password, **kwargs):
        attempts.append(password)
        return original(self, password=password, **kwargs)
    monkeypatch.setattr(OOXMLFile, "load_key", track)
    result = run(cfg)
    assert result.status == "RECONCILED" and attempts == ["wrong1", "wrong2", GOOD]
    statuses = audit(result, "Password Status")
    assert statuses[0]["Open status"] == "Decrypted"
    assert not list(cfg.TEMP_DIR.iterdir())
    public = str(statuses) + str(audit(result, "Warnings")) + capsys.readouterr().out
    public += next(cfg.LOG_DIR.glob("*.log")).read_text()
    assert all(secret not in public for secret in attempts)


def test_wrong_passwords_and_stop(cfg, encrypted, monkeypatch):
    monkeypatch.setenv("TABULAFUSE_PASSWORDS_JSON", '["invalid-a","invalid-b"]')
    cfg.ON_FILE_ERROR = "stop"
    workbook(cfg.INPUT_DIR / "z.xlsx", ["Total Bayar"], [[9]])
    result = run(cfg)
    a, b = audit(result, "Password Status")
    assert a["Open status"] == "Password candidates exhausted" and b["Processing status"] == "Not attempted"
    assert result.status == "INCOMPLETE" and not list(cfg.TEMP_DIR.iterdir())


def test_corrupt_and_unsupported_encryption(cfg, encrypted):
    with olefile.OleFileIO(str(encrypted), write_mode=True) as ole:
        block = ole.openstream("EncryptionInfo").read()
        ole.write_stream("EncryptionInfo", b"\x03\x00\x03\x00" + block[4:])
    (cfg.INPUT_DIR / "broken.xlsx").write_bytes(b"not a workbook")
    result = run(cfg)
    assert {r["Open status"] for r in audit(result, "Password Status")} == {"Unsupported encryption", "Corrupt workbook"}


def test_integrity_failure_cleans_plaintext(cfg, encrypted, monkeypatch):
    monkeypatch.setenv("TABULAFUSE_PASSWORDS_JSON", json.dumps([GOOD]))
    with olefile.OleFileIO(str(encrypted), write_mode=True) as ole:
        data = bytearray(ole.openstream("EncryptedPackage").read())
        data[-1] ^= 1
        ole.write_stream("EncryptedPackage", bytes(data))
    result = run(cfg)
    assert audit(result, "Password Status")[0]["Open status"] == "Encrypted package integrity failure"
    assert not list(cfg.TEMP_DIR.iterdir())


def test_decrypted_temp_removed_on_consumer_exception(cfg, encrypted, tmp_path):
    with pytest.raises(RuntimeError):
        with opened(encrypted, [GOOD], tmp_path) as (plain, state):
            assert plain.is_file() and state == "Decrypted"
            raise RuntimeError
    assert not plain.exists()


def test_plain_sheet_protection(cfg):
    path = workbook(cfg.INPUT_DIR / "plain.xlsx", ["Total Bayar"], [[0]])
    wb = load_workbook(path)
    wb.active.protection.sheet = True
    wb.save(path)
    wb.close()
    result = run(cfg)
    assert result.status == "RECONCILED"
    assert audit(result, "Password Status")[0]["Open status"] == "Unencrypted"


def test_invalid_secret_json_redacted(cfg, monkeypatch):
    monkeypatch.setenv("TABULAFUSE_PASSWORDS_JSON", GOOD)
    with pytest.raises(ConfigError) as err:
        candidates(cfg.ENV_FILE)
    assert GOOD not in str(err.value)
