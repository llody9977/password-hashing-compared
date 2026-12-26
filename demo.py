"""Show successful verification and rejection without printing any secrets."""
import platform
from importlib.metadata import version
from secrets import token_bytes

from contrast import show_contrast
from passwords import save_argon2id, save_scrypt, verify_argon2id, verify_scrypt


def run() -> None:
    password = token_bytes(32)
    changed = password + b"!"
    print(f"Python {platform.python_version()} | argon2-cffi {version('argon2-cffi')}")
    print("Synthetic input only. No passwords, salts or hashes are printed.")
    show_contrast(password)

    record = save_argon2id(password)
    other = save_argon2id(password)
    _, name, revision, settings, salt, tag = record.split("$")
    if salt == other.split("$")[4] or tag == other.split("$")[5]:
        raise RuntimeError("Expected fresh Argon2id records")
    if not verify_argon2id(record, password) or verify_argon2id(record, changed):
        raise RuntimeError("Argon2id verification failed")
    print(f"Argon2id         | ${name}${revision}${settings}$<salt>$<hash>")
    print("Argon2id         | fresh salt PASS | original ACCEPT | changed REJECT")

    saved = save_scrypt(password)
    second = save_scrypt(password)
    if saved.salt == second.salt or saved.digest == second.digest:
        raise RuntimeError("Expected fresh scrypt records")
    if not verify_scrypt(saved, password) or verify_scrypt(saved, changed):
        raise RuntimeError("scrypt verification failed")
    print(f"scrypt           | {saved.profile} + {len(saved.salt)}-byte salt + {len(saved.digest)}-byte result")
    print("scrypt           | fresh salt PASS | original ACCEPT | changed REJECT")


if __name__ == "__main__":
    run()
