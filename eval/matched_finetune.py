"""Recover matched predictions without retraining, then estimate paired effects.

GPU generation is opt-in; scoring is offline. See eval/research/README.md.
Full immutable Hub revisions are required for a newly generated comparison.
"""
import argparse
import gc
import json
import re
import sys
from pathlib import Path
from research_audit import ROOT, datasets, write_json
from research_metrics import score_interval, fold_tildes

sys.path.insert(0, str(ROOT))
from training.research_provenance import fingerprint, environment, file_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'eval/research/matched')
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--base', default='facebook/nllb-200-distilled-1.3B')
    parser.add_argument('--adapted', default='lawmaluki/nllb-200-1.3B-kamba-ft')
    parser.add_argument('--base-revision')
    parser.add_argument('--adapted-revision')
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cuda')
    parser.add_argument('--batch-size', type=int, default=16)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error('batch-size must be positive')
    _, stories, flores = datasets()
    tests = {'stories': stories, 'flores_devtest': flores}
    test_hash = fingerprint(tests)
    if args.generate:
        if not all(re.fullmatch(r'[0-9a-f]{40}', rev or '') for rev in [args.base_revision, args.adapted_revision]):
            parser.error('Generation requires full 40-character base and adapted revisions')
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        from app.translate import nllb_generate
        from app.config import settings
        settings.nllb_num_beams = 5
        if args.device == 'cuda' and not torch.cuda.is_available():
            parser.error('CUDA unavailable in this Python environment. Use a CUDA-enabled GPU runtime or explicitly choose --device cpu.')
        args.out.mkdir(parents=True, exist_ok=True)
        for name, model_id, revision in [('base', args.base, args.base_revision), ('adapted', args.adapted, args.adapted_revision)]:
            path = args.out / f'{name}_predictions.json'
            provenance = {'model': model_id, 'revision': revision, 'tests_sha256': test_hash,
                'environment': environment(), 'device': args.device, 'dtype': 'float32',
                'batch_size': args.batch_size, 'beams': 5, 'no_repeat_ngram_size': 4,
                'max_new_tokens': '2 * padded batch input length + 16', 'sentence_splitting': False,
                'decoder_sha256': file_hash(ROOT / 'app/translate.py')}
            old = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
            if old and old.get('provenance') != provenance:
                raise ValueError(f'{path}: incompatible existing run; choose a new --out directory')
            output = old or {'provenance': provenance, 'tests': tests, 'outputs': {}}
            tok = AutoTokenizer.from_pretrained(model_id, revision=revision)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_id, revision=revision, dtype=torch.float32).to(args.device).eval()
            model.generation_config.max_length = None
            for domain, rows in tests.items():
                for direction, column, sl, tl in [('kam_to_en', 'kam', 'kam_Latn', 'eng_Latn'), ('en_to_kam', 'eng', 'eng_Latn', 'kam_Latn')]:
                    key = f'{domain}/{direction}'
                    predictions = output['outputs'].setdefault(key, [])
                    if len(predictions) > len(rows) or (len(predictions) != len(rows) and len(predictions) % args.batch_size):
                        raise ValueError(f'{key}: invalid checkpoint boundary')
                    for start in range(len(predictions), len(rows), args.batch_size):
                        predictions.extend(nllb_generate(model, tok, [r[column] for r in rows[start:start + args.batch_size]], sl, tl, device=args.device))
                        write_json(path, output)
                        print(name, key, len(predictions), '/', len(rows), flush=True)
            del model, tok
            gc.collect()
            if args.device == 'cuda':
                torch.cuda.empty_cache()
    paths = [args.out / f'{name}_predictions.json' for name in ['base', 'adapted']]
    if not all(p.exists() for p in paths):
        parser.error('Matched predictions absent. Generate both models in a suitable runtime first; see README.')
    base, adapted = [json.loads(p.read_text(encoding='utf-8')) for p in paths]
    for data in [base, adapted]:
        if data['provenance']['tests_sha256'] != test_hash or fingerprint(data['tests']) != test_hash:
            raise ValueError('Test content/order mismatch')
    for field in ['environment', 'device', 'dtype', 'batch_size', 'beams', 'no_repeat_ngram_size',
                  'max_new_tokens', 'sentence_splitting', 'decoder_sha256']:
        if base['provenance'][field] != adapted['provenance'][field]:
            raise ValueError(f'Unmatched protocol: {field}')
    flags = json.loads((ROOT / 'eval/research/overlap_flags.json').read_text())['flags']
    results = {}
    for domain, rows in tests.items():
        for direction, ref in [('kam_to_en', 'eng'), ('en_to_kam', 'kam')]:
            key = f'{domain}/{direction}'
            if any(len(d['outputs'].get(key, [])) != len(rows) for d in [base, adapted]):
                raise ValueError(f'Incomplete predictions: {key}')
            for tier in ['T0', 'T1'] if direction == 'en_to_kam' else ['T0']:
                transform = fold_tildes if tier == 'T1' else lambda s: s
                for subset in ['all', 'exclude_candidate_overlap']:
                    indices = [i for i, r in enumerate(rows) if subset == 'all' or r['item_id'] not in flags]
                    results[f'{key}/{tier}/{subset}'] = score_interval(
                        [transform(adapted['outputs'][key][i]) for i in indices],
                        [transform(rows[i][ref]) for i in indices],
                        groups=[rows[i]['doc'] for i in indices] if domain == 'stories' else None,
                        baseline=[transform(base['outputs'][key][i]) for i in indices])
    write_json(args.out / 'paired_evaluation.json', {'status': 'New matched checkpoint comparison; not historical-run reconstruction',
        'base_provenance': base['provenance'], 'adapted_provenance': adapted['provenance'],
        'prediction_hashes': [file_hash(p) for p in paths],
        'interpretation': 'Adapted minus base, paired 95% percentile intervals; story-cluster bootstrap. No training-seed uncertainty or ablation inference.',
        'results': results})
    print('Saved paired_evaluation.json')


if __name__ == '__main__':
    main()
