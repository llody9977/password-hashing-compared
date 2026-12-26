# Does post-quantum migration replace password hashing?

**No.** An application that verifies passwords still needs a way to store and check password records. A key-establishment protocol and a digital signature solve different problems.

| Job | Relevant guidance | What it does |
| --- | --- | --- |
| Verify a submitted password | [NIST SP 800-63B-4 §3.1.1.2](https://pages.nist.gov/800-63-4/sp800-63b.html#passwordver) | Reuse the saved salt and settings to check a password against its stored verifier. |
| Establish a shared secret | [FIPS 203 · ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) | Allows parties to establish shared secret key material. |
| Sign and verify data | [FIPS 204 · ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) and [FIPS 205 · SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) | Provides digital signatures for integrity and authenticity. |

## Is Argon2id certified as quantum-safe?

The [NIST post-quantum standards listed above](https://csrc.nist.gov/projects/post-quantum-cryptography) cover key establishment and digital signatures. They do not assign Argon2id or scrypt a post-quantum certification. The word “hash-based” in SLH-DSA describes a signature construction. It does not turn SLH-DSA into a password hashing scheme.

The results in this repository measure conventional software on a CPU. They cannot establish quantum resistance or a quantum security level.

## What changes for an application?

1. Keep password records versioned. Preserve the algorithm, parameters, salt and result so an authorized migration can recognize existing records.
2. Review current password-storage guidance, measure the cost under legitimate load and raise settings when appropriate. Upgrade eligible records after a successful sign-in.
3. Inventory the separate places that use public-key cryptography, such as secure connections and code signing. Follow the applicable protocol and vendor migration guidance for those components.

A protocol upgrade alone leaves existing password records untouched. Replacing a password verifier with a key-encapsulation or signature algorithm would change the job being performed.

[Back to the comparison](../README.md) · [Standards and profiles](standards.md)
