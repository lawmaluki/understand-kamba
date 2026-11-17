# Grow the Kamba datasets

Run commands from the repository root. These tools prepare candidates; they do not certify translations, upload datasets, or start training.

## Translation: first review batch

`data/expansion/2026-11-17/translation-review/review.tsv` contains 402 pending rows:
- 300 DDD transcripts spread across 29 topics, needing English translations.
- 100 project English prompts covering 10 everyday domains, needing Kikamba translations.
- 2 app corrections needing independent review. Two other corrections overlapped existing data and were excluded.

The starting DDD text archive has 69,709 rows. It is not 69,709 verified bilingual pairs. Source revisions and hashes are recorded beside the sheet. Original DDD attribution: Digital Divide Data, Kamba ASR Data Subset 484H, CC-BY-4.0, https://huggingface.co/datasets/Digital-Divide-Data/Kamba-ASR-Data-Subset-484H . The archive is lawmaluki/kamba-ddd-sentences.

1. Open the UTF-8 tab-separated review file in your preferred editor; preserve column names and IDs.
2. A fluent translator completes the missing `kam` or `eng` text and enters their contributor ID in `translated_by`. Correct transcription errors too. Reject unclear or sensitive examples instead of guessing.
3. A different fluent reviewer checks meaning, spelling, dialect, names, numbers and natural phrasing; enters their ID in `reviewed_by`; and sets `decision` to `approve` or `reject`. Leave unfinished rows blank.
4. Confirm permission for the contributed translation with `permission=yes`. Keep DDD's CC-BY-4.0 attribution. Replace any `Permission required` label in `source_license` with the actual agreed licence or permission reference. Record dialect, edits, and permission evidence in `notes`. A typed yes is an attestation, not an independent licence check.
5. Keep assigned train/validation/test splits. Run the dry check:

```powershell
venv/Scripts/python.exe -B -m training.expansion.translation import --sheet data/expansion/2026-11-17/translation-review/review.tsv --dry-run
```

6. Resolve every rejected approved row, then run the same command without `--dry-run`. Only approved pairs with two distinct reviewer IDs and recorded permission are imported.
7. Rebuild the translation dataset with `venv/Scripts/python.exe training/build_parallel.py`. Training additions go into community/expansion-*.tsv. Files beginning test-expansion- contain held-out validation/test rows and are excluded by the builder. Evaluate them separately; do not use test results to choose checkpoints.

The initial split is 331 train, 32 validation, 39 test candidates; approval may reduce these counts. Existing training, FLORES, community, everyday evaluation and filtered OPUS text are screened using normalized exact matching. This does not detect every paraphrase, and historical backtranslation output is not available locally to screen. Import that archive into the exclusion inventory before comparing against historical synthetic-data runs. Review grouping of related stories before a final evaluation split.

For another batch, use `prepare --source-dir ... --out NEW_FOLDER --limit 300`. Import approved work first: it is then excluded from subsequent batches. Pending examples in other review folders are not automatically excluded. Do not generate overlapping simultaneous batches from the same inputs.

## Voice: separate male and female collections

Selected direction: build separate male/female candidate datasets. DDD access has been requested and is pending approval.

After access is granted, run:

```powershell
venv/Scripts/python.exe -m pip install -r training/expansion/requirements.txt
venv/Scripts/python.exe -B -m training.expansion.voice --out data/expansion/2026-11-17/voice-male-female --split-by-gender --probe
venv/Scripts/python.exe -B -m training.expansion.voice --out data/expansion/2026-11-17/voice-male-female --split-by-gender --target-gb 5.5 --max-download-gb 8
```

The 5.5 GB output ceiling and 8 GB source download budget are **combined across both collections**, not per gender. Actual proportions depend on the source; equal male/female hours are not guaranteed.

Outputs:
- `male/metadata.jsonl`, `male/summary.json`, and male speaker audio folders.
- `female/metadata.jsonl`, `female/summary.json`, and female speaker audio folders.
- Root `metadata.jsonl` is the authoritative resume ledger; group manifests are regenerated on successful completion. Do not edit these generated manifests in place.

Routing uses DDD's explicit gender field (male/m or female/f, ignoring case). Missing or unrecognized labels are skipped and counted; names and audio are not used to guess gender. Conflicting labels for one speaker stop processing for inspection. Every clip retains its original speaker ID, source gender, attribution and revision. Output folders use hashed speaker IDs for safe paths. Summaries report clips, hours and bytes per speaker so we can choose suitable voices after listening review.

A collection may contain several speakers. The existing notebook assumes one speaker, so select an approved individual speaker for each of the two voices before training, or explicitly adapt the model for speaker conditioning. Do not train a single-speaker model on all male or all female clips indiscriminately.

Repeated text is deduplicated within each speaker; different speakers can read the same text. Identical normalized text always gets the same candidate split across both collections. Final session/story grouping and checks against the old voice training/evaluation data are still required.

The original single-speaker mode below remains available for focused expansion.

### DDD access and bounded preparation

The full original DDD corpus is gated. On 2026-11-17 the saved probe returned HTTP 403 with the current credential. Request access on its Hugging Face page and use a token authorized to read that gated dataset. Do not paste tokens into chat.

```powershell
venv/Scripts/python.exe -m pip install -r training/expansion/requirements.txt
venv/Scripts/python.exe -B -m training.expansion.voice --out data/expansion/2026-11-17/voice --probe
venv/Scripts/python.exe -B -m training.expansion.voice --out data/expansion/2026-11-17/voice --target-gb 5.5 --max-download-gb 8
```

