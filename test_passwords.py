"""Run with python -m unittest -v. All credentials are synthetic."""
import io
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from hashlib import scrypt
from secrets import token_bytes
from unittest.mock import patch

from argon2 import Type, extract_parameters

from contrast import show_contrast
from passwords import (
    PROFILES, save_argon2id, save_scrypt, verify_argon2id, verify_scrypt,
)


class PasswordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.input = "test-only-Δ".encode("utf-8") + token_bytes(16)
        cls.changed = cls.input + b"!"
        cls.argon = save_argon2id(cls.input)
        cls.sc = save_scrypt(cls.input)

    def test_argon2id_settings_and_lengths(self):
        p = extract_parameters(self.argon)
        self.assertEqual((p.type, p.version), (Type.ID, 19))
        self.assertEqual((p.memory_cost, p.time_cost, p.parallelism), (65536, 3, 4))
        self.assertEqual((p.salt_len, p.hash_len), (16, 32))

    def test_argon2id_fresh_salt_and_hash(self):
        other = save_argon2id(self.input)
        self.assertNotEqual(self.argon.split("$")[4], other.split("$")[4])
        self.assertNotEqual(self.argon.split("$")[5], other.split("$")[5])

    def test_argon2id_match_and_mismatch(self):
        self.assertTrue(verify_argon2id(self.argon, self.input))
        self.assertFalse(verify_argon2id(self.argon, self.changed))

    def test_argon2id_only_accepts_the_known_profile(self):
        for record in ("", "broken", self.argon[:-12], self.argon.replace("t=3", "t=4"),
                       self.argon.replace("argon2id", "argon2i")):
            with self.subTest(length=len(record)), self.assertRaises(ValueError):
                verify_argon2id(record, self.input)

    def test_scrypt_settings_and_lengths(self):
        self.assertEqual(self.sc.profile, "scrypt-v1")
        p = PROFILES[self.sc.profile]
        self.assertEqual((p.n, p.r, p.p, p.dklen), (131072, 8, 1, 32))
        self.assertEqual((len(self.sc.salt), len(self.sc.digest)), (16, 32))

    def test_scrypt_fresh_salt_and_hash(self):
        other = save_scrypt(self.input)
        self.assertNotEqual(self.sc.salt, other.salt)
        self.assertNotEqual(self.sc.digest, other.digest)

    def test_scrypt_match_and_mismatch(self):
        self.assertTrue(verify_scrypt(self.sc, self.input))
        self.assertFalse(verify_scrypt(self.sc, self.changed))

    def test_scrypt_other_known_profile(self):
        small = save_scrypt(self.input, "scrypt-64m")
        self.assertTrue(verify_scrypt(small, self.input))
        self.assertFalse(verify_scrypt(small, self.changed))

    def test_scrypt_invalid_records_fail_before_derivation(self):
        with patch("passwords.derive") as derive:
            for record in (replace(self.sc, profile="unknown"), replace(self.sc, salt=b""),
                           replace(self.sc, digest=b""), replace(self.sc, salt="x" * 16)):
                with self.assertRaises(ValueError):
                    verify_scrypt(record, self.input)
            derive.assert_not_called()

    def test_scrypt_rfc7914_section12(self):
        # The tiny RFC example verifies interoperability only. Never store passwords this way.
        expected = bytes.fromhex(
            "77d6576238657b203b19ca42c18a0497f16b4844e3074ae8dfdffa3fede21442"
            "fcd0069ded0948f8326a753a0fc81f17e8d3e0fb2e0d3628cf35e20c38d18906"
        )
        self.assertEqual(scrypt(b"", salt=b"", n=16, r=1, p=1, dklen=64), expected)

    def test_salt_and_single_pass_are_only_a_contrast(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertIsNone(show_contrast(self.input))
        self.assertIn("no password check", out.getvalue())
        self.assertIn("avoid for passwords", out.getvalue())


if __name__ == "__main__":
    unittest.main()
