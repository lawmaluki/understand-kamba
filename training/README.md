# Training

For a review of the translation plateau and voice quality problem, start with [review/README.md](review/README.md). It separates verified results, workflow findings, and the questions still requiring experiments.

Improve the translator using only existing public data, on a free Kaggle or Colab GPU.

| File | What it does |
|---|---|
| `build_parallel.py` | Builds the clean, human-translated pairs below |
| `filter_opus.py` | Picks the usable part of the 1.6M machine-mined OPUS pairs → `data/opus_filtered.tsv.gz` (14,818 pairs) |
| `finetune_nllb.py` | Fine-tunes NLLB with LoRA and compares it with the original model (`--bt-file` adds back-translated pairs, English → Kikamba only) |
| `finetune_kaggle.ipynb` | Notebook that runs all of it on a free GPU |
| `voice_kaggle.ipynb` | Trains a Kamba voice from a consenting contributor's recordings (MMS Swahili voice fine-tuned on her clips); runs on CPU once trained |
| `backtranslate_kaggle.ipynb` | Phase 2: collects the ~161k everyday Kikamba sentences of DDD's speech dataset, back-translates them with the current model and fine-tunes on machine English → real Kikamba; compares with the current model |
| `review_corrections.py` | Exports corrections users sent from the app for review, and imports the approved ones into `data/community/` |

## How to run the fine-tuning

