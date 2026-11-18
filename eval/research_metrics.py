"""Offline chrF++ uncertainty; sentence or document-cluster paired resampling.

Uses sacrebleu 2.6.0's sufficient statistics (checked against corpus_score).
Intervals describe test sampling conditional on these checkpoints, not training variance.
"""
import unicodedata
import numpy as np
from sacrebleu.metrics import CHRF


def fold_tildes(text):
    return unicodedata.normalize('NFC', ''.join(
        c for c in unicodedata.normalize('NFD', text) if c != '\u0303'))


def score_interval(hypotheses, references, groups=None, baseline=None, resamples=2000, seed=1234):
    if not references or len(hypotheses) != len(references):
        raise ValueError('Nonempty, aligned hypotheses and references required')
    if baseline is not None and len(baseline) != len(references):
        raise ValueError('Baseline length mismatch')
    metric = CHRF(word_order=2)
    stats = np.asarray(metric._extract_corpus_statistics(hypotheses, [references]), dtype=np.float64)
    def score(s):
        return metric._compute_score_from_stats(s.tolist()).score
    point = score(stats.sum(axis=0))
    assert abs(point - metric.corpus_score(hypotheses, [references]).score) < 1e-9
    base = None if baseline is None else np.asarray(
        metric._extract_corpus_statistics(baseline, [references]), dtype=np.float64)
    groups = list(range(len(references))) if groups is None else groups
    if len(groups) != len(references):
        raise ValueError('Group length mismatch')
    units = list(dict.fromkeys(groups))
    aggregated = np.asarray([stats[[i for i, g in enumerate(groups) if g == u]].sum(axis=0) for u in units])
    base_aggregated = None if base is None else np.asarray([
        base[[i for i, g in enumerate(groups) if g == u]].sum(axis=0) for u in units])
    rng = np.random.default_rng(seed)
    scores, deltas = [], []
    for _ in range(resamples):
        indices = rng.integers(0, len(units), size=len(units))
        s = score(aggregated[indices].sum(axis=0))
        scores.append(s)
        if base is not None:
            deltas.append(s - score(base_aggregated[indices].sum(axis=0)))
    result = {'n': len(references), 'units': len(units), 'chrf++': point,
              'ci95': np.percentile(scores, [2.5, 97.5]).tolist(),
              'signature': str(metric.get_signature()), 'resamples': resamples, 'seed': seed}
    if base is not None:
        result.update({'base_chrf++': score(base.sum(axis=0)),
                       'delta': point - score(base.sum(axis=0)),
                       'delta_ci95': np.percentile(deltas, [2.5, 97.5]).tolist()})
    return result
