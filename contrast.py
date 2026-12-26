"""Teaching contrast only. No account creation or verification uses this digest."""
from hashlib import sha256
from secrets import token_bytes


def show_contrast(password: bytes) -> None:
    salt = token_bytes(16)
    other = token_bytes(16)
    # Deliberately unsuitable for password storage. No tunable work or memory cost.
    a = sha256(salt + password).digest()
    b = sha256(other + password).digest()
    if salt == other or a == b:
        raise RuntimeError("Expected two fresh salts and two different digests")
    print("Salt alone       | 16 random bytes | no password check")
    print("Salted SHA-256   | different salts changed the digest | avoid for passwords")
