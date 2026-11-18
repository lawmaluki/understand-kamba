"""Focused checks for statistical pairing, cache identity and study blinding.

Synthetic strings are unit fixtures only; no invented study ratings are produced.
"""
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path
import numpy as np
from sacrebleu.metrics import CHRF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'eval'))
from research_metrics import score_interval
from training.research_provenance import fingerprint, read_cache, write_json


class ResearchChecks(unittest.TestCase):
    def test_identical_systems_have_zero_paired_delta(self):
        ref = ['the cat is here', 'a long road', 'sun rises']
        hyp = ['the cat is there', 'a road', 'sun rises']
        result = score_interval(hyp, ref, groups=['a', 'a', 'b'], baseline=hyp, resamples=50)
        self.assertEqual(result['delta'], 0)
        self.assertEqual(result['delta_ci95'], [0, 0])
        self.assertEqual(result['units'], 2)

    def test_cluster_intervals_match_explicit_corpus_resampling(self):
        refs = ['a cat', 'the long road', 'sun and rain']
        hyps = ['a dog', 'the long road', 'rain']
        actual = score_interval(hyps, refs, groups=[0, 0, 1], resamples=40)
        rng = np.random.default_rng(1234)
        clusters = [[0, 1], [2]]
        scores = []
        metric = CHRF(word_order=2)
        for _ in range(40):
            ids = [i for g in rng.integers(0, 2, 2) for i in clusters[g]]
            scores.append(metric.corpus_score([hyps[i] for i in ids], [[refs[i] for i in ids]]).score)
        np.testing.assert_allclose(actual['ci95'], np.percentile(scores, [2.5, 97.5]), atol=1e-10)

    def test_bad_alignment_is_rejected(self):
        with self.assertRaises(ValueError):
            score_interval(['a'], ['a', 'b'])

    def test_cache_rejects_legacy_and_changed_identity(self):
        temp_root = ROOT / 'tmp/research-tests'
        temp_root.mkdir(parents=True, exist_ok=True)
        path = temp_root / 'cache-unit-fixture.json'
        try:
            write_json(path, {'score': 42})
            self.assertIsNone(read_cache(path, 'expected'))
            identity = fingerprint({'revision': 'a', 'data': [1, 2]})
            write_json(path, {'fingerprint': identity, 'outputs': ['x']})
            self.assertIsNotNone(read_cache(path, identity))
            self.assertIsNone(read_cache(path, fingerprint({'revision': 'b', 'data': [1, 2]})))
        finally:
            path.unlink(missing_ok=True)

    def test_study_is_balanced_blinded_and_unrated(self):
        folder = ROOT / 'eval/research/human_study'
        data = json.loads((folder / 'coordinator_manifest.json').read_text(encoding='utf-8'))
        items = data['items']
        self.assertEqual(len({r['source_item_id'] for r in items}), 60)
        self.assertEqual(set(Counter((r['domain'], r['direction']) for r in items).values()), {15})
        orders = []
        for i in range(1, 4):
            text = (folder / f'reviewer_R{i:02d}.html').read_text(encoding='utf-8')
            ids = re.findall(r'<section data-id="([^"]+)"', text)
            self.assertEqual(set(ids), {r['id'] for r in items})
            self.assertEqual(len(ids), 60)
            self.assertNotIn(data['system'], text)
            self.assertNotIn('data-field="adequacy" value=', text)
            self.assertNotIn('<option selected', text)
            orders.append(ids)
        self.assertEqual(len({tuple(o) for o in orders}), 3)


if __name__ == '__main__':
    unittest.main()
