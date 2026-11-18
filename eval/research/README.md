# Research evidence update — 13 November 2026

This folder separates verified artifacts, new offline analysis, and prospective studies.
No training run or human rating has been invented. Historical reports remain unchanged.

## What is available

- `artifact_audit.json`: SHA-256 inventory, dataset counts, nine integrity checks and evidence gaps.
- `public_snapshot/`: small public model files recovered at the revision in `inventory.json`.
- `cached_int8_evaluation.json`: new chrF++ intervals for existing int8 translations, conditional on the saved outputs.
- `overlap_flags.json`: identifiable potential train/test overlap under a new, fully specified diagnostic.
- `voice_metadata_summary.json`: aggregate inspection of the user-supplied private voice export: 22 clips, one speaker, 21 prompt IDs and 179.85 seconds. No translation ratings were present; no audio is redistributed.
- `human_study/`: three blinded offline forms, coordinator protocol and sampling manifest. **No completed ratings.**
- `../matched_finetune.py`: generation and paired scoring for an explicit future checkpoint comparison.

The historical full-precision fine-tuning report is still point estimates only. Its local
scores match the revision-pinned public report. Neither location supplies baseline or adapted
predictions. Cached int8 translations have a different numerical implementation and an unknown
historical checkpoint revision. They are useful additional evidence, not a reconstruction of
the original experiment or proof of an adaptation effect.

## Reproduce the completed audit and analysis

From the repository root, using the existing environment (Python 3.12.10,
sacrebleu 2.6.0 and numpy 2.5.3 for this analysis):

```powershell
venv/Scripts/python.exe eval/research_audit.py
venv/Scripts/python.exe eval/human_study.py --build
venv/Scripts/python.exe -m unittest discover -s eval/research_tests -v
python paper/build_research_pdf.py
```

The PDF builder needs reportlab and pymupdf (the current machine keeps these in
`tmp/paper-deps`). The audit does not access credentials, models, or private audio.
The human-study build deterministically re-creates blank forms; returned ratings must
be stored separately under the ignored `eval/research/human_private/` directory.

The corpus chrF++ implementation sums sufficient statistics and checks every point
estimate against sacrebleu's public `corpus_score`. Percentile intervals use 2,000
resamples, seed 1234. FLORES rows are sampled as individual units; whole story documents
are sampled with replacement, carrying every line of each sampled document. This keeps
within-story dependence. Ten story clusters still provide limited precision. These
intervals do not capture model retraining, unknown benchmark contamination, reference
quality or the uncertainty from selecting the first 100 FLORES rows.

## Overlap sensitivity

The searchable pool is all 1,324 non-held-out clean pairs and all 14,818 OPUS candidates.
The final 8,890 selected OPUS pairs were not recovered. Normalize with Unicode NFC and
casefold; tokenize with Python Unicode `\w+`; form sets; flag an item when either language
has token-set Jaccard similarity at least 0.8 to any candidate. The inverted index is
exhaustive for positive-overlap candidates; token-set length ratio safely prunes candidates
that cannot reach the threshold. Punctuation and word order are ignored, so human review
is required. This is not the historical, underspecified “80% similarity” procedure.

Two story and two full-FLORES items are flagged. Both story matches are in the OPUS
candidate pool, while both FLORES matches are in clean training. Neither flagged FLORES
item is in the first 100 rows. Exclusion analysis therefore changes the story sample
from 91 to 89 but leaves the 100-line FLORES sample unchanged. Do not treat the equal
historical and new flag counts as proof that the methods or matched pairs were identical.

## Run the stronger matched comparison

Use a suitable GPU runtime with CUDA-enabled PyTorch, transformers, sacrebleu and numpy.
The inspected local environment has CPU-only PyTorch; no new model inference was run.
The generator loads one model at a time, checkpoints each completed batch, records model
revisions and software versions, and refuses incompatible output reuse.

1. Resolve and record the full 40-character revision of the base model using the Hub API.
2. Use the adapted revision from `public_snapshot/inventory.json` if reproducing this snapshot.
3. Run this command after replacing the revision placeholders:

```powershell
venv/Scripts/python.exe eval/matched_finetune.py --generate --device cuda --base-revision BASE_COMMIT --adapted-revision ADAPTED_COMMIT
```

Then rerun offline scoring with:

```powershell
venv/Scripts/python.exe eval/matched_finetune.py
```

The workflow evaluates both directions on the full 1,012 FLORES lines and all 91 held-out
story lines. It reports raw and tilde-folded scores, paired adapted-minus-base intervals,
story-cluster resampling, and a candidate-overlap exclusion analysis. Matching covers
precision, batch composition, beam count, length cap, sentence splitting, decoder source
and runtime versions. A new pinned base checkpoint cannot retrospectively establish the
unknown revision used in the historical training run.

For a new training run, `training/finetune_nllb.py --revision COMMIT` now preserves base
predictions, selected training pairs, tests, resolved model revision, decoding parameters
and environment. Old score-only caches are not accepted as evidence of matched outputs;
OPUS filter caches require compatible metadata and a matching content hash. Publication
of training manifests still requires checking each source's redistribution terms.

## What remains experimentally necessary

Run a controlled ablation with the same split, base revision, steps and token budget:
base; clean-only LoRA; clean plus random 60% OPUS; clean plus alignment-selected 60% OPUS.
Use at least three training seeds as an initial estimate of run variability, and report
each seed rather than pooling all predictions as independent. Treat this as a planned
experiment, not evidence that filtering alone caused the existing gains.

The code licensing decision remains with the project owner; the absence of a root LICENSE
is recorded rather than replaced with an assumed licence. Source-data licence labels,
adapted model terms, code licensing, and permission to release participant recordings
must be tracked separately. No private audio is included in this research bundle.
