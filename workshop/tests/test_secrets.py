# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.secrets import secrets
from tests.support import drawing, example

# None of these ever opened anything. The pieces keep other tools calm.
SECRET = (
    ("Key", "AKIA" + "IOSFODNN7EXAMPLE"),
    ("Password", "hunter2pass"),
    ("DB_PASSWORD", "correct-horse-1"),
    ("Address", "postgres://app:s3cr3t@db/shop"),
    ("Address", "redis://:s3cr3t@cache:6379"),
    ("Key", "-----BEGIN RSA " + "PRIVATE KEY-----"),
    ("Sign-in", "eyJhbGciOiJIUzI1." + "eyJzdWIiOiIxMjM0.abc"),
    ("Note", "use sk_live_" + "4eC39HqLyjWDarjtT1zdp7dc for now"),
)
FINE = (
    ("Login", "Token"),
    ("Token", "15 min"),
    ("Token", "OAuth2 token"),
    ("Password", "never saved"),
    ("Password rules", "12 letters"),
    ("Port", "5432"),
    ("Image", "registry.example.com/shop/api:2026.12.24"),
    ("Commit", "b8687f1c9e5d4a3b2f1e0d9c8b7a69584736251a"),
    ("Id", "123e4567-e89b-12d3-a456-426614174000"),
    ("Queue", "orders.created.v2.dead-letter"),
    ("Topic", "shop-order-events-production-v2"),
    ("Class", "OrderPaymentServiceV2Implementation"),
    ("File", "skills/sketchif/scripts/engine/place.py"),
    ("Address", "https://example.com:8080/a@b"),
    ("Tên", "Chuyển tiền ngân hàng 24/7"),
)


def with_fact(name, value):
    return {"parts": {"api": {"name": "API", "facts": {name: [value, "notes.md"]}}}}


class Secrets(unittest.TestCase):
    def test_every_secret_is_found_and_never_repeated(self):
        for name, value in SECRET:
            [said] = secrets(with_fact(name, value))
            self.assertIn(f"parts > api > facts > {name} ", said)
            self.assertNotIn(value, said)

    def test_normal_facts_are_fine(self):
        for name, value in FINE:
            self.assertEqual(secrets(with_fact(name, value)), [], value)

    def test_the_source_of_a_password_is_fine(self):
        data = with_fact("Password", "password")
        data["parts"]["api"]["facts"]["Password"][1] = "docker-compose.yml:17"
        self.assertEqual(secrets(data), [])

    def test_our_own_drawings_are_fine(self):
        for data in (example("shop"), example("new-teammate"), drawing("bank")):
            self.assertEqual(secrets(data), [])

    def test_a_secret_in_a_sentence_or_an_id(self):
        long = "Zk9" + "qLw3Tn8Xc5Vb2Rm7"
        self.assertTrue(secrets({"title": f"Shop with {long}"}))
        self.assertTrue(secrets({"parts": {long: "API"}}))


if __name__ == "__main__":
    unittest.main()
