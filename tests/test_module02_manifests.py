from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Module02ManifestTests(unittest.TestCase):
    def test_hardened_dockerfile_pins_base_and_runs_non_root(self):
        dockerfile = (ROOT / "labs/L02-02-container-hardening/solution/Dockerfile").read_text()
        self.assertIn("python:3.12-slim@sha256:", dockerfile)
        self.assertIn("USER 10001:10001", dockerfile)
        self.assertIn("HEALTHCHECK", dockerfile)
        self.assertNotIn("USER root", dockerfile)

    def test_kubernetes_workload_has_restrictive_security_context(self):
        manifest = (ROOT / "labs/L02-03-iac-security/solution/kubernetes/deployment.yaml").read_text()
        for required in (
            "runAsNonRoot: true",
            "runAsUser: 10001",
            "seccompProfile:",
            "type: RuntimeDefault",
            "allowPrivilegeEscalation: false",
            "readOnlyRootFilesystem: true",
            "privileged: false",
            "drop:",
            "- ALL",
            "automountServiceAccountToken: false",
            "requests:",
            "limits:",
        ):
            with self.subTest(required=required):
                self.assertIn(required, manifest)

    def test_terraform_ingress_is_private_and_egress_is_restricted(self):
        config = (ROOT / "labs/L02-03-iac-security/solution/terraform/main.tf").read_text()
        self.assertIn('cidr_blocks = ["10.20.0.0/16"]', config)
        self.assertNotIn('cidr_blocks = ["0.0.0.0/0"]', config)
        self.assertIn('from_port   = 8080', config)
        self.assertIn('to_port     = 8080', config)

    def test_starter_manifests_remain_intentionally_insecure(self):
        dockerfile = (ROOT / "labs/L02-02-container-hardening/starter/Dockerfile").read_text()
        deployment = (ROOT / "labs/L02-03-iac-security/starter/kubernetes/deployment.yaml").read_text()
        terraform = (ROOT / "labs/L02-03-iac-security/starter/terraform/main.tf").read_text()
        self.assertNotIn("USER ", dockerfile)
        self.assertIn("privileged: true", deployment)
        self.assertIn('cidr_blocks = ["0.0.0.0/0"]', terraform)


if __name__ == "__main__":
    unittest.main()
