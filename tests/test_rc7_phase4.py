"""Synthetic distribution-to-runtime integrity tests, not host activation."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import build_plugin_bundle as bundle
from verify_installed_bundle import verify


class PluginRuntimeManifest(unittest.TestCase):
    def test_nested_runtime_manifest_verifies_and_detects_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            version = (ROOT/'VERSION').read_text().strip()
            path = root/f'MeuArtigoPlugin-v{version}.zip'
            integrity = bundle.package(ROOT, path)
            with ZipFile(path) as archive:
                archive.extractall(root/'unpacked')
            skill = root/'unpacked'/'meu-artigo'/'skills'/'meu-artigo'
            raw = (skill/'BUNDLE_MANIFEST.json').read_bytes()
            pin = hashlib.sha256(raw).hexdigest()
            self.assertEqual(pin, integrity['nested_manifest_sha256'])
            self.assertEqual(pin, json.loads((root/'PLUGIN_BUILD_RECEIPT.json').read_text())['nested_manifest_sha256'])
            self.assertEqual(verify(skill, expected_version=version, expected_manifest_sha256=pin)['status'], 'PASS')
            self.assertEqual(verify(skill, expected_version=version, expected_manifest_sha256=pin)['activation_identity'], 'UNKNOWN')
            with (skill/'SKILL.md').open('a') as stream:
                stream.write('\nSynthetic mutation\n')
            self.assertEqual(verify(skill, expected_version=version, expected_manifest_sha256=pin)['status'], 'FAIL')

    def test_legacy_archive_does_not_gain_runtime_attestation(self):
        # A missing runtime manifest must stay a hard failure, even though
        # a historical outer archive could pass its original checksum format.
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(verify(Path(directory))['reason'], 'BUNDLE_MANIFEST_NOT_INSTALLED')


if __name__ == '__main__':
    unittest.main()
