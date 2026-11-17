"""
Fine-tune NLLB-200 for English <-> Kikamba with LoRA, using only existing data,
and compare it with the untouched model. Meant for a free 16 GB GPU (Kaggle or
Colab T4); see training/finetune_kaggle.ipynb.

Steps
  1. Data: the clean human pairs (training/data/kam_eng.tsv) and the filtered
     OPUS-NLLB pairs (training/data/opus_filtered.tsv.gz). 10 whole stories are
     held out as an everyday test set; FLORES-200 devtest is the second test set.
     Optional --mined-file adds a separate experimental mined source, training rows only.
  2. Alignment filter: the base model scores every OPUS pair in both directions
     (dual conditional cross-entropy, Junczys-Dowmunt 2018); the worst-matched
     pairs are dropped.
  3. LoRA fine-tuning on both directions at once; clean pairs are repeated.
  4. Evaluation: base vs fine-tuned, chrF++ on both test sets and both directions,
     decoding exactly as the app does (app/translate.py: beam 5, no-repeat 4).
  5. The merged model is saved to --out, ready to upload to the Hugging Face Hub.

    python training/finetune_nllb.py --model facebook/nllb-200-distilled-1.3B --out nllb-kam-ft
"""
import argparse
import json
import os
import random
import sys
import time

import torch

# Less fragmentation on a 16 GB GPU; must be set before CUDA is first used.
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
os.environ.setdefault("DISABLE_SAFETENSORS_CONVERSION", "1")

from training.translation_data import load_data, load_back_translation, load_mined_supplement
from training.translation_evaluation import evaluate
from training.research_provenance import fingerprint, file_hash, environment, write_json, read_cache

KAM, ENG = "kam_Latn", "eng_Latn"
SEED = 1234
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- alignment scoring

@torch.no_grad()
def pair_losses(model, tok, pairs, src_lang, tgt_lang, batch=8):
    """Mean per-token cross-entropy of target given source, per pair.

    Labels are not passed to the model (it would compute a full-vocabulary fp32 loss
    for the whole batch at once, which does not fit a 16 GB GPU); the loss is
    computed here, one sentence at a time, from fp16 logits."""
    from transformers.models.m2m_100.modeling_m2m_100 import shift_tokens_right

    out = [0.0] * len(pairs)
    tok.src_lang, tok.tgt_lang = src_lang, tgt_lang
    order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][0]) + len(pairs[i][1]))  # less padding
    for b in range(0, len(order), batch):
        idx = order[b:b + batch]
        enc = tok([pairs[i][0] for i in idx], text_target=[pairs[i][1] for i in idx], return_tensors="pt",
                  padding=True, truncation=True, max_length=128).to(DEVICE)
        labels = enc["labels"]
        dec_in = shift_tokens_right(labels, tok.pad_token_id, model.config.decoder_start_token_id)
        with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE == "cuda"):
            logits = model(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"],
                           decoder_input_ids=dec_in).logits
        for j, i in enumerate(idx):
            keep = labels[j] != tok.pad_token_id
            nll = torch.nn.functional.cross_entropy(logits[j][keep].float(), labels[j][keep])
            out[i] = nll.item()
        del logits
    return out


def filter_by_alignment(model, tok, opus, keep_frac):
    """Dual conditional cross-entropy: keep pairs that translate well in BOTH directions
    and about equally well (a big gap means one side has content the other lacks)."""
    k2e = pair_losses(model, tok, opus, KAM, ENG)
    e2k = pair_losses(model, tok, [(e, k) for k, e in opus], ENG, KAM)
    score = [abs(a - b) + 0.5 * (a + b) for a, b in zip(k2e, e2k)]
    order = sorted(range(len(opus)), key=lambda i: score[i])
    kept = [opus[i] for i in order[:int(len(opus) * keep_frac)]]
    log(f"alignment filter kept {len(kept):,}/{len(opus):,} OPUS pairs")
    return kept


# ---------------------------------------------------------------- training

