# Start here: translation plateau and unclear generated speech

This is a review handoff, not a claim that the root cause has been found. Translation and voice are separate experiments with different data and metrics. The owner reports roughly four attempts; this checkout does not contain four complete, independently identified Kaggle runs.

The ready-to-send explanation is [MESSAGE_TO_FRIEND.md](MESSAGE_TO_FRIEND.md). No message has been sent.

## 1. What we are trying to achieve

- Translation: useful, natural English-Kikamba translations, especially everyday language.
- Voice: intelligible, natural Kikamba speech that can run on CPU. The experimental MMS fine-tunes are distinct from the OmniVoice GPU voice currently described by the app.
- Success needs examples reviewed by Kikamba speakers, alongside automated scores. A lower training loss is not itself evidence of better unseen translations or better-sounding speech.

## 2. What the local evidence actually says

### Translation data

Counts below were checked against the local files and the fixed seed-1234 story split.

| Data | Count | Role |
|---|---:|---|
| Clean English-Kikamba pairs | 1,415 | Frozen public parallel data |
| Held-out stories | 91 sentences in 10 stories | Evaluation; excluded from clean training |
| Remaining clean training | 1,324 | 995 FLORES dev, 319 story lines, 10 Tatoeba pairs |
| Filtered OPUS candidate pool | 14,818 pairs | Alignment filtering retains 60%, or 8,890 |
| FLORES devtest | 1,012 pairs | Separate translation evaluation |
| Back-translation experiment | 40,000 pairs requested | Machine English paired with real Kikamba text; English -> Kikamba only |

The clean set is repeated three times by default. Repetition increases training exposure, not the number of unique human examples. FLORES dev and FLORES devtest are separate files. The initial larger OPUS pool is not all being used for training. See [data loading](../translation_data.py) and [source notes](../README.md).

### Translation results: an initial gain, then a plateau

Historical chrF++ point estimates (higher is better), from [the saved fine-tuning report](../../eval/results/finetune_nllb_1.3B.json):

| Test / direction | Original 1.3B | Fine-tuned | Difference |
|---|---:|---:|---:|
| Stories: Kikamba -> English | 25.52 | 37.09 | +11.57 |
| Stories: English -> Kikamba | 26.78 | 29.24 | +2.46 |
| FLORES: Kikamba -> English | 34.09 | 44.33 | +10.24 |
| FLORES: English -> Kikamba | 27.66 | 33.41 | +5.75 |

The [training notes](../README.md) record a later back-translation comparison:

| Test / direction | Starting adapted model | Further training | Difference |
|---|---:|---:|---:|
| Stories: Kikamba -> English | 37.09 | 37.25 | +0.16 |
| Stories: English -> Kikamba | 29.24 | 28.73 | -0.51 |
| FLORES: Kikamba -> English | 44.08 | 43.89 | -0.19 |
| FLORES: English -> Kikamba | 33.13 | 33.19 | +0.06 |

These are small, mixed changes, not literally identical results. The later FLORES baseline differs from the earlier report; do not silently treat them as a single matched experiment. We do not have replicated training runs establishing a noise range. The historical first report has no recovered matched base/adapted prediction files; see [the evidence audit](../../eval/research/README.md). The new runner cannot repair missing historical evidence.

### Voice results

The following are documented in [training/README.md](../README.md), not newly measured in this review:

- Speaker D dataset: 894 clips, approximately 2.2 hours, one speaker.
- Kikuyu-start run: approximately 5,100 steps; ASR character error 32.6%, versus 25.7% for the untrained Kikuyu voice and 13.3% for the Swahili fallback on the described 20-prompt check. Lower is better.
- Swahili-start run: approximately 6,200 steps; listening notes describe mumbled, glitchy, robotic speech. No separate numerical result is available here for that run.
- Training notes report mel loss decreasing from 0.77 to 0.53. That shows optimization progress, not that perceptual quality improved sufficiently.
- A three-minute contributor dataset is an additional small experiment described by the project; do not mix it with the 2.2-hour dataset.

ASR character error is a proxy affected by the recognizer and text normalization. It does not directly measure naturalness, speaker similarity, or all Kikamba sound distinctions.

## 3. Read the code in this order

| Step | File | Question to ask |
|---|---|---|
| Translation setup | [finetune_kaggle.ipynb](../finetune_kaggle.ipynb) | Which code commit, model revision, settings and output folder are used? |
| Experiment lifecycle | [experiment_runner.py](../experiment_runner.py) | Did this specific process finish successfully? |
| Training data | [translation_data.py](../translation_data.py) | Which pairs enter training and which remain held out? |
| Alignment + LoRA + saving | [finetune_nllb.py](../finetune_nllb.py) | What changes in the model, and which checkpoint is saved? |
| Translation scoring | [translation_evaluation.py](../translation_evaluation.py) | Are base and adapted predictions generated and scored consistently? |
| Cache/provenance | [research_provenance.py](../research_provenance.py) | Does a cached artifact belong to this model and protocol? |
| Synthetic data | [backtranslate_kaggle.ipynb](../backtranslate_kaggle.ipynb) | Which teacher produced the English targets/sources, and is text normalized? |
| Voice workflow | [voice_kaggle.ipynb](../voice_kaggle.ipynb) | Configuration -> trainer setup -> starting voice -> training -> listening -> ASR development check -> optional upload |
| App inference | [app/config.py](../../app/config.py), [app/translate.py](../../app/translate.py), [space/server.py](../../space/server.py) | Is the app actually serving the checkpoint being tested? |

