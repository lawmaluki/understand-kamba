"""Audit local evidence and re-score cached int8 translations without model calls.

Run: venv/Scripts/python.exe eval/research_audit.py
No credentials, private audio, or contributor data are read.
"""
import csv
import gzip
import hashlib
import json
import platform
import random
import re
import subprocess
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sacrebleu
from research_metrics import score_interval, fold_tildes

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'eval/research'


def read_rows(name):
    path = ROOT / 'training/data' / name
    opener = gzip.open if name.endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def datasets():
    clean = read_rows('kam_eng.tsv')
    docs = sorted({r['doc'] for r in clean if r['source'] == 'glotstorybook'})
    held = set(random.Random(1234).sample(docs, 10))
    stories = [dict(r, item_id=f'stories-{i:04d}') for i, r in enumerate(
        [r for r in clean if r['doc'] in held])]
    flores = [dict(r, doc=f'flores-{i:04d}', item_id=f'flores-{i:04d}')
              for i, r in enumerate(read_rows('flores200_devtest.tsv'))]
    return [r for r in clean if r['doc'] not in held], stories, flores


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def line_hash(lines):
    return hashlib.sha256(''.join(x + '\n' for x in lines).encode('utf-8')).hexdigest()


def tokens(s):
    return set(re.findall(r'\w+', unicodedata.normalize('NFC', s).casefold()))


