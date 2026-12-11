"""Check the exact plugin-only exception without weakening legacy corpus isolation."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_skill_bundle import list_sources
from build_plugin_bundle import source_payload

class QuantitativePluginBoundary(unittest.TestCase):
    def test_only_quantitative_catalog_in_plugin(self):
        self.assertFalse(any(p.relative_to(ROOT).as_posix().startswith("knowledge/") for p in list_sources(ROOT)))
        payload=source_payload(ROOT)
        self.assertEqual([p for p in payload if p.startswith("knowledge/")], ["knowledge/quantitative/sources.json"])
        self.assertFalse(any(p.lower().endswith(".pdf") for p in payload))