Translation flow: clean + selected OPUS + optional synthetic pairs -> bidirectional LoRA -> merged model -> matched test decoding -> chrF++ and saved predictions.

Voice flow: one speaker's audio + model-specific text column -> MMS/VITS adaptation -> final/checkpoint audio -> ASR transcription -> character error + listening.

## 4. Findings and unresolved questions

**Confirmed workflow problems addressed in this refactor**

- The first translation notebook reused `nllb-kam-ft` and checked report existence instead of successful execution. A failed attempt could therefore display an older report. This is a possible explanation to check against the four runs, not proof that it happened.
- The first notebook fetched `main`; the back-translation notebook could reuse an existing checkout without updating it. Both now explicitly select and print the requested code revision.
- Translation attempts now get fresh folders, logs, completion states and pinned model revisions. Both result and upload cells require a completed run.
- Back-translation cache names now include teacher revisions, source-file hash and sample settings. The existing spelling/decoding recipe is preserved, not silently corrected.
- The voice notebook previously deleted the preceding model and reused log/sample filenames. It now preserves separate run folders and exports `voice_review.json`.

**Still unresolved; do not confuse these with proven causes**

1. Coverage/alignment: the clean set has few short everyday examples. The notes identify spelling variants and limited vocabulary coverage in DDD text. Review real input-target pairs before collecting more of the same material.
2. Translation training: no validation dataset or best-checkpoint selection is supplied to `Seq2SeqTrainer`; it saves the final model. The default seed is fixed. Repeating identical settings is not a sweep over training randomness.
3. Voice validation: `train_split_name` and `eval_split_name` both equal `train`. In-training evaluation is training monitoring, not held-out validation. `max_eval_samples` is four.
4. Voice selection: the same 20 prompts are used to choose and score checkpoints. Treat this as development evidence. An untouched final prompt set and listening assessment are still needed.
5. Voice preprocessing: `text_kik` and `text_swh` differ, and `prep()` folds vowels and removes unsupported characters. Inspect what reaches each tokenizer; verify the actual audio sample rates and text/audio alignment. The new prompt exclusion normalizes text first, so the selected prompts may differ from historical runs.
6. Voice checkpoint loading uses `strict=False`; inspect missing/unexpected state-dict keys before trusting comparisons. Upstream training still does not pin dataset/base-voice revisions in its configuration.
7. Serving: the local app defaults to the 600M translator unless configured, and the Space can use a CPU fallback. Check the returned model identity and deployed revision; changing a Kaggle checkpoint does not automatically change the app.
8. Historical overlap flags and missing run artifacts limit conclusions. The existing audit distinguishes candidate-pool matches from confirmed selected training data.

## 5. The next controlled experiment

First collect each prior Kaggle run's model ID/revision, code revision, dataset, settings, completion log, outputs and score report. If an artifact is absent, record it as unknown. Check whether "same results" means the same rounded scores, exactly identical predictions, or merely similar perceived quality.

For translation, first verify the training path on a tiny fixed training subset and inspect predictions before/after. Then compare the original model and one adapted checkpoint on the same untouched references with identical decoding. Change one factor at a time (for example clean-only versus the current mixture). Use the existing [matched comparison](../../eval/matched_finetune.py) when ready to generate fresh checkpoint evidence.

For voice, establish separate training, development and final test material before another full run. Compare a fixed set of sentences across the untrained starting voice, trained voice and current fallback. Record both recognizer outputs and listening judgments. Inspect learning progress and checkpoint loading before concluding that changing model family or adding hours is the solution.

## 6. Running and sharing this review

The three notebooks reflect local changes. **Publish these files to your chosen Git commit before running the translation notebooks on Kaggle**, then set `CODE_REF` to that commit. These edits have not been pushed automatically. Setup intentionally stops if code checkout fails.

Local checks that do not train a model:

```text
python -m unittest discover -s training/tests -v
python -m training.review_runs PATH_TO_RUN [PATH_TO_ANOTHER_RUN]
```

The review command reads existing translation reports and predictions, reports identity/protocol differences, and counts changed outputs when tests match. It does not generate translations or claim statistical significance.

Download each new `experiments/translation-*` or `experiments/backtranslation-*` folder and each `voice-experiments/*` folder before discarding Kaggle storage. Voice runs retain checkpoints and can consume substantial disk space; archive prior runs yourself before starting more.

Share the handoff, code, reports, logs with credentials removed, and permitted example outputs with your friend. Raw contributor audio, tokens, `.env`, and private training manifests are not part of this handoff. The code has been reorganized and checked locally; no new Kaggle training, voice inference or listening assessment has been performed here.