def overlap_flags(tests, train):
    """Either-side token-set Jaccard >= .8, all candidate pairs, no truncation.

    Inverted index safely prunes pairs sharing no tokens; length ratio is an
    upper bound. This is a NEW diagnostic, not the historic unspecified 80% test.
    """
    flags = {}
    for language in ['kam', 'eng']:
        sets = [tokens(r[language]) for r in train]
        index = defaultdict(set)
        for i, words in enumerate(sets):
            for word in words:
                index[word].add(i)
        for row in tests:
            words = tokens(row[language])
            candidates = set().union(*(index[w] for w in words)) if words else set()
            best = None
            for i in candidates:
                other = sets[i]
                if min(len(words), len(other)) < .8 * max(len(words), len(other)):
                    continue
                score = len(words & other) / len(words | other)
                if score >= .8 and (best is None or score > best['jaccard'] or
                                    (score == best['jaccard'] and i < best['candidate_row'])):
                    best = {'language': language, 'jaccard': score, 'candidate_row': i,
                            'candidate_pool': train[i]['audit_pool']}
            if best:
                flags.setdefault(row['item_id'], []).append(best)
    return flags


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clean, stories, flores = datasets()
    opus = read_rows('opus_filtered.tsv.gz')
    pool = [dict(r, audit_pool='clean_train') for r in clean] + [dict(r, audit_pool='opus_candidate') for r in opus]
    flags = overlap_flags(stories + flores, pool)
    write_json(OUT / 'overlap_flags.json', {'method': 'NFC+casefold; Unicode word-token sets; either-side Jaccard >=0.8',
        'scope': '1324 clean training pairs plus ALL 14818 OPUS candidates; final 8890 OPUS subset unavailable',
        'interpretation': 'Conservative candidate overlap; not proof of actual exposure or replication of historical flags',
        'flags': flags})
    report = json.loads((ROOT / 'eval/results/mt_flores_devtest.json').read_text())
    checks = []
    for direction, column in [('en_to_kam', 'kam'), ('kam_to_en', 'eng')]:
        d = report['directions'][direction]
        checks.append({'artifact': direction + ' references', 'pass': line_hash([r[column] for r in flores]) == d['references_sha256']})
        for model, scores in d['tiers']['T0'].items():
            p = ROOT / 'eval/outputs/mt' / f'{model}.{direction}.txt'
            lines = p.read_text(encoding='utf-8').splitlines()
            checks.append({'artifact': p.relative_to(ROOT).as_posix(), 'pass': len(lines) == 1012 and line_hash(lines) == scores['output_sha256']})
    local = json.loads((ROOT / 'eval/results/finetune_nllb_1.3B.json').read_text())
    public = json.loads((OUT / 'public_snapshot/eval_report.json').read_text())
    checks.append({'artifact': 'fine-tuning local/public scores', 'pass': all(local[k] == public[k] for k in ['base', 'finetuned', 'args'])})
    cache_path = ROOT / 'eval/outputs/llm/nllb.json'
    cache = json.loads(cache_path.read_text(encoding='utf-8'))
    results = {'status': 'New offline re-scoring of historical deployed int8 cache; NOT a fresh matched adaptation experiment',
        'model_label': 'lawmaluki/nllb-200-1.3B-kamba-ft-ct2-int8', 'historical_checkpoint_revision': None,
        'cache_sha256': digest(cache_path), 'python': platform.python_version(), 'sacrebleu': sacrebleu.__version__,
        'sampling': 'FLORES first 100 rows, not random; all 91 held-out story rows across 10 documents',
        'inference': '95% percentile bootstrap, 2000 resamples seed1234; story documents resampled as clusters; fixed model and references',
        'results': {}}
    for domain, rows in [('flores100', flores[:100]), ('stories', stories)]:
        for direction, source, reference, cache_key in [('kam_to_en', 'kam', 'eng', 'kam_to_eng'), ('en_to_kam', 'eng', 'kam', 'eng_to_kam')]:
            missing = [r['item_id'] for r in rows if r[source] not in cache[cache_key]]
            if missing:
                raise ValueError(f'Missing predictions: {missing}')
            for tier in (['T0', 'T1'] if direction == 'en_to_kam' else ['T0']):
                transform = fold_tildes if tier == 'T1' else lambda x: x
                for subset, selected in [('all', rows), ('exclude_candidate_overlap', [r for r in rows if r['item_id'] not in flags])]:
                    if not selected:
                        continue
                    stats = score_interval([transform(cache[cache_key][r[source]]) for r in selected],
                        [transform(r[reference]) for r in selected],
                        [r['doc'] for r in selected] if domain == 'stories' else None)
                    results['results'][f'{domain}/{direction}/{tier}/{subset}'] = stats
    write_json(OUT / 'cached_int8_evaluation.json', results)
    inventory = []
    files = set()
    for pattern in ['eval/results/*.json', 'eval/outputs/mt/*.txt', 'eval/outputs/asr/*.tsv',
                    'eval/outputs/tts/*.tsv', 'eval/outputs/llm/*.json', 'training/data/*.tsv',
                    'training/data/*.gz', 'eval/research/public_snapshot/*', 'eval/research/*.py',
                    'eval/research_*.py', 'eval/matched_finetune.py', 'eval/human_study.py',
                    'eval/research_tests/*.py', 'training/finetune_nllb.py', 'training/research_provenance.py',
                    'eval/research/human_study/*', 'eval/research/README.md',
                    'eval/research/cached_int8_evaluation.json', 'eval/research/overlap_flags.json',
                    'eval/research/voice_metadata_summary.json', 'paper/understand_kamba_research.md',
                    'paper/build_research_pdf.py', 'paper/research_figures.py']:
        files.update(ROOT.glob(pattern))
    for p in sorted(files):
        if p.is_file():
            inventory.append({'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size, 'sha256': digest(p)})
    audit = {'generated_utc': datetime.now(timezone.utc).isoformat(),
        'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'working_tree': 'Contains uncommitted changes; individual file hashes identify audited contents',
        'checks': checks, 'inventory': inventory,
        'counts': {'clean_train': len(clean), 'opus_candidates': len(opus), 'stories': len(stories),
                   'story_documents': len({r['doc'] for r in stories}), 'flores': len(flores),
                   'overlap_stories': sum(r['item_id'] in flags for r in stories),
                   'overlap_flores': sum(r['item_id'] in flags for r in flores)},
        'declared_clean_licenses': dict(Counter(r.get('license', 'unknown') for r in clean)),
        'gaps': ['Historical matched base and adapted predictions absent locally and in public snapshot',
                 'Historical base checkpoint revision and training environment absent',
                 'Final selected 8890 OPUS-pair manifest absent',
                 'Root code LICENSE absent; data/model permissions must be tracked separately',
                 'No human ratings collected; pilot kit is prospective',
                 'No controlled filtering ablation or multi-seed training evidence recovered']}
    write_json(OUT / 'artifact_audit.json', audit)
    if not all(c['pass'] for c in checks):
        raise AssertionError('Artifact check failed; inspect artifact_audit.json')
    print(json.dumps({'checks_passed': len(checks), 'files_hashed': len(inventory), 'counts': audit['counts']}, indent=2))
    for k, s in results['results'].items():
        print(k, s['n'], round(s['chrf++'], 2), [round(v, 2) for v in s['ci95']])


if __name__ == '__main__':
    main()
