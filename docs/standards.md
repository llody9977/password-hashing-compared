# Who recommends what?

For new password storage, [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#password-hashing-algorithms) prefers **Argon2id** and recommends **scrypt** if Argon2id is unavailable. A salt is an input to both algorithms. A single fast digest with a salt is unsuitable for password storage.

## What each document establishes

| Source | Role | What to take from it |
| --- | --- | --- |
| [NIST SP 800-63B-4 §3.1.1.2](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver) | Password verifier requirements within its scope | Salt and hash each password with a suitable password hashing scheme. Store the salt and hash. The salt must be at least 32 bits and chosen to minimize duplicates. Keep the algorithm and cost information for migration. Increase the cost over time as performance allows. |
| [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) | Application engineering guidance | Prefer Argon2id. Use scrypt when Argon2id is unavailable. A single SHA-256 calculation remains too fast after adding a salt. |
| [RFC 9106 §§1, 3, 4](https://www.rfc-editor.org/rfc/rfc9106.html#section-4) | Informational specification from the IRTF | Describes Argon2 version 1.3 and gives two recommended Argon2id profiles. Implementations of this RFC must support Argon2id. That obligation belongs to implementations of the RFC. |
| [RFC 7914 §§3–6, 12](https://www.rfc-editor.org/rfc/rfc7914.html#section-6) | Informational specification | Defines scrypt and gives test vectors. The settings in this project come from OWASP. |
| [FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) | Secure Hash Standard | Specifies SHA-256 as a general hash function. Standardizing a digest for general use does not make one salted invocation a suitable password verifier. |

The preference for Argon2id over scrypt comes from OWASP. NIST §3.1.1.2 also recommends using a password hashing scheme approved under [SP 800-132](https://csrc.nist.gov/pubs/sp/800/132/final) or updated NIST guidance. That section does not specifically recommend Argon2id or scrypt by name. Neither RFC is an Internet Standards Track specification.

If a deployment needs FIPS 140 validation, check its applicable policy, the particular validated module, operating mode and approved use. [OWASP's PBKDF2 guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#pbkdf2) discusses PBKDF2-HMAC-SHA-256 for this case. No compliance certification is claimed for these examples.

## Which settings are examples?

The two rows marked **demo** are the working records in [demo.py](../demo.py). The other two keep the algorithm and change its settings for the [benchmark](../benchmark.py). All four use a 16-byte salt and a 32-byte output. Memory here means the algorithm's principal working area.

| Profile | Settings | Working memory | Source |
| --- | --- | ---: | --- |
| **Argon2id · demo** | `m=65536 KiB, t=3, p=4` | 64 MiB total | [RFC 9106 §4](https://www.rfc-editor.org/rfc/rfc9106.html#section-4), second option |
| Argon2id · alternate | `m=19456 KiB, t=2, p=1` | 19 MiB total | [OWASP Argon2id](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#argon2id), one listed minimum |
| **scrypt · demo** | `N=131072, r=8, p=1` | about 128 MiB | [OWASP scrypt](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#scrypt) |
| scrypt · alternate | `N=65536, r=8, p=2` | about 64 MiB per ROMix workspace | [OWASP scrypt](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#scrypt) |

RFC 9106's first option uses 2 GiB, one pass and four lanes. The second lets this demonstration fit smaller hosts. OWASP lists multiple parameter combinations. Treat guidance as a starting point and measure the service under expected peak load.

## Which hash does each one use?

- **A salt** is random data. [`secrets.token_bytes(16)`](https://docs.python.org/3.12/library/secrets.html#secrets.token_bytes) requests 16 random bytes. It takes no password and produces no password hash.
- **Salted SHA-256** in the [teaching example](../contrast.py) computes a single SHA-256 digest of the salt bytes followed by the password bytes. A different salt changes the digest. There is no adjustable password hashing cost.
- **Argon2id** uses BLAKE2b internally for hashing and a modified BLAKE2b-based block transformation while filling memory. [RFC 9106 §§3.2–3.6](https://www.rfc-editor.org/rfc/rfc9106.html#section-3.2) describes the complete construction. A call to BLAKE2b alone would omit that work.
- **scrypt** uses PBKDF2 with HMAC-SHA-256 before and after its memory-intensive ROMix stage. BlockMix inside ROMix uses Salsa20/8. [RFC 7914 §§3–6](https://www.rfc-editor.org/rfc/rfc7914.html#section-3) specifies the steps. Calling SHA-256 alone would omit the memory-intensive stage.

## Why does the work matter?

A password database can be copied. In that situation, a rate limit on a sign-in endpoint cannot enforce a delay for checks performed on a separate copy. A per-record salt keeps equal passwords from normally producing equal records. The password hashing algorithm determines how much computation and working memory a check needs. Keep access controls, throttling and protection of stored records in place as well.

[Inputs and verification](implementation.md) · [Measurements](../results/README.md) · [Post-quantum question](post-quantum.md)