class PairDataset(torch.utils.data.Dataset):
    """Each (kam, eng) pair becomes two examples, one per direction. `one_way` adds single-direction
    examples (source, target, src_lang, tgt_lang), used for back-translated pairs."""

    def __init__(self, tok, pairs, max_len=128, one_way=()):
        self.items = []
        examples = [ex for kam, eng in pairs for ex in ((kam, eng, KAM, ENG), (eng, kam, ENG, KAM))] + list(one_way)
        for s, t, sl, tl in examples:
            tok.src_lang, tok.tgt_lang = sl, tl
            self.items.append(tok(s, text_target=t, truncation=True, max_length=max_len))
        random.Random(SEED).shuffle(self.items)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def Progress():
    """Prints a plain progress line (step, loss, time left) every ~2% of training,
    readable in a notebook where the tqdm bar is hidden."""
    from transformers import TrainerCallback

    class _Progress(TrainerCallback):
        def on_train_begin(self, args, state, control, **kw):
            self.t0, self.every, self.loss = time.time(), max(1, state.max_steps // 50), ""

        def on_log(self, args, state, control, logs=None, **kw):
            self.loss = round((logs or {}).get("loss", self.loss or 0), 3) if logs and "loss" in logs else self.loss

        def on_step_end(self, args, state, control, **kw):
            if state.global_step % self.every and state.global_step != state.max_steps:
                return
            done = state.global_step / max(1, state.max_steps)
            left = (time.time() - self.t0) / max(done, 1e-9) * (1 - done)
            log(f"training {state.global_step}/{state.max_steps} ({done:.0%})  loss {self.loss}  ~{left / 60:.0f} min left")

    return _Progress()


def train(model, tok, pairs, args, one_way=()):
    from peft import LoraConfig, get_peft_model
    from transformers import DataCollatorForSeq2Seq, Seq2SeqTrainer, Seq2SeqTrainingArguments

    if DEVICE == "cuda":
        torch.cuda.empty_cache()  # release what the scoring/evaluation steps left behind
    model = get_peft_model(model, LoraConfig(
        r=args.lora_r, lora_alpha=2 * args.lora_r, lora_dropout=0.05, task_type="SEQ_2_SEQ_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "out_proj", "fc1", "fc2"]))
    model.print_trainable_parameters()
    data = PairDataset(tok, pairs, one_way=one_way)
    log(f"training on {len(data):,} examples ({len(pairs):,} pairs x 2 directions + {len(one_way):,} back-translated)")
    steps = -(-len(data) // (args.batch * args.grad_accum)) * args.epochs
    warmup = max(1, int(0.05 * (args.max_steps if args.max_steps > 0 else steps)))  # int: works on transformers 4 and 5
    trainer = Seq2SeqTrainer(
        model=model,
        args=Seq2SeqTrainingArguments(
            output_dir=os.path.join(args.out, "checkpoints"), per_device_train_batch_size=args.batch,
            gradient_accumulation_steps=args.grad_accum, learning_rate=args.lr, num_train_epochs=args.epochs,
            warmup_steps=warmup, lr_scheduler_type="cosine", fp16=DEVICE == "cuda", max_steps=args.max_steps, logging_steps=10, disable_tqdm=True, save_strategy="no",
            report_to=[], seed=SEED),
        train_dataset=data,
        data_collator=DataCollatorForSeq2Seq(tok, model=model, padding=True),
        callbacks=[Progress()],
    )
    trainer.train()
    return model.merge_and_unload()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="facebook/nllb-200-distilled-1.3B")
    ap.add_argument("--revision", default="main", help="prefer an immutable Hub commit for the base model")
    ap.add_argument("--out", default="nllb-kam-ft")
    ap.add_argument("--keep-frac", type=float, default=0.6, help="share of OPUS pairs kept by the alignment filter")
    ap.add_argument("--clean-repeat", type=int, default=3, help="how often the clean human pairs are repeated")
    ap.add_argument("--test-stories", type=int, default=10)
    ap.add_argument("--epochs", type=float, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=8)  # effective batch 32
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--skip-base-eval", action="store_true")
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--smoke", action="store_true", help="tiny run on CPU to check the pipeline works")
    ap.add_argument("--bt-file", help="TSV with columns kam, eng: real Kikamba sentences and their machine English "
                                      "(back-translation); trained in the English -> Kikamba direction only")
    ap.add_argument("--bt-max", type=int, default=40000, help="use at most this many back-translated pairs")
    ap.add_argument("--mined-file", help="Optional checksummed supplemental mined TSV.gz; never treated as clean human data")
    ap.add_argument("--mined-keep-frac", type=float, default=0.6, help="Fraction of supplemental mined pairs retained by model alignment")
    args = ap.parse_args()
    if not 0 < args.mined_keep_frac <= 1: ap.error("--mined-keep-frac must be in (0, 1]")

    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    random.seed(SEED)
    torch.manual_seed(SEED)
    os.makedirs(args.out, exist_ok=True)
    clean_train, opus, story_test, flores_test = load_data(args.test_stories)
    mined, mined_info = load_mined_supplement(args.mined_file, clean_train + opus + story_test + flores_test, log=log)
    log(f"clean train {len(clean_train)}, OPUS {len(opus):,}, story test {len(story_test)}, FLORES devtest {len(flores_test)}")
    if args.smoke:
        clean_train, opus, story_test, flores_test = clean_train[:8], opus[:16], story_test[:3], flores_test[:3]
        mined = mined[:8]
        args.max_steps = 2
    tests = {"stories": story_test, "flores_devtest": flores_test}

    model = AutoModelForSeq2SeqLM.from_pretrained(args.model, revision=args.revision).to(DEVICE)
    tok = AutoTokenizer.from_pretrained(args.model, revision=getattr(model.config, '_commit_hash', None) or args.revision)
    model.generation_config.max_length = None  # the app sets max_new_tokens; silences a warning per batch

    from app.config import settings
    from datetime import datetime, timezone
    provenance = {'generated_utc': datetime.now(timezone.utc).isoformat(),
        'environment': environment(), 'device': DEVICE,
        'gpu': torch.cuda.get_device_name() if DEVICE == 'cuda' else None,
        'model': args.model, 'requested_revision': args.revision,
        'resolved_revision': getattr(model.config, '_commit_hash', None),
        'tests_sha256': fingerprint(tests),
        'data_sha256': {name: file_hash(os.path.join(HERE, 'data', name)) for name in
            ['kam_eng.tsv', 'flores200_devtest.tsv', 'opus_filtered.tsv.gz']},
        'script_sha256': file_hash(__file__),
        'pipeline_sha256': {name: file_hash(os.path.join(HERE, name)) for name in
            ['translation_data.py', 'translation_evaluation.py', 'research_provenance.py']},
        'decoder_sha256': file_hash(os.path.join(REPO, 'app', 'translate.py')),
        'decoding': {'num_beams': settings.nllb_num_beams, 'no_repeat_ngram_size': 4,
            'max_new_tokens': '2 * padded batch input length + 16', 'batch_size': 16,
            'sentence_splitting': False}, 'seed': SEED}
    cache_identity = {k: provenance[k] for k in ['model', 'resolved_revision', 'tests_sha256',
        'decoder_sha256', 'script_sha256', 'pipeline_sha256', 'decoding', 'environment', 'device']}
    # A local directory has no immutable Hub revision: never reuse its caches.
    cache_allowed = bool(provenance['resolved_revision']) and not args.smoke
    base_fingerprint = fingerprint(cache_identity)
    provenance["mined_supplement"] = mined_info
    provenance["expansion_common_sha256"] = file_hash(os.path.join(HERE, "expansion", "common.py"))
    report = {"args": vars(args), 'provenance': provenance}
    base_path = os.path.join(args.out, "base_scores.json")
    base_outputs_path = os.path.join(args.out, 'base_outputs.json')
    cached_base = read_cache(base_outputs_path, base_fingerprint) if cache_allowed else None
    base_outputs = {}
    if not args.skip_base_eval:
        if cached_base and all(len(cached_base.get('outputs', {}).get(f'{name}/{direction}', [])) == len(pairs)
                for name, pairs in tests.items() for direction in ['kam_to_en', 'en_to_kam']):
            report['base'], base_outputs = cached_base['scores'], cached_base['outputs']
            log('Loaded fingerprint-validated baseline predictions')
        else:
            report['base'], base_outputs = evaluate(model, tok, tests, 'base', device=DEVICE, log=log)
            write_json(base_outputs_path, {'fingerprint': base_fingerprint, 'tests': tests,
                'scores': report['base'], 'outputs': base_outputs, 'provenance': provenance})
        write_json(base_path, report['base'])
    kept_path = os.path.join(args.out, f"opus_kept_{args.keep_frac}.json")
    kept_identity = fingerprint({'base': cache_identity, 'opus': fingerprint(opus),
        'keep_frac': args.keep_frac, 'filter_code': file_hash(__file__)})
    kept_meta_path = kept_path + '.metadata.json'
    kept_metadata = read_cache(kept_meta_path, kept_identity) if cache_allowed else None
    if os.path.exists(kept_path) and kept_metadata and kept_metadata.get('sha256') == file_hash(kept_path):
        opus_kept = [tuple(p) for p in json.load(open(kept_path, encoding="utf-8"))]
        log(f"filtered OPUS pairs loaded from {kept_path} ({len(opus_kept):,})")
    else:
        opus_kept = filter_by_alignment(model, tok, opus, args.keep_frac)
        json.dump(opus_kept, open(kept_path, "w", encoding="utf-8"), ensure_ascii=False)
        write_json(kept_meta_path, {'fingerprint': kept_identity, 'sha256': file_hash(kept_path)})
    mined_kept = filter_by_alignment(model, tok, mined, args.mined_keep_frac) if mined else []
    log(f"Additional mined pairs retained: {len(mined_kept):,}/{len(mined):,}; human review status: unreviewed")
    report["training_data_counts"] = {"clean_unique_before_repeat": len(clean_train),
        "opus_after_alignment": len(opus_kept), "supplement_before_alignment": len(mined),
        "supplement_after_alignment": len(mined_kept)}
    one_way = load_back_translation(args, story_test + flores_test, log=log)
    write_json(os.path.join(args.out, 'training_manifest.json'), {
        'clean_pairs': clean_train, 'selected_opus_pairs': opus_kept, 'one_way': one_way,
        'selected_supplemental_mined_pairs': mined_kept, 'supplement_provenance': mined_info,
        'clean_repeat': args.clean_repeat, 'tests': tests,
        'note': 'Contains licensed source text; review source-specific permissions before redistribution.'})
    model = train(model, tok, clean_train * args.clean_repeat + opus_kept + mined_kept, args, one_way=one_way)
    report["finetuned"], outputs = evaluate(model, tok, tests, "fine-tuned", device=DEVICE, log=log)

    model.save_pretrained(args.out)
    tok.save_pretrained(args.out)
    with open(os.path.join(args.out, "eval_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    with open(os.path.join(args.out, "test_outputs.json"), "w", encoding="utf-8") as f:
        json.dump({"tests": tests, "outputs": outputs, 'base_outputs': base_outputs,
                   'provenance': provenance}, f, ensure_ascii=False)

    print("\n" + "=" * 60)
    print(f"{'test set / direction':32} {'base':>8} {'fine-tuned':>11}")
    for k, v in report["finetuned"].items():
        b = report.get("base", {}).get(k)
        print(f"{k:32} {'-' if b is None else f'{b:.2f}':>8} {v:11.2f}  {'' if b is None else f'{v - b:+.2f}'}")
    print(f"\nModel saved to {args.out}/. Deploy it only if it beats the base model on BOTH test sets.")


if __name__ == "__main__":
    main()
