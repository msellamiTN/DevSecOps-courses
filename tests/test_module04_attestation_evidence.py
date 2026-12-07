import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.module_04_attestation_evidence import extract


class AttestationEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.artifact = Path(self.temp.name) / "artifact.tar"
        self.artifact.write_bytes(b"synthetic-securebank-image")
        self.digest = hashlib.sha256(self.artifact.read_bytes()).hexdigest()
        self.repository = "example/academy"
        self.revision = "a" * 40
        self.ref = "refs/heads/main"
        self.workflow = ".github/workflows/academy-quality.yml"
        self.report = [{
            "verificationResult": {
                "statement": {
                    "_type": "https://in-toto.io/Statement/v1",
                    "subject": [{"name": "artifact.tar", "digest": {"sha256": self.digest}}],
                    "predicateType": "https://slsa.dev/provenance/v1",
                    "predicate": {
                        "buildDefinition": {
                            "buildType": "https://actions.github.io/buildtypes/workflow/v1",
                            "externalParameters": {"workflow": {
                                "repository": "https://github.com/example/academy",
                                "ref": self.ref,
                                "path": self.workflow,
                            }},
                            "resolvedDependencies": [{
                                "uri": "git+https://github.com/example/academy@refs/heads/main",
                                "digest": {"gitCommit": self.revision},
                            }],
                        },
                        "runDetails": {
                            "builder": {
                                "id": "https://github.com/example/academy/.github/workflows/academy-quality.yml@refs/heads/main"
                            }
                        }
                    },
                }
            }
        }]

    def tearDown(self):
        self.temp.cleanup()

    def test_extracts_matching_verified_provenance(self):
        evidence = extract(self.report, self.artifact, self.repository, self.revision, self.ref, self.workflow)
        self.assertTrue(evidence["verified"])
        self.assertEqual(evidence["subject_digest"], f"sha256:{self.digest}")
        self.assertEqual(evidence["source_revision"], self.revision)
        self.assertEqual(
            evidence["builder_identity"],
            "https://github.com/example/academy/.github/workflows/academy-quality.yml@refs/heads/main",
        )

    def test_rejects_different_artifact_digest(self):
        self.artifact.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(self.report, self.artifact, self.repository, self.revision, self.ref, self.workflow)

    def test_rejects_wrong_source_commit(self):
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(self.report, self.artifact, self.repository, "b" * 40, self.ref, self.workflow)

    def test_rejects_wrong_workflow_path(self):
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(self.report, self.artifact, self.repository, self.revision, self.ref, ".github/workflows/other.yml")

    def test_rejects_wrong_source_repository(self):
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(self.report, self.artifact, "other/repo", self.revision, self.ref, self.workflow)

    def test_rejects_wrong_builder_identity(self):
        statement = self.report[0]["verificationResult"]["statement"]
        statement["predicate"]["runDetails"]["builder"]["id"] = "https://attacker.example/builder"
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(self.report, self.artifact, self.repository, self.revision, self.ref, self.workflow)

    def test_accepts_reusable_workflow_invoked_by_integrated_capstone(self):
        statement = self.report[0]["verificationResult"]["statement"]
        statement["predicate"]["buildDefinition"]["externalParameters"]["workflow"]["path"] = (
            ".github/workflows/securebank-integrated-capstone.yml"
        )
        evidence = extract(
            self.report,
            self.artifact,
            self.repository,
            self.revision,
            self.ref,
            self.workflow,
            caller_workflow_path=".github/workflows/securebank-integrated-capstone.yml",
        )
        self.assertTrue(evidence["verified"])
        self.assertEqual(evidence["caller_workflow_path"], ".github/workflows/securebank-integrated-capstone.yml")

    def test_rejects_unapproved_reusable_caller_workflow(self):
        statement = self.report[0]["verificationResult"]["statement"]
        statement["predicate"]["buildDefinition"]["externalParameters"]["workflow"]["path"] = (
            ".github/workflows/untrusted-caller.yml"
        )
        with self.assertRaisesRegex(ValueError, "matched=0"):
            extract(
                self.report,
                self.artifact,
                self.repository,
                self.revision,
                self.ref,
                self.workflow,
                caller_workflow_path=".github/workflows/securebank-integrated-capstone.yml",
            )


if __name__ == "__main__":
    unittest.main()
