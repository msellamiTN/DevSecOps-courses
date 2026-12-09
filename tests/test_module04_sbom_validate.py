import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.module_04_sbom_validate import validate_cyclonedx, validate_spdx, validate_hashes


class SbomValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cdx = self.root / "sample.cdx.json"
        self.spdx = self.root / "sample.spdx.json"
        self.cdx.write_text(json.dumps({
            "bomFormat": "CycloneDX",
            "specVersion": "1.6",
            "serialNumber": "urn:uuid:11111111-1111-4111-8111-111111111111",
            "components": [{"name": "demo", "version": "1.0"}],
        }), encoding="utf-8")
        self.spdx.write_text(json.dumps({
            "spdxVersion": "SPDX-2.3",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": "demo-image",
            "dataLicense": "CC0-1.0",
            "documentNamespace": "https://example.invalid/spdx/demo",
            "packages": [{"name": "demo", "SPDXID": "SPDXRef-Package-demo"}],
        }), encoding="utf-8")
        self.manifest = self.root / "sbom.sha256"
        self.write_manifest()

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self):
        lines = []
        for path in (self.cdx, self.spdx):
            lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
        self.manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_valid_cyclonedx(self):
        self.assertEqual(validate_cyclonedx(self.cdx), 1)

    def test_valid_spdx(self):
        self.assertEqual(validate_spdx(self.spdx), 1)

    def test_empty_cyclonedx_inventory_is_rejected(self):
        doc = json.loads(self.cdx.read_text())
        doc["components"] = []
        self.cdx.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            validate_cyclonedx(self.cdx)

    def test_empty_spdx_inventory_is_rejected(self):
        doc = json.loads(self.spdx.read_text())
        doc["packages"] = []
        self.spdx.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            validate_spdx(self.spdx)

    def test_hash_manifest_detects_tampering(self):
        self.cdx.write_text(self.cdx.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            validate_hashes(self.manifest, self.root)

    def test_hash_manifest_requires_explicit_files_when_requested(self):
        self.assertEqual(validate_hashes(self.manifest, self.root, [self.cdx, self.spdx]), 2)
        missing = self.root / "securebank-image.tar"
        with self.assertRaisesRegex(ValueError, "does not contain required file"):
            validate_hashes(self.manifest, self.root, [self.cdx, self.spdx, missing])

    def test_hash_manifest_rejects_path_traversal(self):
        self.manifest.write_text(
            f"{'0' * 64}  ../outside.json\n{'0' * 64}  other.json\n"
        )
        with self.assertRaisesRegex(ValueError, "path escapes"):
            validate_hashes(self.manifest, self.root)


if __name__ == "__main__":
    unittest.main()
