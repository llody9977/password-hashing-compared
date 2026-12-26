"""Password records for this example. Only synthetic test data is used by the programs."""
from dataclasses import dataclass
from hashlib import scrypt
from hmac import compare_digest
from secrets import token_bytes
from types import MappingProxyType

from argon2 import PasswordHasher, Type, extract_parameters
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# RFC 9106 §4, second recommended option. Memory is in KiB, shared by all lanes.
ph = PasswordHasher(
    type=Type.ID, memory_cost=65536, time_cost=3, parallelism=4,
    salt_len=16, hash_len=32,
)


def save_argon2id(password: bytes) -> str:
    """Generate a fresh random salt and return the entire encoded record."""
    return ph.hash(password)


def verify_argon2id(record: str, entered: bytes) -> bool:
    """Accept the one configured profile. Treat unsupported records as data errors."""
    if not isinstance(record, str) or len(record) > 256:
        raise ValueError("Invalid Argon2id record")
    try:
        params = extract_parameters(record)
    except (InvalidHashError, ValueError, TypeError, KeyError) as exc:
        raise ValueError("Invalid Argon2id record") from exc
    if params.type != Type.ID or ph.check_needs_rehash(record):
        raise ValueError("Unknown Argon2id profile")
    try:
        return ph.verify(record, entered)
    except VerifyMismatchError:
        return False
    except (InvalidHashError, VerificationError) as exc:
        raise ValueError("Unusable Argon2id record") from exc


@dataclass(frozen=True)
class ScryptProfile:
    n: int
    r: int
    p: int
    dklen: int = 32


# A stored profile name must always refer to the same settings.
PROFILES = MappingProxyType({
    "scrypt-v1": ScryptProfile(n=2**17, r=8, p=1),
    "scrypt-64m": ScryptProfile(n=2**16, r=8, p=2),
})


@dataclass(frozen=True)
class ScryptRecord:
    profile: str
    salt: bytes
    digest: bytes


def _profile(name: str) -> ScryptProfile:
    if not isinstance(name, str) or name not in PROFILES:
        raise ValueError("Unknown scrypt profile")
    return PROFILES[name]


def derive(password: bytes, salt: bytes, config: ScryptProfile) -> bytes:
    """maxmem is the OpenSSL allocation ceiling, separate from the saved parameters."""
    return scrypt(
        password, salt=salt, n=config.n, r=config.r, p=config.p,
        dklen=config.dklen, maxmem=256 * 1024 * 1024,
    )


def save_scrypt(password: bytes, profile: str = "scrypt-v1") -> ScryptRecord:
    config = _profile(profile)
    salt = token_bytes(16)
    digest = derive(password, salt, config)
    return ScryptRecord(profile, salt, digest)


def verify_scrypt(record: ScryptRecord, entered: bytes) -> bool:
    config = _profile(record.profile)
    if not isinstance(record.salt, bytes) or len(record.salt) != 16:
        raise ValueError("Invalid scrypt salt")
    if not isinstance(record.digest, bytes) or len(record.digest) != config.dklen:
        raise ValueError("Invalid scrypt digest")
    candidate = derive(entered, record.salt, config)
    return compare_digest(candidate, record.digest)
