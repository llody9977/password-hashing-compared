# Password hashing compared

**Why use Argon2id if a password already has a salt?** A fresh salt makes two saves of the same password produce different records. Argon2id adds a separate property. Each check must use a configurable amount of computation and memory. That cost still applies if the database is copied.

For new password storage, [OWASP recommends Argon2id](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#argon2id). Use [scrypt](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#scrypt) when Argon2id is unavailable. Adding a salt to one fast SHA-256 calculation leaves each check cheap.

**[Run locally](docs/run.md) · [Test results and raw measurements](results/README.md) · [Standards](docs/standards.md) · [Post-quantum question](docs/post-quantum.md)**

## What goes in and what gets stored?

| Python operation | Caller supplies | Return value | Decision |
| --- | --- | --- | --- |
| `token_bytes(16)` | Number of bytes | A random salt | An input to a password hasher. No password check is possible yet. |
| `sha256(salt + password).digest()` | Salt and password | One fast digest | Avoid for password storage. Demonstration only. |
| `ph.hash(password)` | Password, with an Argon2id hasher already configured | One encoded string containing algorithm, version, settings, salt and hash | Save the entire string. The library creates the salt. |
| `hashlib.scrypt(...)` | Password, salt, `n`, `r` and `p` | Derived bytes | Save the result, salt and settings or a stable profile identifier. |

The salt comes from the selected API or caller. Both password hashing methods use it. [See the exact inputs and verification code](docs/implementation.md).

## Run the Docker example

```sh
git clone https://github.com/llody9977/password-hashing-compared.git
cd password-hashing-compared
docker build -t password-hashing-compared:1.0.0 .
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0 python -m unittest -v
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0 python benchmark.py
```

The example uses disposable inputs. Both verifiers check the original value and a version with one extra character. No credentials are read or printed. [Windows, macOS, Linux and offline build instructions](docs/run.md) include a shorter benchmark command.

## Does Argon2id need more resources than scrypt?

**It depends on the settings, implementation and hardware.** The selected Argon2id profile uses 64 MiB across four lanes and makes three passes. The selected scrypt profile needs roughly 128 MiB for its main workspace. A second scrypt configuration shows what changes at about 64 MiB.

![Median verification time across two software builds and four profiles on the same computer](results/verification-time.svg)

With identical settings on the same computer, the two Python builds gave scrypt medians of 1,983.9 ms and 499.5 ms. The corresponding Argon2id medians were 76.5 ms and 74.4 ms. See the [raw measurements, CPU time and peak memory](results/README.md). These timings cannot rank security.

## Where to look next

- [Working Python code](passwords.py) saves and checks Argon2id and scrypt records. [The single-pass contrast](contrast.py) has no password verification path.
- [Which hash is inside?](docs/standards.md#which-hash-does-each-one-use) Argon2id uses BLAKE2b internally. scrypt combines PBKDF2-HMAC-SHA-256 with a memory-intensive mixing stage using Salsa20/8.
- [Who recommends what?](docs/standards.md) separates NIST verifier requirements, OWASP recommendations and the two informational RFCs.
- [Does post-quantum migration replace password hashing?](docs/post-quantum.md) explains the separate roles of password verification, key establishment and signatures.
- [Tests](test_passwords.py) cover fresh salts, successful checks, rejected changes, invalid records and an [RFC 7914 test vector](https://www.rfc-editor.org/rfc/rfc7914.html#section-12).

This is an educational comparison. A deployed service also needs protected storage, sensible concurrency limits and a way to upgrade old records.
