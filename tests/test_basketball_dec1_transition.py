"""Full consumer proof using the exact retained December catalog transition."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import unittest
from scripts import basketball_catalog_transition as t
from scripts.snapshot_semantic_guards import validate_change
from tests import test_full_private_snapshot as full

FIXTURES = Path(__file__).parent / 'fixtures/basketball-catalog-dec1'
NOW = datetime(2026, 12, 28, 15, tzinfo=timezone.utc)


class DecemberConsumerTransitionTests(unittest.TestCase):
    def setUp(self):
        self.old, self.new, self.catalog = [json.loads((FIXTURES / n).read_text())
            for n in ('before.json', 'after.json', 'catalog.json')]

    def fixture(self, old=None, new=None, catalog=None):
        f = full.FullSnapshotTests()
        f.setUp()
        self.addCleanup(f.temp.cleanup)
        for path, before, after in [(t.PATH, self.old if old is None else old,
                                     self.new if new is None else new),
                                    (t.CATALOG, self.catalog if catalog is None else catalog, self.catalog)]:
            (f.previous / path).write_text(json.dumps(before))
            raw = json.dumps(after).encode()
            (f.bundle / path).write_bytes(raw)
            f.manifest['files'][path] = hashlib.sha256(raw).hexdigest()
        f.save_previous()
        f.save_manifest()
        return f

    def test_exact_transition_passes_full_consumer_without_touching_inputs(self):
        with self.assertRaises(ValueError):
            validate_change(self.old, self.new, now=NOW)
        f = self.fixture()
        before, candidate = full.snapshot(f.previous), full.snapshot(f.bundle)
        f.prepare(now=NOW)
        self.assertEqual(self.new, json.loads((f.preview / t.PATH).read_text()))
        self.assertEqual(before, full.snapshot(f.previous))
        self.assertEqual(candidate, full.snapshot(f.bundle))

    def test_freshened_clocks_holds_or_evidence_are_rejected_at_consumer(self):
        for key, value in [('generated_at', '2026-12-28T12:00:00Z'), ('screening_date', '2026-12-28'),
                           ('collection_paused', False), ('stale', False), ('verified_u18', []),
                           ('source_observation_times', {}), ('new_field', 'unreviewed')]:
            with self.subTest(key=key):
                candidate = deepcopy(self.new)
                candidate[key] = value
                f = self.fixture(new=candidate)
                with self.assertRaises(ValueError):
                    f.prepare(now=NOW)
                self.assertFalse(f.preview.exists())

    def test_private_candidate_cannot_authorize_its_own_catalog(self):
        catalog = deepcopy(self.catalog)
        catalog['menu_version'] = '11.13.26'
        f = self.fixture(catalog=catalog)
        with self.assertRaises(ValueError):
            f.prepare(now=NOW)
        self.assertFalse(f.preview.exists())

    def test_exact_catalog_content_is_required_but_its_polling_time_is_not_evidence(self):
        catalog = deepcopy(self.catalog)
        catalog['generated_at'] = '2026-12-27T00:00:00Z'
        self.assertEqual(self.new, t.proven_candidate(self.old, self.new, catalog))
        for key, value in [('sha256', 'unreviewed'), ('sections', []), ('menu_version', '12.2.26')]:
            bad = deepcopy(catalog)
            bad[key] = value
            self.assertIsNone(t.proven_candidate(self.old, self.new, bad))

