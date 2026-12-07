import copy
import unittest
from datetime import date

from scripts.module_04_sbom_risk_gate import apply_vex_decisions, evaluate


DIGEST = "sha256:" + "a" * 64
PURL = "pkg:npm/lodash@4.17.21"
VULN = "CVE-TRAINING-0001"


class VexGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.result = {
            "decision": "REJECT",
            "component_count": 1,
            "findings": [{
                "kind": "vulnerability",
                "id": VULN,
                "severity": "HIGH",
                "product_purl": PURL,
                "target": "securebank-image",
                "decision": "REJECT",
            }],
        }
        self.bundle = {
            "artifact_digest": DIGEST,
            "document": {
                "@context": "https://openvex.dev/ns/v0.2.0",
                "@id": "https://training.example.invalid/vex/securebank-1.0",
                "author": "SecureBank Product Security",
                "timestamp": "2026-12-01T10:00:00Z",
                "version": "1.0.0",
                "statements": [{
                    "vulnerability": {"name": VULN},
                    "products": [{"@id": PURL}],
                    "status": "not_affected",
                    "justification": "vulnerable_code_not_present",
                    "impact_statement": "The vulnerable code path is not included in this build.",
                }],
            },
            "approvals": [{
                "vulnerability_id": VULN,
                "product_purl": PURL,
                "artifact_digest": DIGEST,
                "expires_on": "2027-01-15",
                "owner": "product-security-owner",
                "reviewer": "independent-security-reviewer",
                "ticket_ref": "SEC-TRAINING-001",
                "rationale": "The affected code is not present in the shipped product.",
                "compensating_control": "Regression test confirms the affected API is not packaged.",
            }],
        }

    def apply_bundle(self, bundle=None, result=None, digest=DIGEST):
        return apply_vex_decisions(
            copy.deepcopy(result if result is not None else self.result),
            copy.deepcopy(bundle if bundle is not None else self.bundle),
            digest,
            today=date(2026, 12, 6),
        )

    def test_exact_active_not_affected_statement_with_independent_approval_suppresses(self):
        result = self.apply_bundle()
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(len(result["findings"]), 0)
        self.assertEqual(len(result["vex_suppressed_findings"]), 1)
        self.assertEqual(result["vex_suppressed_findings"][0]["approval_ticket"], "SEC-TRAINING-001")

    def test_wrong_artifact_digest_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["artifact_digest"] = "sha256:" + "b" * 64
        with self.assertRaisesRegex(ValueError, "not bound"):
            self.apply_bundle(bundle=bundle)

    def test_approval_digest_mismatch_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["approvals"][0]["artifact_digest"] = "sha256:" + "b" * 64
        with self.assertRaisesRegex(ValueError, "approval artifact digest"):
            self.apply_bundle(bundle=bundle)

    def test_expired_approval_does_not_suppress(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["approvals"][0]["expires_on"] = "2026-12-05"
        result = self.apply_bundle(bundle=bundle)
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(len(result["findings"]), 1)

    def test_owner_and_reviewer_must_differ(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["approvals"][0]["reviewer"] = bundle["approvals"][0]["owner"]
        with self.assertRaisesRegex(ValueError, "must be different"):
            self.apply_bundle(bundle=bundle)

    def test_missing_ticket_reference_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["approvals"][0]["ticket_ref"] = ""
        with self.assertRaisesRegex(ValueError, "governance fields"):
            self.apply_bundle(bundle=bundle)

    def test_wildcard_approval_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["approvals"][0]["vulnerability_id"] = "*"
        with self.assertRaisesRegex(ValueError, "wildcard"):
            self.apply_bundle(bundle=bundle)

    def test_affected_status_does_not_suppress(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["statements"][0]["status"] = "affected"
        result = self.apply_bundle(bundle=bundle)
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(len(result["findings"]), 1)

    def test_under_investigation_does_not_suppress(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["statements"][0]["status"] = "under_investigation"
        result = self.apply_bundle(bundle=bundle)
        self.assertEqual(result["decision"], "REJECT")

    def test_missing_not_affected_justification_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["statements"][0]["justification"] = "because"
        with self.assertRaisesRegex(ValueError, "justification"):
            self.apply_bundle(bundle=bundle)

    def test_missing_impact_statement_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["statements"][0]["impact_statement"] = ""
        with self.assertRaisesRegex(ValueError, "impact_statement"):
            self.apply_bundle(bundle=bundle)

    def test_duplicate_statement_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["statements"].append(copy.deepcopy(bundle["document"]["statements"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate VEX statement"):
            self.apply_bundle(bundle=bundle)

    def test_missing_package_purl_does_not_suppress(self):
        result = copy.deepcopy(self.result)
        result["findings"][0]["product_purl"] = None
        evaluated = self.apply_bundle(result=result)
        self.assertEqual(evaluated["decision"], "REJECT")
        self.assertEqual(len(evaluated["findings"]), 1)

    def test_vex_evaluation_does_not_change_scanner_severity(self):
        result = self.apply_bundle()
        self.assertEqual(result["vex_suppressed_findings"][0]["severity"], "HIGH")

    def test_evaluator_extracts_package_purl_for_vex_binding(self):
        cdx = {"bomFormat": "CycloneDX", "components": [{"name": "lodash", "version": "4.17.21"}]}
        report = {"Results": [{"Target": "image", "Vulnerabilities": [{
            "VulnerabilityID": VULN, "Severity": "HIGH",
            "PkgIdentifier": {"PURL": PURL}
        }]}]}
        policy = {"blocked_severities": ["HIGH", "CRITICAL"],
                  "denied_licenses": [], "unknown_license_action": "warn"}
        result = evaluate(cdx, report, policy)
        self.assertEqual(result["findings"][0]["product_purl"], PURL)

    def test_policy_cannot_disable_independent_review(self):
        policy = {
            "vex": {
                "accepted_context": "https://openvex.dev/ns/v0.2.0",
                "suppression_status": "not_affected",
                "accepted_justifications": ["vulnerable_code_not_present"],
                "require_independent_reviewer": False,
                "require_ticket_reference": True,
                "require_artifact_digest_binding": True,
            }
        }
        with self.assertRaisesRegex(ValueError, "cannot disable"):
            apply_vex_decisions(copy.deepcopy(self.result), copy.deepcopy(self.bundle),
                                DIGEST, today=date(2026, 12, 6), vex_policy=policy)

    def test_invalid_timestamp_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle["document"]["timestamp"] = "not-a-date"
        with self.assertRaisesRegex(ValueError, "ISO-8601"):
            self.apply_bundle(bundle=bundle)


if __name__ == "__main__":
    unittest.main()