1. Open [kaggle.com](https://www.kaggle.com) → *Create* → *Notebook* → *File* → *Import notebook* → upload `finetune_kaggle.ipynb` (or open it in Google Colab).
2. Turn on the GPU (Kaggle: *Accelerator: GPU T4 x2* and *Internet: On*; Colab: *Runtime → T4 GPU*).
3. Set `CODE_REF` to the published commit containing the current workflow, then *Run all*. Each attempt gets its own output folder and must complete before results can be displayed. Earlier runs took about 1.5–2 hours. The notebook prints a table: original vs fine-tuned model, on FLORES devtest (formal text) and on 10 held-out children's stories (everyday text), in both directions.
4. Only if the fine-tuned model is better on both test sets, run the last cell to upload it (privately) to Hugging Face. It can then be put on the Space by setting `NLLB_GPU_MODEL_ID` to the new model.

Check: `python training/finetune_nllb.py --model facebook/nllb-200-distilled-600M --smoke` runs a tiny version on CPU.

## Filtered OPUS pairs

`filter_opus.py` keeps pairs with a good mining score whose Kikamba side really is Kikamba (written with ĩ/ũ, no Hindi/English), removes religious text and duplicates, and anything overlapping FLORES. 14,818 of 1.63M pairs survive. Some are still loosely aligned, so `finetune_nllb.py` drops the worst 40% again using the model's own translation scores in both directions (dual conditional cross-entropy).

## Clean pairs

Only human-translated pairs are kept here.

| File | Pairs | Contents |
|---|---|---|
| `data/kam_eng.tsv` | 1,415 | Kikamba ⇄ English |
| `data/kam_swh.tsv` | 1,352 | Kikamba ⇄ Swahili |

Columns: `kam`, `eng` (or `swh`), `source`, `license`, `doc` (the story a sentence comes from). Rebuild with `python training/build_parallel.py`.

## Sources

| Source | kam–eng | kam–swh | What it is | Licence |
|---|---|---|---|---|
| GlotStoryBook | 410 | 355 | Children's stories, translated by people (everyday language) | CC-BY-4.0 / CC-BY-NC-4.0 per story |
| FLORES-200 **dev** | 995 | 997 | Professional translations of Wikipedia-style sentences | CC-BY-SA-4.0 |
| Tatoeba | 10 | — | Short conversational sentences | CC-BY-2.0-FR |
| Your own (`data/community/*.tsv`) | — | — | Pairs translated by Kamba speakers | Project's own |

All are taken from [kithyadan/kikamba-corpus](https://github.com/kithyadan/kikamba-corpus) at a pinned commit. 56 pairs that were empty, truncated ("...") or badly misaligned are dropped.

**FLORES devtest is never included**: it is the test set the paper and `eval/` score against. Training on it would make every score meaningless.

## Left out on purpose

| Source | Why |
|---|---|
| OPUS NLLB (1.6M pairs) | Machine-mined from the web, often misaligned, mostly religious. NLLB was already trained on it. |
| FineTranslations (1,435) | The English side is machine translation of JW web pages |
| Bloom (134) | Religious only, and CC-BY-NC-ND (no derivatives) |
| KnoxDevelopers (31k) | Bible verses; did not improve scores in our tests |
| JW300 | Religious; withdrawn from OPUS over copyright |

## Adding your own pairs

This is how the dataset will grow. Put a TSV file (UTF-8, tab-separated, with a header row) in `data/community/`:

```
kam	eng
Wĩ mũseo?	Are you well?
```

Use `kam	swh` as the header for Swahili. Then rerun `python training/build_parallel.py`; the pairs are merged and de-duplicated.

Guidelines for translators:

- Everyday sentences people actually say: greetings, family, market, farming, health, school, church, directions.
- One sentence per row; natural English, not word-for-word.
- Write the Kikamba the way it is normally written; note the dialect in the file name (for example `kitui-2026-10.tsv`).
- Have a second speaker check each file.
- Keep 300 pairs aside in a file named `test-*.tsv`. Do not train on these; use them to measure whether a fine-tuned model is actually better.

## Licences

The training data mixes licences. CC-BY-NC stories mean a model trained on them should stay non-commercial, which the deployed NLLB model already is. CC-BY-SA (FLORES) requires attribution and share-alike for the data itself. Credit the GlotStoryBook / African Storybook authors and translators when publishing a model.

## Training a Kamba voice

`voice_kaggle.ipynb` fine-tunes one of Meta's MMS voices on recordings of a single Kikamba speaker. The result is a
small model that runs on CPU, so it never depends on the GPU allowance. Run it on Kaggle like the translation notebook,
and add your Hugging Face token as a Kaggle secret named `HF_TOKEN` (Add-ons → Secrets). Choose in step 0:

- `DATASET`: `lawmaluki/kamba-tts-ddd-speaker-d` (894 clips, 2.2 h of a 66-year-old woman from Digital Divide Data's
  public Kamba dataset, CC-BY-4.0, credit DDD), or `lawmaluki/kamba-voice-tts-contributor` (the consenting app
  contributor, 3 minutes: an experiment only). All are private copies prepared for training.
- `BASE`: `kik` starts from the Kikuyu voice, which knows ĩ/ũ (recommended); `swh` from Swahili, which reads them as i/u.

It ends with a side-by-side listening comparison and a clarity test (speech recogniser on 20 unseen sentences).

### Result (October 2026): not good enough yet

| Run | Starting voice | Clarity (ASR character error, 20 unseen sentences; lower is better) |
|---|---|---|
| Speaker D, 2.2 h, ~5,100 steps | Kikuyu | 32.6% (Kikuyu voice untrained: 25.7%) |
| Speaker D, 2.2 h, ~6,200 steps | Swahili | sounds "a bit like a Kamba lady" but mumbled, glitchy and robotic |
| For comparison | Swahili voice, untrained (the app's fallback) | 13.3% |
| For comparison | the recogniser on speaker D's real recordings | 7.2% |

Training was learning (mel loss 0.77 → 0.53) and clarity improved steadily across checkpoints (46.6% after 500
steps → 32.6% at the end of the Kikuyu run), but switching an MMS voice to a new language and speaker degrades it badly
at first and a few thousand steps do not recover it. Not used in the app. Options that remain: much longer training
(more speakers or hours), or a model already trained on Kamba speech (OmniVoice), which needs a GPU.

## Test data held in this repo

`data/flores200_dev.tsv` and `data/flores200_devtest.tsv` are FLORES-200 Kikamba/English from Meta's official release
(CC-BY-SA-4.0; SHA-256 of the Kikamba lines matches the paper). The public training pairs are frozen in `data/kam_eng.tsv`
and `data/kam_swh.tsv`: their upstream corpus (kithyadan/kikamba-corpus) was rewritten in October 2026 without them.

## Phase 2 result (October 2026): back-translation did not help

`backtranslate_kaggle.ipynb` trained the current model further on 40,000 back-translated DDD sentences (machine English
→ real Kikamba) plus all earlier data, 1 epoch:

| Test set / direction | Current model | + back-translation |
|---|---|---|
| stories, Kikamba → English | 37.09 | 37.25 |
| stories, English → Kikamba | 29.24 | 28.73 |
| FLORES devtest, Kikamba → English | 44.08 | 43.89 |
| FLORES devtest, English → Kikamba | 33.13 | 33.19 |

The changes are small and mixed; the new model was not deployed. Replicated runs are not available here to establish a run-to-run noise range. A Kikamba speaker judged the held-out story
references clearly better than the new model's output. Two causes visible in the outputs:

- DDD transcripts mix spellings of the tilde vowels (some sessions write î, û or ū for ĩ, ũ); the model copied them.
  Normalise î→ĩ, û/ū→ũ before any future use of DDD text.
- DDD covers cultural topics (weddings, burials, etiquette), not everyday objects, so words such as *muvuko* (bag),
  *sokisi* (socks) or *ngovia* (hat) stay unknown. Back-translation can only teach words its sentences contain.

These runs have not established further gains from this back-translation setup. They do not prove that all public data is exhausted; review the pipeline and evaluate speaker-checked examples before drawing that conclusion.


## Experimental HF mined supplement

`finetune_kaggle.ipynb` now has `USE_HF_MINED = True`; set it to `False` for a matched baseline run. Publish/select the updated code and data before running the notebook on Kaggle: its remote checkout cannot see local edits. This experiment adds the separate `training/data/mined/hf_english_kamba.tsv.gz` artifact (482 training candidates), not the raw 1.63M-row dataset or the clean human-translated pool.

The CLI stays opt-in:

```powershell
venv/Scripts/python.exe training/finetune_nllb.py --mined-file training/data/mined/hf_english_kamba.tsv.gz --mined-keep-frac 0.6 --out nllb-kam-hf-experiment
```

The source is machine-mined and unreviewed. Export retains train rows at mining score >=1.06, excludes held-out and existing text, and screens the original spelling before vowel normalization. Loading verifies the artifact checksum and rechecks overlap, split, score and status. Additional pairs undergo the existing bidirectional model alignment filter separately from baseline OPUS pairs. At the configured 60% retention, 482 inputs would yield 289 selected pairs if no further loader exclusions apply. Ranking does not certify their correctness.

Clean pairs retain their existing repetition weight; supplemental pairs receive one copy per direction. Reports record source revision, hashes, candidate and retained counts; training_manifest.json stores the exact selected supplemental pairs separately. Human review still applies to the pending review sheets, and approved training pairs can later enter the clean/community route. The loader excludes any such pairs from the mined supplement to avoid double-counting.

Run otherwise matched baseline and augmented experiments with the same model revision, training settings and test sets. Compare outputs and scores before considering deployment. This integration has been checked locally without GPU training; it is not evidence of improved translation. Source licence details remain unconfirmed in the HF card and are recorded in the metadata; keep raw data/manifests out of model uploads while verifying applicable terms.
