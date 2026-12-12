"""Read operator-supplied password lists and unlock supported Office packages."""
import hashlib
import hmac
import json
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import is_zipfile

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from defusedxml.ElementTree import fromstring
from dotenv import dotenv_values
from msoffcrypto.exceptions import DecryptionError, FileFormatError, InvalidKeyError, ParseError
from msoffcrypto.format.ooxml import OOXMLFile
from msoffcrypto.method.ecma376_agile import blkKey_dataIntegrity1, blkKey_dataIntegrity2
import olefile

from .errors import ConfigError, InputFailure


def candidates(env_file):
    values = {**dotenv_values(env_file, interpolate=False), **os.environ}
    def valid(items):
        return isinstance(items, list) and all(isinstance(x, str) and x for x in items)
    try:
        common = json.loads(values.get("TABULAFUSE_PASSWORDS_JSON", "[]"))
        local = json.loads(values.get("TABULAFUSE_FILE_PASSWORDS_JSON", "{}"))
        if not valid(common) or not isinstance(local, dict) or not all(valid(v) for v in local.values()):
            raise ValueError
    except (ValueError, TypeError):
        raise ConfigError("Invalid password configuration. Use JSON arrays of nonempty strings.") from None
    return lambda name: list(dict.fromkeys([*local.get(name, []), *common]))


def copy_package(ole, target):
    """olefile.openstream materializes the entire stream. Walk large FAT streams directly."""
    name = "EncryptedPackage"
    size = ole.get_size(name)
    if size < ole.minisectorcutoff:
        with ole.openstream(name) as source:
            target.write(source.read())
        return
    sector = ole.direntries[ole._find(name)].isectStart
    remaining = size
    while remaining:
        if not 0 <= sector < len(ole.fat):
            raise InputFailure("Corrupt encrypted package")
        count = min(remaining, ole.sectorsize)
        ole.fp.seek((sector + 1) * ole.sectorsize)
        chunk = ole.fp.read(count)
        if len(chunk) != count:
            raise InputFailure("Truncated encrypted package")
        target.write(chunk)
        sector = ole.fat[sector]
        remaining -= count
    if sector != olefile.ENDOFCHAIN:
        raise InputFailure("Invalid encrypted sector chain")


def decrypt_agile(office, source, dest):
    """MS-OFFCRYPTO Agile AES-CBC segments and streaming package HMAC."""
    info = office.info
    hash_name = info["keyDataHashAlgorithm"].lower()
    def decode(block, context):
        iv = hashlib.new(hash_name, info["keyDataSalt"] + context).digest()[:16]
        cipher = Cipher(algorithms.AES(office.secret_key), modes.CBC(iv)).decryptor()
        return cipher.update(block) + cipher.finalize()
    digest_size = hashlib.new(hash_name).digest_size
    key = decode(info["encryptedHmacKey"], blkKey_dataIntegrity1)[:digest_size]
    expected = decode(info["encryptedHmacValue"], blkKey_dataIntegrity2)[:digest_size]
    signature = hmac.new(key, digestmod=hash_name)
    header = source.read(8)
    remaining = int.from_bytes(header, "little")
    signature.update(header)
    index = 0
    while remaining:
        plain = min(remaining, 4096)
        size = ((plain + 15) // 16) * 16
        block = source.read(size)
        if len(block) != size:
            raise InputFailure("Truncated encrypted package")
        signature.update(block)
        dest.write(decode(block, index.to_bytes(4, "little"))[:plain])
        index += 1
        remaining -= plain
    if source.read(1) or not hmac.compare_digest(signature.digest(), expected):
        raise InputFailure("Encrypted package integrity failure")


def unlock(path, options, temp):
    if path.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise InputFailure("Unsupported workbook format")
    if is_zipfile(path):
        return path, "Unencrypted"
    if not olefile.isOleFile(str(path)):
        raise InputFailure("Corrupt workbook")
    with path.open("rb") as raw:
        try:
            with olefile.OleFileIO(raw) as container:
                if container.get_size("EncryptionInfo") > 1024 * 1024:
                    raise InputFailure("Unsupported encryption metadata")
                with container.openstream("EncryptionInfo") as metadata:
                    if metadata.read(4) != b"\x04\x00\x04\x00":
                        raise InputFailure("Unsupported encryption")
                    metadata.read(4)
                    root = fromstring(metadata.read())
                    for tag in ("keyData", "encryptedKey"):
                        node = root.find(".//{*}" + tag)
                        if (node is None or node.get("cipherAlgorithm") != "AES"
                                or node.get("cipherChaining") != "ChainingModeCBC"
                                or node.get("hashAlgorithm") not in {"SHA1", "SHA256", "SHA384", "SHA512"}
                                or node.get("blockSize") != "16"):
                            raise InputFailure("Unsupported encryption")
            office = OOXMLFile(raw)
            try:
                for candidate in options:
                    try:
                        office.load_key(password=candidate, verify_password=True)
                        break
                    except InvalidKeyError:
                        continue
                else:
                    raise InputFailure("Password candidates exhausted")
                plain = temp / "unlocked.xlsx"
                with (temp / "payload.bin").open("w+b") as payload, plain.open("wb") as out:
                    copy_package(office.file, payload)
                    payload.seek(0)
                    decrypt_agile(office, payload, out)
            finally:
                office.file.close()
        except InputFailure:
            raise
        except (ValueError, KeyError, IndexError, OSError, DecryptionError, FileFormatError, ParseError):
            raise InputFailure("Invalid or unsupported encrypted container") from None
    if not is_zipfile(plain):
        raise InputFailure("Corrupt decrypted workbook")
    return plain, "Decrypted"


@contextmanager
def opened(path, options, temp):
    with TemporaryDirectory(dir=temp, prefix="office-") as folder:
        yield unlock(path, options, Path(folder))
