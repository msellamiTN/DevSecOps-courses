import copy
import unittest

from scripts.module_04_release_policy import evaluate


class ReleasePolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = {"expected": {
            "artifact_digest": "sha256:" + "a" * 64,
            "source_repository": "example/training",
            "source_revision": "b" * 40,
            "signer_identity": "https://github.com/example/training/.github/workflows/release.yml@refs/heads/main",
            "builder_identity": "https://github.com/example/training/.github/workflows/release.yml@refs/heads/main",
            "issuer": "https://token.actions.githubusercontent.com",
        }}
        self.evidence = {
            "artifact": {"digest": "sha256:" + "a" * 64},
            "source": {"repository": "example/training", "revision": "b" * 40},
            "sboms": {"subject_digest": "sha256:" + "a" * 64,
                      "cyclonedx_sha256": "c" * 64, "spdx_sha256": "d" * 64},
            "signature": {"verified": True, "subject_digest": "sha256:" + "a" * 64,
                          "signer_identity": self.policy["expected"]["signer_identity"],
                          "issuer": self.policy["expected"]["issuer"],
                          "verifier": "cosign", "verifier_version": "2.x"},
            "provenance": {"verified": True, "subject_digest": "sha256:" + "a" * 64,
                           "source_repository": "example/training", "source_revision": "b" * 40,
                           "builder_identity": self.policy["expected"]["builder_identity"],
                           "issuer": self.policy["expected"]["issuer"],
                           "verifier": "gh-attestation", "verifier_version": "2.x"},
        }

    def test_complete_evidence_passes(self):
        self.assertEqual(len(evaluate(self.evidence, self.policy)), 5)

    def test_missing_signature_fails(self):
        data = copy.deepcopy(self.evidence)
        data["signature"]["verified"] = False
        with self.assertRaisesRegex(ValueError, "signature verification"):
            evaluate(data, self.policy)

    def test_wrong_signer_fails(self):
        data = copy.deepcopy(self.evidence)
        data["signature"]["signer_identity"] = "attacker"
        with self.assertRaisesRegex(ValueError, "signer identity"):
            evaluate(data, self.policy)

    def test_digest_mismatch_fails(self):
        data = copy.deepcopy(self.evidence)
        data["provenance"]["subject_digest"] = "sha256:" + "e" * 64
        with self.assertRaisesRegex(ValueError, "provenance subject"):
            evaluate(data, self.policy)

    def test_source_revision_mismatch_fails(self):
        data = copy.deepcopy(self.evidence)
        data["provenance"]["source_revision"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "source revision"):
            evaluate(data, self.policy)

    def test_unapproved_builder_fails(self):
        data = copy.deepcopy(self.evidence)
        data["provenance"]["builder_identity"] = "untrusted-builder"
        with self.assertRaisesRegex(ValueError, "builder identity"):
            evaluate(data, self.policy)

    def test_missing_sbom_hash_fails(self):
        data = copy.deepcopy(self.evidence)
        data["sboms"]["spdx_sha256"] = ""
        with self.assertRaisesRegex(ValueError, "spdx_sha256"):
            evaluate(data, self.policy)

    def test_invalid_digest_format_fails(self):
        data = copy.deepcopy(self.evidence)
        data["artifact"]["digest"] = "latest"
        with self.assertRaisesRegex(ValueError, "artifact digest"):
            evaluate(data, self.policy)


if __name__ == "__main__":
    unittest.main()
