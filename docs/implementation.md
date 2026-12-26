# From inputs to a verified password

A **password hashing algorithm** defines the computation. A **library** implements it. Argon2id is an algorithm. Python's [argon2-cffi](https://argon2-cffi.readthedocs.io/en/stable/api.html#argon2.PasswordHasher) exposes a high-level password hasher. Python's [hashlib.scrypt](https://docs.python.org/3.12/library/hashlib.html#hashlib.scrypt) exposes a lower-level derivation function. This difference in convenience belongs to the two APIs.

## Required inputs

| Operation | Supplied by the caller | Supplied by the library or configuration | Result |
| --- | --- | --- | --- |
| Generate salt | Byte count, here 16 | Operating system randomness | Random bytes |
| One salted SHA-256 calculation | Salt bytes and password bytes | SHA-256's fixed digest size | 32 bytes, discarded in this example |
| `ph.hash(password)` | Password | Configured Argon2id hasher and a fresh random salt | One encoded string |
| `ph.verify(record, entered)` | Full record and submitted password | Salt and settings decoded from the record | True on a match, a mismatch exception on a wrong password |
| `hashlib.scrypt(password, salt=..., n=..., r=..., p=...)` | Password bytes, salt bytes, N, r and p | The example also sets the output length and a memory ceiling | Derived bytes |
| Verify scrypt | Stored salt, settings, stored result and submitted password | Same derivation, then [`compare_digest`](https://docs.python.org/3.12/library/hmac.html#hmac.compare_digest) | Boolean |

## Argon2id

The selected [RFC 9106 §4](https://www.rfc-editor.org/rfc/rfc9106.html#section-4) example fixes the settings before the first call. `password` and `entered` below represent bytes with the same encoding. See [passwords.py](../passwords.py) for error handling.

```python
from argon2 import PasswordHasher, Type

ph = PasswordHasher(
    type=Type.ID, memory_cost=65536, time_cost=3, parallelism=4,
    salt_len=16, hash_len=32,
)
record = ph.hash(password)
matched = ph.verify(record, entered)
```

```text
$argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>
```

Save the complete returned string. The angle brackets stand in for full encoded bytes. Version 19 is the decimal representation of 0x13, the Argon2 v1.3 identifier.

- `m` gives total memory in KiB. 65,536 KiB equals 64 MiB across the four lanes.
- `t` gives passes over memory. With three passes, the first fills the blocks and two more update them. The same memory is reused.
- `p` gives the number of lanes that may be processed in parallel. Four lanes share that 64 MiB.
- `salt_len` and `hash_len` are byte counts. The high-level API generates a new salt for each save. Verification uses the saved salt.

The [verification function](../passwords.py) checks the selected profile before calling the library. It converts an ordinary mismatch to `False`. Unsupported or malformed records are errors. This small example accepts a single Argon2id configuration. A service migrating old records should explicitly allow trusted earlier profiles, verify them, and upgrade after a successful check. [argon2-cffi documents rehashing](https://argon2-cffi.readthedocs.io/en/stable/api.html#argon2.PasswordHasher.check_needs_rehash).

## scrypt

The caller supplies a fresh salt on save. The database can use binary columns for the salt and result. A versioned profile name can stand for fixed settings as long as the mapping remains available and immutable.

```python
from hashlib import scrypt
from hmac import compare_digest
from secrets import token_bytes

settings = dict(n=2**17, r=8, p=1, dklen=32, maxmem=256 * 1024 * 1024)
salt = token_bytes(16)
digest = scrypt(password, salt=salt, **settings)
# Store the salt, digest and the profile identifier for the settings above.
candidate = scrypt(entered, salt=salt, **settings)
matched = compare_digest(candidate, digest)
```

- `n` is the CPU and memory cost parameter. It must be a power of two greater than one with the constraints in [RFC 7914 §6](https://www.rfc-editor.org/rfc/rfc7914.html#section-6).
- `r` is the block-size parameter. A ROMix block is `128 × r` bytes. Here that is 1,024 bytes.
- `p` counts independent work units. The implementation can process these sequentially or concurrently.
- For one ROMix workspace, the main array is about `128 × N × r` bytes. The demo uses `128 × 131072 × 8 = 134217728` bytes, or 128 MiB. Process memory includes additional allocations.
- `dklen` gives the output length in bytes. Preserve it with the settings.
- `maxmem` limits what OpenSSL may allocate for this call. A 256 MiB ceiling leaves room for overhead. It does not force 256 MiB of usage or change the derived value for a successful call.

At verification, load the original salt and settings. Generating another salt would produce a different result. Use the stored profile to select a trusted configuration. Do not let request parameters set arbitrary memory or time costs.

## Boundaries of the example

Only synthetic byte strings are used. An application also needs a consistent input encoding policy, protected storage, authenticated transport, request limits, concurrency limits, error handling and a migration strategy. Avoid logging credentials or full verification records. Keep outward failures generic while recording only safe operational diagnostics internally.

[Run the example](../README.md) · [Read the standards](standards.md) · [Compare the measurements](../results/README.md)
