"""Compare receipt bytes with an independently obtained trusted digest."""
import hashlib
import hmac
import re
from pathlib import Path

def verify_receipt(path, trusted_sha256):
    if not isinstance(trusted_sha256, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', trusted_sha256):
        return False
    try:
        actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return False
    return hmac.compare_digest(actual, trusted_sha256.lower())