Default speaker is the existing speaker D session, `kamba_F_66_080226_2111`. This preserves the current single-speaker training assumption. We have not established that DDD contains additional recordings for this speaker beyond your existing 894 clips. The recipe cannot guarantee 5.5 GB of new speech; use the resulting inventory to decide whether to collect more speech or design a multi-speaker training setup.

5.5 GB is an output ceiling, not padding. At 16 kHz, mono, 16-bit PCM it represents about 47.7 hours. The 8 GB source-file budget is cumulative across resumes and may locate only a small amount of matching speech in this roughly 146 GB corpus. Increase it intentionally if needed. Downloaded source shards remain cached; allow space for both source and output.

The tool pins the source revision, resumes completed shards, deduplicates text/audio within the collection, screens 1-20 second clips for decoding, clipping and near silence, converts to 16 kHz PCM WAV, and writes provenance plus candidate splits. These are technical checks, not human quality review.

Before training:
- Compare candidate transcripts/audio with the existing 894-clip dataset to count genuinely new clips; this tool does not yet load that private baseline.
- Exclude all old voice evaluation prompts and recordings. The shared text inventory does not cover every historical voice test.
- Listen to recordings, verify the transcript and speaker, reject noise or mismatches, and record approval. Metadata starts as `needs_listening`.
- Review speaker/session and related-sentence leakage before finalizing splits. Never append new clips to the old dataset blindly: its prior train/eval configuration reused training data.
- Build an approved dataset and adapt the voice notebook to its train/validation/test partitions. The current notebook is not automatically switched to these candidates.

No public upload or training data replacement is performed by these tools.


## Additional English-Kamba pairs from Hugging Face

Source: https://huggingface.co/datasets/michsethowusu/english-kamba_sentence-pairs . This is an OPUS-NLLB-derived mined corpus, not an independent human-checked corpus. Revision `b06abd3c5401b5fe6e4e43efd820be84eb31d303` was downloaded locally as `data/expansion/hf-english-kamba-source/English-Kamba_Sentence-Pairs.csv` (183,246,446 bytes, about 0.183 GB). The CSV uses `score`; the Parquet viewer uses `similarity`. Scores above 1 are normal here and are not correctness probabilities. The source card's description of the score range and language columns is inconsistent with the actual data.

Full audit output is in `data/expansion/2026-11-17/hf-pairs-review/audit.json`:
- 1,628,921 input rows scanned.
- 4,629 distinct normalized existing OPUS pairs found (5,153 matching source rows).
- 814,236 rows excluded because either side overlapped the local training/evaluation or pending-review inventory.
- 1,234 additional heuristic candidates saved in `candidate_pool.tsv`.
- 300 selected into `review.tsv` using keyword-topic sampling: 233 train, 32 validation, 35 test candidates.
- 616 pool candidates meet the previous mining score cutoff of 1.06; 618 are below it, at or above 1.05. The lower cutoff applies to this human review pool only.

The existing language heuristic, length/noise/religious-text screens, number matching and per-side deduplication are applied. They do not establish translation accuracy or even reliably identify Kikamba: spot checks still found wrong-language and misaligned pairs. Topic tags are keyword suggestions, not verified categories. Do not train directly from candidate_pool.tsv or use these mined test candidates as a trusted benchmark without review. Previously noted historical backtranslation and semantic-overlap limitations still apply.

The original 402-row review batch stays separate, giving 702 pending examples across the two sheets. For these already paired examples, the first contributor verifies or corrects the translation and fills `translated_by`; a second person verifies it independently. Complete the same approval and permission fields described above. The HF card does not specify a clear licence, so the source licence label stays unresolved pending verification; do not assume the base model's licence governs this corpus.

Validate this sheet with:

```powershell
venv/Scripts/python.exe -B -m training.expansion.translation import --sheet data/expansion/2026-11-17/hf-pairs-review/review.tsv --dry-run
```

For a new source audit (use a new output directory):

```powershell
venv/Scripts/python.exe -B -m training.expansion.hf_pairs --source data/expansion/hf-english-kamba-source/English-Kamba_Sentence-Pairs.csv --out data/expansion/NEW/hf-pairs-review --limit 300 --min-score 1.05
```

The audit excludes all existing review.tsv sheets, so subsequent batches will differ. Each report records pending sheets, source hash, source revision, thresholds and the filter code hash. The importer still excludes existing training/evaluation text; do not change the old mining cutoff or replace opus_filtered.tsv.gz just to increase row count.


### Experimental training integration (separate from human approval)

At the user's request the stronger train-only subset is now available as an explicitly unreviewed mined supplement: `training/data/mined/hf_english_kamba.tsv.gz` plus its checksum/provenance JSON. It contains 482 pairs. It is not imported into community or labelled human-reviewed. See `training/README.md` for the Kaggle switch, separate model alignment filtering and baseline comparison.

Recreate into a NEW file using:

```powershell
venv/Scripts/python.exe -B -m training.expansion.export_mined --pool data/expansion/2026-11-17/hf-pairs-review/candidate_pool.tsv --source data/expansion/hf-english-kamba-source/English-Kamba_Sentence-Pairs.csv --out training/data/mined/NEW.tsv.gz
```

The exporter verifies the source CSV hash against its audit, excludes validation/test text including pending review sheets, keeps scores >=1.06, and runs the language heuristic on the original source spelling. Six additional rows failed this original-text screen in the first export. This does not replace fluent-speaker review.
