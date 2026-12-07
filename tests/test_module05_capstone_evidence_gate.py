from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.module_05.capstone_evidence_gate import REQUIRED_CONTROLS, validate_manifest


class CapstoneEvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "evidence").mkdir()
        self.digest = "sha256:" + "a" * 64
        self.revision = "b" * 40
        self.manifest = {
            "source": {"repository": "Data2AI-SARL/securebank", "revision": self.revision},
            "artifact": {"name": "securebank-api", "digest": self.digest},
            "controls": {},
        }
        for name in REQUIRED_CONTROLS:
            evidence = self.root / "evidence" / f"{name}.txt"
            evidence.write_text(f"synthetic evidence for {name}\n")
            self.manifest["controls"][name] = {
                "status": "PASS",
                "evidence_file": f"evidence/{name}.txt",
                "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
            }
            if name in {"sbom", "signature", "provenance", "promotion", "deployment", "admission", "dast"}:
                self.manifest["controls"][name]["artifact_digest"] = self.digest
        self.manifest["controls"]["provenance"].update({
            "source_revision": self.revision,
            "verified": True,
            "builder_identity": "https://github.com/Data2AI-SARL/securebank/.github/workflows/release.yml",
            "source_repository": "Data2AI-SARL/securebank",
        })
        self.manifest["controls"]["signature"].update({
            "verified": True,
            "signer_identity": "https://github.com/Data2AI-SARL/securebank/.github/workflows/release.yml",
            "issuer": "https://token.actions.githubusercontent.com",
        })
        self.manifest["controls"]["promotion"].update({
            "promotion_request_uid": "11111111-1111-4111-8111-111111111111",
            "idempotency_key": "idem-001",
            "fencing_token": 17,
        })
        self.manifest["controls"]["deployment"].update({
            "namespace": "securebank",
            "deployment_name": "securebank-api",
            "image_digest": self.digest,
        })
        self.manifest["controls"]["dast"].update({
            "target": "http://127.0.0.1:8088",
            "tested_artifact_digest": self.digest,
            "result": "PASS",
        })

    def tearDown(self):
        self.temp.cleanup()

    def test_complete_bound_evidence_pack_passes(self):
        self.assertEqual([], validate_manifest(self.manifest, self.root, datetime(2026, 12, 1, tzinfo=timezone.utc)))

    def test_missing_required_gate_fails(self):
        del self.manifest["controls"]["sast"]
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("CONTROL-001", codes)

    def test_failed_gate_blocks_release(self):
        self.manifest["controls"]["sca"]["status"] = "FAIL"
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("CONTROL-002", codes)

    def test_artifact_digest_mismatch_blocks_release(self):
        self.manifest["controls"]["deployment"]["artifact_digest"] = "sha256:" + "c" * 64
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("ARTIFACT-002", codes)

    def test_provenance_must_bind_source_revision(self):
        self.manifest["controls"]["provenance"]["source_revision"] = "d" * 40
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("PROVENANCE-001", codes)

    def test_tampered_evidence_is_rejected(self):
        (self.root / "evidence" / "sbom.txt").write_text("tampered evidence\n")
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("EVIDENCE-005", codes)

    def test_path_traversal_is_rejected(self):
        self.manifest["controls"]["unit"]["evidence_file"] = "../outside.txt"
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("EVIDENCE-003", codes)

    def test_windows_style_path_traversal_is_rejected(self):
        self.manifest["controls"]["unit"]["evidence_file"] = "..\\\\outside.txt"
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("EVIDENCE-003", codes)

    def test_non_object_source_is_reported_without_crashing(self):
        self.manifest["source"] = "invalid"
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("SOURCE-003", codes)

    def test_signature_identity_is_required(self):
        self.manifest["controls"]["signature"].pop("signer_identity")
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("SIGNATURE-001", codes)

    def test_deployment_must_bind_exact_image_digest(self):
        self.manifest["controls"]["deployment"]["image_digest"] = "sha256:" + "c" * 64
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("DEPLOYMENT-001", codes)

    def test_dast_must_test_promoted_digest(self):
        self.manifest["controls"]["dast"]["tested_artifact_digest"] = "sha256:" + "c" * 64
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root)}
        self.assertIn("DAST-001", codes)

    def test_expired_exception_is_rejected(self):
        self.manifest["controls"]["dast"]["status"] = "EXCEPTION"
        self.manifest["controls"]["dast"]["exception"] = {
            "id": "EX-01",
            "owner": "appsec",
            "approver": "security-lead",
            "rationale": "synthetic test exception",
            "expires_at": "2026-11-30T23:59:59Z",
        }
        codes = {item["code"] for item in validate_manifest(self.manifest, self.root, datetime(2026, 12, 1, tzinfo=timezone.utc))}
        self.assertIn("EXCEPTION-002", codes)


if __name__ == "__main__":
    unittest.main()
