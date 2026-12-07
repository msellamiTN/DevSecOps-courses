"""Tests for all Linux Foundation-style self-practice lab graders."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ALL_LABS = [
    "L00-01-workstation-readiness",
    "L00-02-threat-modeling",
    "L00-03-secure-git",
    "L00-04-container-fil-rouge",
    "L01-01-vault-deployment",
    "L01-02-vault-approle-policy",
    "L01-03-vault-app-integration",
    "L01-04-dynamic-secrets",
    "L02-01-container-scanning",
    "L02-02-container-hardening",
    "L02-03-iac-security",
    "L02-04-scan-exceptions",
    "L03-01-sast-semgrep",
    "L03-02-dependency-sca",
    "L03-03-dast-zap",
    "L03-04-findings-triage-asvs",
    "L04-01-sbom-engineering",
    "L04-02-cosign-signing",
    "L04-03-provenance-attestations",
    "L04-04-kubernetes-promotion-admission",
    "L05-01-secure-pipeline",
    "L05-02-securebank-capstone",
    "L05-03-evidence-pack",
    "L05-04-policies-as-code",
    "L06-01-agent-code-gates",
    "L06-02-agent-identity",
    "L06-03-tool-gateway",
    "L06-04-ai-supply-chain",
]


class LabPracticeGraderTests(unittest.TestCase):
    def test_all_labs_have_practice_and_grader_and_fail_empty(self) -> None:
        for lab in ALL_LABS:
            with self.subTest(lab=lab):
                lab_dir = ROOT / "labs" / lab
                self.assertTrue((lab_dir / "practice" / "README.md").is_file(), f"Missing practice/README.md in {lab}")
                verify = lab_dir / "validation" / "verify.py"
                self.assertTrue(verify.is_file(), f"Missing validation/verify.py in {lab}")
                proc = subprocess.run([sys.executable, str(verify), "--target", "practice"], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 1, f"Empty practice/ unexpectedly passed in {lab}: {proc.stdout}")
                self.assertIn("LAB SCORE:", proc.stdout)

    def test_l00_02_grader_accepts_complete_and_rejects_incomplete(self) -> None:
        verify = ROOT / "labs" / "L00-02-threat-modeling" / "validation" / "verify.py"
        ok = subprocess.run([sys.executable, str(verify), "--target", "fixtures/securebank-threat-model.json"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = subprocess.run([sys.executable, str(verify), "--target", "fixtures/incomplete-threat-model.json"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, bad.stdout)

    def test_l02_02_grader_accepts_solution_and_rejects_starter(self) -> None:
        verify = ROOT / "labs" / "L02-02-container-hardening" / "validation" / "verify.py"
        ok = subprocess.run([sys.executable, str(verify), "--target", "solution"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = subprocess.run([sys.executable, str(verify), "--target", "starter"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, bad.stdout)

    def test_l02_03_grader_accepts_solution_and_rejects_starter(self) -> None:
        verify = ROOT / "labs" / "L02-03-iac-security" / "validation" / "verify.py"
        ok = subprocess.run([sys.executable, str(verify), "--target", "solution"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = subprocess.run([sys.executable, str(verify), "--target", "starter"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, bad.stdout)

    def test_l05_01_grader_accepts_secure_and_rejects_insecure(self) -> None:
        lab_dir = ROOT / "labs" / "L05-01-secure-pipeline"
        verify = lab_dir / "validation" / "verify.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            shutil.copy2(lab_dir / "fixtures" / "secure-pipeline.yml", tmp_path / "secure-pipeline.yml")
            ok = subprocess.run([sys.executable, str(verify), "--target", str(tmp_path)], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stdout)

            shutil.copy2(lab_dir / "starter" / "insecure-pipeline.yml", tmp_path / "secure-pipeline.yml")
            bad = subprocess.run([sys.executable, str(verify), "--target", str(tmp_path)], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1, bad.stdout)


if __name__ == "__main__":
    unittest.main()
