# Understand Kamba
## Building Evaluating and Improving Machine Translation for Kikamba

Lawrence Maluki

Preprint | 13 November 2026

### Abstract

This paper investigates how machine translation can be built, evaluated and improved for Kikamba, an underrepresented Kenyan language, using limited parallel data and existing multilingual models. Understand Kamba provides the research implementation and deployment environment. The study examines model scale, filtered-data adaptation and the sensitivity of evaluation to orthography, with speech recognition and synthesis as supporting experiments. We adapt the distilled NLLB-200 1.3B model using low-rank adaptation on approximately 10,200 unique public sentence pairs after filtering and story-level holdout. In a matched whole-line evaluation, fine-tuning raises Kikamba-to-English chrF++ from 34.09 to 44.33 on 1,012 FLORES-200 devtest sentences and from 25.52 to 37.09 on 91 sentences from ten held-out children's stories. English-to-Kikamba gains are smaller: 27.66 to 33.41 on FLORES and 26.78 to 29.24 on stories. A separate comparison of three unadapted NLLB sizes finds that the 3.3B model underperforms the distilled 1.3B model when producing Kikamba. Only 352 of the 1,012 Kikamba references contain the tilde vowels ĩ or ũ, motivating paired raw and tilde-folded reporting without treating folded scores as measures of correct spelling. Supporting speech experiments yield diacritic-insensitive character error rates of 10.84% for Farmerline and 7.24% for MMS on 827 FLEURS utterances; two OmniVoice reference voices yield ASR round-trip error rates of 6.75% and 6.99%, versus 14.05% for an MMS Swahili voice on 100 texts. The research contribution is a documented adaptation recipe, comparative empirical findings and an auditable evaluation procedure that other researchers can reproduce, scrutinise and extend. Human translation adequacy, voice naturalness and dialect coverage remain unvalidated.

An additional November audit verifies nine artifact-integrity checks and adds document-cluster uncertainty and candidate-overlap sensitivity for cached int8 translations. A private contribution export documents 22 voice recordings from one speaker. A separate 60-item, three-reviewer translation pilot is prepared; its human ratings remain to be collected.

## 1 Introduction

### 1.1 The research problem

Kikamba, also called Kamba or Kĩkamba, is a Bantu language used by Akamba communities in Kenya. This study investigates machine translation for an underrepresented Kenyan language under limited data and compute. NLLB already supports the language code `kam_Latn`; the research problem is to determine how model choice, data selection, adaptation and evaluation conventions affect the quality that this coverage delivers.

A language appearing in a model's language list does not establish that it can reliably translate everyday requests. Public parallel text may be dominated by a narrow genre, mined sentence pairs may be misaligned, and a single reference translation may penalise legitimate alternative wording. These conditions create research questions about the usefulness of available supervision, the transfer of improvements across domains and the validity of automatic comparisons.

The central objective is to develop and assess an evidence-based procedure for improving English-Kikamba translation. A functioning translator demonstrates implementation feasibility. A research contribution additionally requires explicit comparisons, documented methodology, inspectable experimental artifacts and conclusions whose limits are clear. The application serves as a deployment environment and a means of gathering future reviewed feedback; the present conclusions are supported by the recorded experiments.

Understand Kamba connects a Next.js interface to a FastAPI backend, with translation, transcription and synthesis as separate components. Machine translation is the primary research focus. Recognition and synthesis experiments examine the supporting components needed for speech access to the translator. They do not constitute an end-to-end speech-translation benchmark, a controlled user study or a new acoustic model trained by this project.

### 1.2 Contributions

**Empirical contribution.** We compare three unadapted NLLB sizes in both translation directions, then evaluate a 1.3B adaptation against its own base model on formal text and held-out stories. These experiments document directional differences, cases in which model scale does not improve quality, and the gains achieved by the combined adaptation recipe (Section 6, Tables 5-7).

**Methodological contribution.** We document a data-selection and LoRA training procedure together with orthography-sensitive evaluation, fixed test fingerprints, saved predictions and uncertainty estimates where available. The procedure makes the difference between a model improvement and a change in scoring conventions inspectable. It applies established techniques to Kikamba and does not claim a new learning algorithm (Sections 3-5 and Appendix A).

**Reusable research artifacts.** The project provides training and scoring code, an adapted checkpoint, saved evaluation outputs and a mapping from reported numbers to their sources [13]. Their scientific value is that another researcher can inspect a comparison, identify its assumptions, reproduce supported portions and test a proposed improvement. Access and provenance gaps are documented rather than hidden behind a claim of complete reproducibility (Appendix A).

**Research implementation and supporting evidence.** The integrated application exposes the models for use and provides correction and voice-contribution workflows. Component-level ASR and TTS comparisons, negative development results and an exploratory LLM comparison inform further experiments. The current study does not claim that the feedback workflow has already improved model quality or demonstrated user benefit (Sections 6-8).

The paper follows the reporting sequence used by Kipkemboi [1]: evaluation data, method, frozen protocol, results, analysis, limitations and a reproducibility appendix. The Kalenjin paper provides a methodological reference, not Kamba experimental evidence. Its language-specific normalisation rules and numerical results are not transferred to Kikamba.

### 1.3 Orthography as an evaluation variable

The project's Kikamba text uses ĩ and ũ, while many evaluation references omit them. An exact character comparison can consequently penalise a spelling difference even when other parts of the translation agree. Conversely, removing diacritics can hide genuine errors. The solution adopted here is to report both views, preserve the raw score as an essential result, and state exactly what each transformation removes.

A direct recount of the fingerprinted FLORES devtest file finds 352 of 1,012 references containing at least one ĩ or ũ, or 34.78%. This is a sentence-level presence statistic. It is not proof that all remaining sentences are incorrectly spelled, nor does it quantify every missing diacritic. The observed difference between raw and folded scores motivates further orthographic annotation by fluent speakers.

### 1.4 Validation status

The main results are saved project evaluations, not new training runs conducted for this manuscript. The MT, ASR and TTS reports were generated on 9 October 2026; the exploratory LLM report is dated 28 October 2026. The fine-tuning report preserves its training arguments and before-and-after scores but does not contain the same confidence-interval and environment blocks as the other main reports. That distinction is retained throughout.

No systematic native-speaker study establishes translation adequacy, voice naturalness, cultural appropriateness or dialect coverage. The scores are reproducible automatic benchmark observations subject to the stated provenance and overlap limitations. They should not be presented as percentages of translations that are correct.

### 1.5 Why adapt NLLB

The distilled 1.3B NLLB model offers an existing English-Kikamba translation backbone, a shared multilingual tokenizer and a practical parameter count for adaptation. The baseline experiment also gives an empirical reason for this choice: increasing size to 3.3B does not improve both translation directions. LoRA allows the project to update a small set of additional parameters while retaining the pretrained weights [5]. The research contribution lies in the documented adaptation procedure, measured outcomes and evaluation lessons for Kikamba.

### 1.6 Research questions

**RQ1 How does model scale affect translation quality in each direction?** The three unadapted NLLB sizes are compared on the same FLORES devtest inputs with matched application decoding. This tests whether the largest tested model is consistently the strongest choice for English-Kikamba translation.

**RQ2 What improvement does filtered-data adaptation achieve, and does it extend across the two evaluated text domains?** The 1.3B base and adapted model are compared with matched whole-line decoding on FLORES devtest and held-out stories. This evaluates the combined recipe; it does not isolate the contribution of each filter, LoRA setting or data source.

**RQ3 How sensitive are translation scores and model rankings to orthographic normalisation?** The same English-to-Kikamba outputs are scored at raw and tilde-folded tiers. This measures a scoring effect without changing the model and tests whether the baseline ranking survives that change.

These questions organise the analysis of the recorded experiments; they are not presented as a preregistered study. Speech-component comparisons and the smaller LLM experiment provide supporting evidence and future research directions. Their different tasks and protocols are kept distinct from the three primary MT questions.

## 2 Related Work

### 2.1 Multilingual and African-language translation

NLLB-200 combines multilingual training and mined parallel data with broad evaluation on FLORES-200 [2]. It supplies both the unadapted baselines and the starting checkpoint for this study. Broad multilingual coverage is useful infrastructure, but language-specific deployment still requires checking domain coverage and output behaviour.

Participatory African-language MT research argues for involving language communities in data creation and evaluation [8]. Understand Kamba's correction interface is consistent with that direction, although an interface alone does not constitute a participatory study. The project has not measured contributor representativeness, inter-annotator agreement or community satisfaction.

### 2.2 Multilingual evaluation benchmarks

FLORES supplies aligned multilingual text for evaluating translation [2]. FLEURS extends multilingual evaluation to read speech across 102 languages [3]. These resources make controlled component comparisons possible, but their read, informative style is different from spontaneous conversation. Because their content is related, they should not be treated as wholly independent demonstrations of everyday-language generalisation.

Character-based MT evaluation is represented here by chrF++, which adds word n-grams to character n-gram matching [6]. SacreBLEU provides a common implementation and reporting framework [7]. We use those tools to make preprocessing and metric settings explicit; they do not replace human judgments of meaning.

### 2.3 Recognition and speech synthesis

MMS expands speech recognition and synthesis across many languages through multilingual pretraining and supervised resources [4]. This study evaluates its Kamba ASR adapter and uses its Swahili and Kikuyu synthesis checkpoints as transfer baselines. A community w2v-BERT 2.0 Kamba checkpoint from Farmerline supplies the other recogniser and the automatic judge for synthesis.

OmniVoice supports multilingual zero-shot speech generation with reference-audio voice cloning [9]. The project uses two FLEURS development recordings as reference voices in the saved synthesis experiment. The experiment measures how well a recogniser transcribes those generated recordings, not whether listeners prefer the voices or identify them as locally appropriate.

### 2.4 Adaptation and data filtering

LoRA freezes a pretrained model and learns low-rank parameter updates [5]. Dual conditional cross-entropy filtering compares the plausibility of a parallel pair in both translation directions [10]. The project combines LoRA with a two-stage selection pipeline: rule-based removal of unsuitable mined text, followed by a bidirectional alignment score from the base translator.

This combination is relevant when nominal corpus size greatly exceeds the amount of usable supervision. The present experiment does not isolate each filter's causal contribution. Its results evaluate the combined training recipe; controlled ablations remain future work.

## 3 Evaluation Data

### 3.1 Provenance and licences

Translation evaluation uses FLORES-200 devtest, stored locally as aligned Kikamba and English text and checked against recorded SHA-256 fingerprints. Speech evaluation uses the `kam_ke` test partition of FLEURS. The story evaluation is drawn from GlotStoryBook material assembled by the project's public-corpus preparation script. The data sources and their reported licences are recorded in the repository and must remain attached to any redistributed data.

| Resource | Evaluation unit | Size | Recorded data licence |
| --- | --- | --- | --- |
| FLORES-200 devtest | Parallel sentence | 1,012 | CC-BY-SA 4.0 |
| FLEURS kam_ke test | Recorded utterance | 827 | CC-BY 4.0 |
| Held-out GlotStoryBook stories | Sentence in a held-out story | 91 across 10 stories | Per-story CC-BY or CC-BY-NC |
| FLEURS synthesis sample | Distinct text with real recording | 100 | CC-BY 4.0 source audio |
| Exploratory LLM subset | First devtest sentence pairs | 100 | FLORES source terms |

Table 1. Evaluation resources. Counts describe separate experiments and must not be added into a single test-set size. The synthesis and LLM subsets are not independent new corpora.

### 3.2 Composition and sampling

The FLEURS evaluation contains 457 utterances labelled female and 370 labelled male. Project evaluation documentation describes approximately 3.73 hours and 346 distinct texts. Multiple recordings can therefore share a sentence. This dependence matters for uncertainty estimation and for any claim about diversity.

The TTS script sorts texts and filenames, chooses one real recording per distinct text, then samples 100 texts using seed 1234. Every generated voice is evaluated on this same sample. This design supports paired comparisons between voices and prevents repeated recordings of one sentence from dominating the selected sample.

The story split is constructed by sorting document identifiers and sampling ten whole stories with seed 1234. All sentences from those stories are excluded from the clean training pool. Holding out documents is more appropriate than randomly holding out individual story sentences, because neighbouring sentences often repeat vocabulary and narrative structure. It does not make the test independent of the source collection's style.

### 3.3 Record schema and saved outputs

Parallel training records contain Kikamba text, English text, source, licence and document identifier. Translation hypotheses are stored as one output line per source line. ASR outputs pair a filename with a hypothesis. The synthesis sample records an index, text and corresponding real-audio filename. LLM caches use direction and source text as keys.

These formats make alignment a central invariant. Equal row counts are necessary but insufficient: a reordered output file can still have 1,012 lines and produce invalid scores. The MT reports therefore store both reference and output fingerprints. The six main baseline output files each have 1,012 lines, and their line-based hashes match the recorded reports.

### 3.4 Leakage controls

FLORES development sentences are used for adaptation; FLORES devtest is reserved for evaluation. This distinction is essential: the adapted model cannot be evaluated as if FLORES dev were unseen. The story test excludes the sampled document identifiers from training, and the OPUS preparation pipeline removes detected benchmark overlap.

The saved fine-tuning report records near-duplicate alerts for 2 of 91 story test pairs and 2 of 1,012 FLORES devtest pairs at an 80% similarity threshold. These alerts are disclosed rather than treated as a clean zero-overlap certificate. A sensitivity analysis excluding the flagged pairs is still needed. The similarity check also cannot identify every semantic paraphrase or prove the absence of benchmark text in upstream pretraining.

For synthesis, the two reference clips are documented as FLEURS development recordings, while the scored texts come from test. That separation controls the project's reference selection. It does not establish that upstream Farmerline or OmniVoice training excluded the same test material. Their item-level training provenance is not sufficient here to rule out contamination.

### 3.5 Redistribution and contribution boundaries

Public benchmark material should retain its original attribution and licence. User-contributed recordings are a separate private collection governed by the recorded consent version. They are not part of the headline evaluations in this paper. Publishing a model does not imply that its underlying private recordings may also be published.

The application's reading prompts include FLORES sentences. Training on those recordings and then evaluating on related FLORES or FLEURS content would create a foreseeable leakage path. Future contribution datasets need explicit sentence-level exclusion and speaker-disjoint partitions before they can support a new benchmark.

### 3.6 Evidence eligibility

The present project does not implement the same clip-validation gate as the Kalenjin reference paper. Its evidence boundary instead follows the available artifacts: complete benchmark reports support the main tables; the fine-tuning report supports point estimates; the session-based LLM comparison supports only an exploratory subsection; development notes support descriptive negative results. Missing observations are left missing.

### 3.7 Integrity and dataset summary

The fingerprint function hashes UTF-8 text lines with a trailing newline after every line. It is not the raw-byte hash of the TSV container. The local FLORES devtest Kikamba and English columns reproduce their recorded reference hashes. Appendix A gives the full values, the report-to-table map and the commands used by the evaluation scripts.

The available evidence covers formal translation, children's story sentences and read speech. It does not provide a balanced sample of Machakos, Kitui and Makueni usage, spontaneous code-switching, noisy mobile recordings, or everyday service interactions. Those gaps define the scope of the conclusions.

## 4 Method

The research design connects construction, evaluation and improvement through separate, documented comparisons. Construction establishes baseline systems and preserves their outputs. Evaluation applies fixed references, decoding settings and scoring procedures within each experiment. Improvement adapts a selected backbone and compares it with its own base model under a matched protocol. The results of one experiment motivate the next, while differences in sentence handling prevent treating all reported scores as a single controlled comparison.

For RQ1, model variant is the comparison factor; test inputs and application decoding are shared. For RQ2, adaptation status is the comparison factor; whole-line decoding and the two test sets are shared between base and adapted checkpoints. For RQ3, scoring normalisation is the comparison factor; hypotheses and references remain the same underlying text. This design supports conclusions about the tested systems and the combined adaptation recipe. Separate ablations would be required to attribute gains to individual filters or training choices.

### 4.1 System architecture

The research implementation separates text translation, ASR and TTS behind a FastAPI service, allowing components to be evaluated independently and deployed through a common interface. The browser offers text input, microphone or uploaded-audio input, translated text, speech playback and correction submission. A Gradio Space entry point mounts the API and supplies optional GPU functions. The implementation also supports CPU execution paths and reports model identity in relevant responses.

{{ARCHITECTURE}}

Figure 1. Component architecture represented by the repository. Runtime environment variables select model IDs and fallbacks; this diagram is not a live deployment inspection. The saved component scores do not measure cumulative errors across the entire speech-translation path.

### 4.2 Base translator and language representation

The translation baselines are NLLB-200 distilled 600M, distilled 1.3B and 3.3B. English and Kikamba are represented by `eng_Latn` and `kam_Latn`. Adaptation starts from `facebook/nllb-200-distilled-1.3B`. Unlike the tokenizer reconstruction required by the Kalenjin ASR study, this project retains the pretrained NLLB vocabulary and language tags.

The application can also request Kikamba-to-Swahili translation. This paper does not report a Swahili benchmark, so the English-Kikamba results do not establish that feature's quality.

### 4.3 Training-pair construction and filtering

The clean English-Kikamba collection contains 1,415 pairs before the story holdout: 410 story pairs, 995 FLORES development pairs and 10 Tatoeba pairs. Removing the 91 held-out story pairs leaves 1,324 clean training pairs. Rule-based filtering reduces approximately 1.63 million mined OPUS pairs to 14,818 candidates. The subsequent alignment filter retains the best 60%, or 8,890 pairs in the documented run.

| Training source | Unique pairs used | Treatment |
| --- | --- | --- |
| GlotStoryBook | 319 | Ten test stories excluded |
| FLORES development | 995 | Development only; devtest excluded |
| Tatoeba | 10 | Short parallel examples |
| Filtered OPUS NLLB | 8,890 | Rule filtering, then alignment ranking |
| Total | 10,214 | Before clean-pair repetition |

Table 2. Training composition recorded by the model card and preparation code. The 14,818 OPUS candidates are an intermediate pool, not an additional training corpus.

Rule filtering targets unsuitable language, religious-heavy text, duplicates and benchmark overlap. Requiring evidence of tilde-vowel usage helps isolate a subset of Kikamba text, but can also reject valid Kikamba written without diacritics. This is a selection bias of the recipe, not a universal language-identification rule.

The 1,324 clean pairs are repeated three times, giving 3,972 clean pair presentations alongside 8,890 mined pairs. Bidirectional expansion yields 25,724 direction-specific examples per epoch. This arithmetic explains the reported training volume without confusing repeated supervision with unique data.

### 4.4 Low-rank adaptation and training configuration

LoRA is applied to attention projections and feed-forward projections. The model card reports about 23.6 million trainable parameters. Training uses a Kaggle T4 with mixed precision; the recorded duration of approximately 1.5 hours is a run description, not a controlled timing comparison. The learned adapters are merged into the released translator checkpoint.

| Setting | Value |
| --- | --- |
| Base checkpoint | NLLB-200 distilled 1.3B |
| LoRA rank and alpha | 16 and 32 |
| LoRA dropout | 0.05 |
| Target modules | q_proj, k_proj, v_proj, out_proj, fc1, fc2 |
| Learning rate | 0.0002 |
| Schedule | Cosine decay; approximately 5% warm-up |
| Batch and accumulation | 4 examples; 8 accumulation steps |
| Effective batch | 32 direction-specific examples |
| Epochs | 2 |
| Precision | fp16 on CUDA |
| Clean-pair repetition | 3 |
| Alignment retention | 0.60 |

Table 3. Adaptation settings from the saved report and training code. The documented two-epoch run corresponds to approximately 1,608 optimiser steps; the report does not preserve a complete per-step training trace.

### 4.5 Speech components

ASR converts input to 16 kHz mono and uses greedy CTC decoding. The compared systems are the Farmerline w2v-BERT 2.0 Kamba checkpoint and `facebook/mms-1b-all` with its `kam` adapter. The project evaluates these recognisers without performing a new ASR fine-tune for the main experiment.

Speech synthesis compares OmniVoice with female and male FLEURS reference clips against unadapted MMS Swahili and Kikuyu voices. The saved experiment uses the Farmerline recogniser for all generated and real recordings. A later contributor-reference option exists in the application, but that voice is not one of the two OmniVoice conditions in the reported experiment.

### 4.6 Decoding and operational fallbacks

Translation uses beam size 5, a repeated four-gram block and an output cap of twice the input-token length plus 16. The three-size baseline evaluation applies the application's sentence splitting. The fine-tuning evaluation translates each test line whole, without that splitting. These are separate matched comparisons and must remain separate in reporting.

The repository supports an int8 CTranslate2 conversion for CPU translation, optional GPU translation and an MMS Swahili TTS fallback. Those paths make service continuity possible when GPU access is unavailable, but they can change latency or voice behaviour. No throughput, uptime or cost benchmark is presented. Claims about free infrastructure describe the project's hosting design and recorded use, not a guarantee of current provider terms.

## 5 Evaluation Protocol

### 5.1 Metrics and units

Translation uses corpus chrF++ through sacreBLEU `CHRF(word_order=2)` as its primary measure, with BLEU under default 13a tokenisation as a secondary measure in the baseline report. Both are reported on a 0-100 score scale, with higher values better. They are overlap metrics, not accuracy percentages [6, 7].

Speech uses corpus character error rate and word error rate. For a chosen normalisation, the numerator is total Levenshtein edits and the denominator is total reference characters or words across the corpus. A corpus rate is not the unweighted mean of utterance-level rates. All CER and WER values in this manuscript are percentages; lower values are better.

{{EQUATION}}

### 5.2 Normalisation tiers

| Task and tier | Transformation applied to reference and hypothesis | Interpretation |
| --- | --- | --- |
| MT T0 | Original text | Raw reference agreement |
| MT T1 | Fold ĩ to i and ũ to u, including uppercase | Sensitivity to tilde-vowel spelling |
| Speech K0 | NFC, lowercase, selected punctuation to spaces, apostrophe standardisation, collapsed spaces | Retains Kikamba tilde vowels |
| Speech K1 | K0 plus removal of combining diacritics | Diacritic-insensitive recognition |

Table 4. Normalisation tiers. K1 removes diacritics generally; it is broader than MT T1. Folding is an analysis condition and should not become an instruction to discard Kikamba orthography in user-facing text.

The punctuation set and apostrophe mappings are defined in `eval/common.py`. Apostrophes are retained because they occur in the orthography. The baseline MT implementation decomposes Unicode and removes combining tilde U+0303; consequently it can also fold a tilde on letters other than i or u. The exploratory LLM scorer explicitly maps only ĩ/ũ and their uppercase forms. This small implementation difference should be unified in a future matched comparison. Keeping the same normaliser for every system within an experiment prevents different preprocessing advantages.

### 5.3 Confidence intervals

The baseline MT, ASR and TTS reports use 2,000 bootstrap resamples and report 95% intervals. The common seed is 1234; speech WER intervals use seed 1235, and ASR subgroup CER intervals use seed 1236 in the scripts. MT intervals are produced by sacreBLEU's corpus-scoring bootstrap. Speech intervals resample utterances or sampled synthesis items and recompute total errors divided by total reference length. The fine-tuning and LLM reports contain point estimates only.

These intervals measure sampling variation under the chosen resampling unit. They do not include uncertainty from reference mistakes, unknown upstream overlap, training seeds or domain shift. FLEURS recordings also share texts and potentially speakers; utterance resampling does not fully represent that clustering. Future studies should compare sentence- and speaker-clustered intervals where identifiers permit.

### 5.4 Paired comparisons and direction of the test

The MT report uses sacreBLEU paired bootstrap comparisons against the 600M baseline and selected 1.3B comparisons [11]. The speech routine jointly resamples both systems and defines the difference as error rate A minus error rate B. A negative value favours A. Its stored one-sided tail fraction is the proportion of resamples in which that difference is nonnegative.

This direction matters: the ASR report labels A as Farmerline and B as MMS and records a value of 1.0. That does not mean the systems are tied. The entire stored difference interval is positive, favouring MMS. We report the interval explicitly instead of reversing the meaning of the field. A recorded zero for TTS means no non-improving resample occurred among 2,000 draws; it is not a literal probability of zero.

### 5.5 Stratification and comparability

The ASR report includes the female and male labels supplied with FLEURS. These labels support descriptive subgroup results but not a population-wide fairness claim. No dialect-stratified benchmark is available, and an interface dialect choice does not establish that the backend uses a dialect-specific model.

The 100-sentence LLM experiment uses the first 100 FLORES devtest rows, not a fresh random sample. It compares cached session translations with a fine-tuned int8 NLLB conversion. The report's `n_examples=419` is the size of an examples pool assembled by the script; it does not prove that the imported session model saw those examples.

### 5.6 Frozen artifacts and reproduction

The three principal benchmark reports contain generating commands, metric configuration, software versions and relevant fingerprints. Fine-tuning has a separate report and training-argument record. The baseline MT references and six main output hashes were checked while preparing this manuscript. This is an integrity check of existing artifacts, not a rerun of every model or an independent replication of training.

Model revisions, tokenizers, environment locks and complete manifests would strengthen future releases. The current dependency files include version ranges, so reinstalling them later may not reproduce the historical environment exactly. Appendix A records the versions actually written to the main score reports.

### 5.7 Additional audit and cached-output evaluation

On 13 November 2026 we audited local evidence, recovered small public model artifacts at a fixed repository revision, and re-scored the existing deployed int8 translation cache. This adds new analysis of saved outputs, not a new training run. The local and public fine-tuning scores agree, but the historical matched base and adapted predictions were not recovered. Accordingly, no confidence interval for the historical adaptation effect is inferred from aggregate scores.

For the cached model, chrF++ sufficient statistics are summed and checked against sacreBLEU 2.6.0 corpus scoring. We use 2,000 paired-capable percentile bootstrap resamples with seed 1234. FLORES rows are individual resampling units; story documents are clusters, with all their lines retained whenever a document is drawn. Ten story clusters provide limited precision. A separate executable workflow now supports newly generated, revision-pinned base and adapted outputs with matched decoding and paired difference intervals. It has not yet been run on those checkpoints.

A new overlap diagnostic compares NFC-normalized, casefolded Unicode word-token sets, flagging either-language Jaccard similarity of at least 0.8. The pool includes 1,324 clean training pairs and all 14,818 OPUS candidates because the final selected OPUS manifest is unavailable. This conservative candidate-pool check differs from the historical unspecified similarity test. Excluding flagged items measures sensitivity to this diagnostic; it cannot establish absence of upstream contamination.

## 6 Results

### 6.1 Overall translation results

{{MT_TABLE}}

Table 5. Unadapted NLLB models on 1,012 FLORES-200 devtest lines with application sentence splitting. chrF++ and BLEU are higher-is-better. Brackets give stored 95% bootstrap intervals. Source: `mt_flores_devtest.json`.

Kikamba-to-English chrF++ increases from 32.35 with 600M to 34.49 with 1.3B and 34.87 with 3.3B. The 3.3B-versus-1.3B paired comparison has p=0.0685, so this experiment does not establish an advantage at the 0.05 threshold. English-to-Kikamba is different: 1.3B scores 27.97, while 3.3B falls to 24.03. The stored paired comparison between those models is approximately p=0.0005. Parameter count alone is therefore an unreliable selection rule for this application.

### 6.2 Results under orthographic normalisation

{{ORTHOGRAPHY_TABLE}}

Table 6. English-to-Kikamba sensitivity to tilde folding. Both tiers use the same 1,012 hypotheses per system. The score changes come from evaluation normalisation, not a model update.

Folding raises chrF++ by 7.60 points for 600M, 7.71 for 1.3B and 5.78 for 3.3B. The ranking remains unchanged. The result shows that orthographic treatment materially affects the score, while the raw-versus-folded gap cannot be interpreted as the fraction of meaning errors caused by spelling.

### 6.3 Fine-tuning results

{{FINETUNE_TABLE}}

Table 7. Matched base-versus-adapted evaluation with whole-line decoding. All entries are raw chrF++; no confidence intervals are stored. Source: `finetune_nllb_1.3B.json`. The base values differ from Table 5 because the decoding pipeline differs.

Fine-tuning improves all four reported conditions. The largest absolute gains are in Kikamba-to-English: +10.24 chrF++ on FLORES and +11.57 on stories. Producing Kikamba improves by +5.75 on FLORES and +2.46 on stories. The story result is relevant to a less formal domain, but the 91 sentences come from the same source collection as training stories. They do not establish broad conversational competence.

{{ADAPTATION_CHART}}

Figure 2. Historical matched whole-line scores before and after adaptation, visualizing Table 7. Points are saved corpus estimates; connecting lines show direction of change. No error bars are drawn because paired historical predictions are unavailable. These data do not isolate the contribution of alignment filtering from the rest of the adaptation recipe.

### 6.4 Speech recognition and subgroup results

{{ASR_TABLE}}

Table 8. Greedy CTC recognition on 827 FLEURS test utterances. Percentages and 95% intervals are taken from `asr_fleurs_test.json`.

At K1, MMS reduces CER by 3.60 percentage points relative to Farmerline, from 10.84% to 7.24%. The paired Farmerline-minus-MMS difference interval is [2.88, 4.30] percentage points. At K0, the corresponding interval is [1.82, 3.42]. These differences favour MMS for the tested recordings. The K0 WER values are close, illustrating that character and word metrics can emphasise different errors.

For Farmerline, female-labelled recordings have K1 CER 10.66% [9.66, 11.68], compared with 11.07% [9.88, 12.34] for male-labelled recordings. For MMS the figures are 7.53% [7.02, 8.01] and 6.86% [6.48, 7.30]. These are descriptive intervals, with no dedicated subgroup significance test in the report. Overlap neither proves equality nor establishes a population-level gender effect.

### 6.5 Speech synthesis

{{TTS_TABLE}}

Table 9. ASR round-trip results on 100 fixed FLEURS test texts, scored by the Farmerline recogniser. The real-recording row is a recogniser reference condition. Source: `tts_asr_roundtrip.json`.

The OmniVoice female and male reference conditions have K1 CER 6.75% and 6.99%, compared with 14.05% for MMS Swahili and 25.10% for MMS Kikuyu. The female-minus-Swahili paired difference interval is [-8.40, -6.14] percentage points; the male interval is [-8.09, -6.03]. Thus both OmniVoice conditions reduce error for this automatic judge.

The real-recording condition has 10.67% CER, higher than either OmniVoice condition. This does not demonstrate speech better than humans. A recogniser may find regular, clean synthetic speech easier to decode, and unknown training overlap may influence the comparison. No empty transcripts are recorded for any of the five conditions.

### 6.6 Exploratory LLM comparison

| System on the first 100 FLORES lines | Kikamba to English chrF++ | English to Kikamba T0 | English to Kikamba T1 |
| --- | --- | --- | --- |
| Fine-tuned NLLB int8 conversion | 46.08 | 35.01 | 40.94 |
| Imported Claude session outputs | 67.57 | Not available | Not available |

Table 10. Exploratory cached-output comparison. The stored session label is "Claude Opus 5.5 in a Claude Code session (no API)"; no verifiable API model snapshot is recorded. Source: `llm_compare_claude-session.json`.

The session outputs exceed the int8 NLLB condition by 21.49 chrF++ on Kikamba-to-English in this subset. The cache contains all 100 required Kikamba-to-English translations and no English-to-Kikamba translations for that session. This is a useful motivation for a controlled follow-up, but it is not a complete bidirectional evaluation, does not include uncertainty intervals, and cannot establish an overall best model. The complete generation context, potential benchmark exposure and precise model identity remain unresolved.

### 6.7 Qualitative evidence and findings

The project model card records the sentence "Ilinda yii ni yaasa" with the intended reading "this dress is long" and a model rendering "this line is long". This illustrates a lexical substitution that can leave a fluent English sentence. It is a developer-recorded example rather than a new, independently adjudicated annotation.

The combined evidence supports three practical decisions: use matched evaluations before increasing model size; retain raw and orthography-folded results together; and treat human review as a separate requirement from automatic improvement. The component experiments identify promising changes but do not measure the full user experience.

### 6.8 Additional evidence from the deployed int8 cache

The cached int8 model has translations for all 91 held-out story lines and the first 100 FLORES devtest lines in both directions. The cache is attributed to the deployed adapted model, but its historical immutable checkpoint revision is missing. These results therefore form a separate implementation-specific analysis, not a replacement for Table 7. FLORES selection is the first 100 lines, not a random sample of the full benchmark.

{{CACHED_TABLE}}

Table 11. Newly computed chrF++ estimates and 95% percentile intervals for historical cached int8 translations. Story intervals resample ten documents; FLORES intervals resample 100 lines. Folded scores remove combining tildes from predictions and references. Source: `eval/research/cached_int8_evaluation.json`.

{{CACHED_CHART}}

Figure 3. Uncertainty for the cached deployed model. The wider story intervals reflect document-cluster resampling on a small set of stories; they do not measure uncertainty over training seeds. Raw and folded scores evaluate the same predictions under different orthographic treatment.

The new candidate-overlap diagnostic flags two of 91 story items and two of 1,012 full-FLORES items. Both story matches occur in the OPUS candidate pool; both FLORES matches occur in clean training. The flagged FLORES lines are outside the first 100, so the cached FLORES analysis is unchanged. Excluding the two story candidates leaves 89 lines across ten documents: Kikamba-to-English raw chrF++ changes from 37.10 to 37.00, English-to-Kikamba raw changes from 29.16 to 29.03, and folded changes from 33.30 to 33.19. The small changes indicate limited sensitivity to these particular candidate matches, not proof that contamination is absent. Exact flagged IDs and candidate rows are preserved for review.

## 7 Analysis

### 7.1 Directional asymmetry

Both the baseline and adapted results show stronger scores when English is the target. Fine-tuning's improvement is also larger in that direction. Possible explanations include differences in pretrained target-language coverage, training-data distribution and reference variation. The present experiments do not separate those causes, so the result is best stated as an observed asymmetry rather than a linguistic explanation proven by the data.

The modest story-domain gain for English-to-Kikamba is particularly important for deployment. A large gain on formal FLORES text should not obscure the harder task of producing everyday Kikamba. Training-set expansion should therefore be guided by concrete missing vocabulary and constructions, not only by total pair count.

### 7.2 Orthographic sensitivity and semantic quality

The 352-reference presence count and the large T0-to-T1 shifts show why a single raw number is incomplete. They do not justify replacing raw evaluation with folding. Kikamba letters carry information, and an application should preserve correct written forms. A future reference audit should distinguish legitimate alternatives, omitted diacritics, transcription errors and genuine semantic disagreement.

Similarly, the larger WER than CER values in ASR are compatible with many small character differences producing whole-word mismatches. They are not a direct classification of the errors. Establishing whether mistakes are mainly orthographic, morphological, lexical or acoustic requires annotated alignments and listening checks.

### 7.3 Larger models and unsupported additions

The 3.3B translator's weaker English-to-Kikamba result persists after tilde folding, so spelling alone cannot explain its deficit. The earlier manuscript and saved outputs motivate examining added content, repetition and domain mismatch. However, the project has not published a native-speaker count of hallucinations, deletions or mistranslated entities. This paper therefore does not assign a measured hallucination rate or claim that additions explain the entire performance difference.

The baseline precision control is narrower: 600M produces identical aggregate chrF++ of 27.59 under fp32 and fp16, with 938 of 1,012 outputs identical. That checks one model and direction; it does not prove precision invariance for the 3.3B model, the adapted checkpoint or the int8 conversion.

### 7.4 Data quality and the limits of scale

Only a small fraction of the mined corpus enters the final adaptation. This makes a quality-oriented training strategy plausible, but there is no controlled comparison holding the number of pairs constant while varying each filter. The combined recipe works on the reported tests; the necessity or optimal threshold of every filter remains unmeasured.

Development notes also report a back-translation experiment using 40,000 Digital Divide Data transcript sentences. Its changes are small: story Kikamba-to-English 37.09 to 37.25, story English-to-Kikamba 29.24 to 28.73, FLORES Kikamba-to-English 44.08 to 43.89, and FLORES English-to-Kikamba 33.13 to 33.19. These use a separate run baseline and lack the main report's intervals. They are descriptive negative results, not a statistical demonstration that back-translation cannot help.

The notes identify inconsistent tilde-vowel spellings and domain mismatch as candidate causes. Further work should test normalisation and domain selection explicitly. It would be premature to conclude that all public Kikamba data is exhausted.

### 7.5 Decoding, quantisation and implementation effects

Sentence segmentation, maximum output length, repetition blocking and numerical precision are part of the evaluated system. Table 5 and Table 7 use different segmentation, while Table 10 uses an int8 implementation and a smaller subset. Their absolute scores should not be assembled into a single leaderboard without rerunning all systems on an identical pipeline.

The same principle applies to operational fallbacks. A fallback preserves access but can change the delivered voice or model. Logging the actual producing model is necessary for evaluating the service under real conditions. A future deployment study should stratify by model path and measure queue time, failures and user-perceived latency alongside quality.

### 7.6 What the negative voice experiment shows

The training documentation records an MMS voice-adaptation trial on approximately 2.2 hours from one speaker. A Kikuyu-started checkpoint reaches 32.6% ASR CER on 20 unseen sentences, compared with 13.3% for an unadapted Swahili voice and 7.2% for real recordings in that trial. This is a different 20-sentence setup from Table 9, so those percentages are not additional rows in the 100-sentence benchmark.

The trial did not justify replacing the current synthesis path. It does not establish that a dedicated Kikamba voice cannot work; the amount and quality of data, training duration, base voice and validation procedure remain variables for a future controlled experiment.

### 7.7 Answers to the research questions and transferable lessons

**RQ1 Model scale has a direction-dependent effect.** The 3.3B model does not establish an advantage over 1.3B for Kikamba-to-English at the reported threshold and performs worse for English-to-Kikamba (Table 5). For this setting, selecting a backbone by parameter count alone would miss the stronger reverse-direction baseline. Researchers extending the work should evaluate both directions before selecting a model for adaptation.

**RQ2 The combined adaptation recipe improves both evaluated domains, with unequal gains.** The base-versus-adapted comparison improves all four test conditions, with larger gains when English is the target (Table 7). The held-out-story result provides evidence beyond formal FLORES text, although it remains within the story collection's domain. The findings support further testing of this recipe and domain-specific analysis; they do not establish which training ingredient causes the gain or how much transfers to spontaneous conversation.

**RQ3 Orthography affects absolute scores without changing the tested baseline ranking.** Tilde folding adds 5.78-7.71 chrF++ points across the three baseline models, while preserving their order (Table 6). This establishes a measurable evaluation sensitivity. Reporting both tiers lets other researchers distinguish that sensitivity from a model improvement and prevents comparisons that silently use different normalisation rules.

The broader methodological lesson is to connect each claim to a matched experiment and a recoverable artifact. Model selection requires bidirectional evidence; adaptation requires an appropriate base comparison; and evaluation requires explicit orthographic and domain assumptions. These procedures can inform research on other underrepresented languages, but the Kikamba-specific numerical gains and folding rules require independent validation before transfer. The application's role is to make the resulting models usable and support future data collection; the research findings come from the comparisons above.

## 8 Limitations and Ethics

### 8.1 Automatic evaluation without systematic human validation

No reported metric directly measures whether a fluent speaker would accept a translation in context. Single-reference chrF++ can penalise valid paraphrases and reward surface overlap despite a crucial meaning error. ASR round-trip scores omit prosody, speaker similarity, emotional appropriateness and naturalness. A blinded native-speaker study should separately assess adequacy, fluency, critical errors and voice intelligibility.

### 8.2 Adaptation rather than training from scratch

The translator inherits NLLB pretraining and restrictions. The acoustic recognisers and main synthesis model are existing checkpoints. Improvement from LoRA does not imply that the project has created a new foundational language model or solved Kikamba translation generally. The evidence is specific to the listed datasets, directions and decoding settings.

### 8.3 Incomplete statistical and model provenance

The fine-tuning report lacks confidence intervals and a complete environment record. The exploratory LLM result lacks a reproducible model snapshot and full session context. The main speech bootstrap treats utterances as independent despite repeated texts and possible speaker clustering. These limits should be addressed before stronger significance, generalisation or model-ranking claims are made.

The local configuration records that the original Farmerline model was removed from the Hub and points to a private mirror. Saved recognition outputs remain inspectable, but regeneration may require access to the same weights. Access to a different ASR checkpoint is not an exact reproduction, even if the replacement improves scores.

### 8.4 Dialect and domain coverage

The experiments do not support dialect-specific conclusions. The application may collect dialect metadata, but that does not supply a dialect-balanced test set or prove adapted behaviour for the selected variety. Code-switching, spontaneous speech, noisy environments, age diversity and informal spelling all need targeted evaluation. Subgroup counts should be reported together with sample selection and uncertainty.

### 8.5 Upstream contamination and benchmark reuse

The project's split controls do not establish the contents of upstream model training. Unknown overlap is especially consequential when both the synthesis system and its judge may have encountered related read speech. Repeated tuning against the same benchmark can also influence model selection even without direct training on test examples. A new, independently curated evaluation set would provide stronger evidence of external validity.

### 8.6 Voice identity and informed consent

The FLEURS clips used as reference voices are documented as openly licensed recordings, but the existing project materials acknowledge that their speakers did not specifically consent to becoming the application's cloned voice. Data availability and model licensing are not substitutes for explicit agreement about a person's vocal identity. The repository also documents a later contributor who agreed to an application voice role; that alternative should be evaluated separately before inheriting any claims from Table 9.

The contribution flow records a consent version, a random contributor identifier and relevant metadata, with a private storage path and a withdrawal process. A random identifier does not make the voice anonymous. Contributors should understand the distinction between collecting research audio, releasing model weights and generating arbitrary new speech in their voice.

### 8.7 Governance and release boundaries

Corrections require review before entering training data, including removal of personal details and validation of meaning. Voice recordings require purpose-specific permission and clear retention practices. Removing a file from a current dataset snapshot is not the same as removing it from repository history or from already-trained weights; any withdrawal communication must describe those limits accurately.

This paper describes the implemented workflow and outstanding concerns; it does not certify legal compliance or ethics-board approval. Before a wider release, the project should document who can access private data, how withdrawal is handled, which consent versions permit each use, and how contributors can challenge generated outputs.

### 8.8 Licensing and service sustainability

The NLLB model card lists CC-BY-NC terms, and the OmniVoice card distinguishes Apache-2.0 code from non-commercial pretrained weights [9, 12]. Consequently, public accessibility should not be described as unrestricted commercial permission. Training-data attribution and per-source conditions also remain relevant. The repository's absence of a clear root code-licence statement should be resolved before asserting a particular licence for all project code.

Free hosting and community models can change availability. The archived score reports are more stable evidence than an unversioned endpoint. Sustainable replication requires model revisions, permitted weight access, pinned dependencies and preserved input-output manifests in addition to public source code.

### 8.9 Priorities for further research

The next study should create an independently reviewed everyday-language test set, split by document and speaker where relevant, with coverage across domains and varieties. It should rerun base, adapted, quantised and LLM systems under matched conditions; add bootstrap intervals for adaptation; and assess flagged near-duplicates separately. Human listening tests and an additional recogniser would reduce dependence on a single TTS judge.

Future experiments should prerecord their evaluation choices and preserve generation metadata before looking at final results. None of these proposed studies is claimed as completed here.

### 8.10 Voice contribution evidence and prospective human evaluation

The author supplied a private voice-contribution export for inspection. Its metadata describes 22 recordings from one speaker, covering 21 distinct prompt IDs and 179.85 seconds (approximately three minutes) at a declared 16 kHz sample rate. All 22 rows contain transcripts and nonempty consent-version fields. Only metadata and file inventory were inspected; the audio was neither downloaded nor perceptually assessed. Consent-version presence does not by itself verify consent scope. No participant names, voice files or detailed demographic records are released with this paper.

This export documents human participation in voice-data collection. Its schema contains no adequacy, fluency, preference or listening-quality ratings, and one speaker is not evidence of a three-reviewer translation study. The supplied export therefore does not resolve the paper's human-validation limitation.

We prepared a separate blinded diagnostic pilot with 60 distinct source pairs and three planned Kikamba-English reviewers, giving 180 planned item judgments. Four balanced strata contain 15 items each: two translation directions across stories and the cached formal sample. Every held-out story appears in both directions using different source pairs. Each reviewer receives a separately randomized order with model identity and references hidden. Anchored adequacy is primary; fluency, Kikamba orthography, critical meaning errors and disagreement are secondary. The lightweight error rubric is informed by explicit-error evaluation research [14], but is not a full MQM study or a validated Kikamba scale. No ratings have yet been collected in these forms, and no human-quality scores are reported.

## 9 Conclusion

Understand Kamba is a study of building, evaluating and improving machine translation for Kikamba, an underrepresented Kenyan language. Its research contribution combines a documented filtered-data adaptation procedure, comparative experiments and inspectable evaluation artifacts. The application provides the implementation and deployment setting in which this work can be used and extended.

The experiments answer three specific questions. Model scale has a direction-dependent effect: the largest tested model is not the strongest choice for producing Kikamba. The combined adaptation recipe improves both evaluated text domains, including +10.24 chrF++ for Kikamba-to-English on FLORES devtest and +11.57 on held-out story sentences, with smaller positive gains in the reverse direction. Orthographic normalisation changes absolute scores substantially while preserving the tested baseline ranking.

The supporting speech experiments show lower recognition error for MMS than for the Farmerline checkpoint on the evaluated FLEURS recordings, and lower ASR round-trip error for OmniVoice reference voices than for the borrowed Swahili voice. These component findings support further study of speech access to translation, while leaving human adequacy, naturalness and dialect coverage unresolved.

Researchers can reuse the adaptation recipe, inspect the saved comparisons and test alternative data, models and normalisers under the documented conditions. Further progress requires independently reviewed everyday data and matched human and automatic evaluation. The correction and contribution workflows support that research when consent, provenance and benchmark separation are maintained.

## Acknowledgments

The project builds on the work of the NLLB, FLORES, FLEURS, MMS, Farmerline and OmniVoice teams, and on public parallel material assembled by the African Storybook community and Kikamba corpus contributors. The story translations and speech recordings make these experiments possible. Tony Kipkemboi's Kalenjin ASR manuscript provides the structural and reporting reference for this paper.

## Data and Code Availability

Project repository: [Understand Kamba](https://github.com/lawmaluki/understand-kamba). Adapted model: [NLLB 1.3B Kamba fine-tune](https://huggingface.co/lawmaluki/nllb-200-1.3B-kamba-ft). Application address: [Understand Kamba web app](https://understand-kamba.vercel.app). API address: [Hugging Face Space](https://lawmaluki-understand-kamba-api.hf.space). These are project resource addresses; availability and deployed model configuration can change.

The local evidence snapshot has repository HEAD `fd66ef213d3b0a3a661ff3ac4cd36665048a4164`. The LLM comparison script, caches and session report were present as untracked local artifacts at preparation time, so that commit alone does not reproduce Table 10. Appendix A records their role explicitly. Private contribution datasets and the private ASR mirror are not included as public releases.

## References

[1] Kipkemboi, T. 2026. *Open Kalenjin Automatic Speech Recognition: Adapting Parakeet-TDT to a Low-Resource Nilotic Language*. Preprint, 2 August 2026, version supplied with this study, 47 pages. Structural and methodological reference.

[2] NLLB Team et al. 2022. *No Language Left Behind: Scaling Human-Centered Machine Translation*. arXiv:2207.04672. [Paper](https://arxiv.org/abs/2207.04672).

[3] Conneau, A., Ma, M., Khanuja, S., et al. 2022. *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech*. arXiv:2205.12446. [Paper](https://arxiv.org/abs/2205.12446).

[4] Pratap, V., Tjandra, A., Shi, B., et al. 2024. *Scaling Speech Technology to 1,000+ Languages*. Journal of Machine Learning Research 25(97), 1-52. [Article](https://jmlr.org/papers/v25/23-1318.html).

[5] Hu, E. J., Shen, Y., Wallis, P., et al. 2021. *LoRA: Low-Rank Adaptation of Large Language Models*. arXiv:2106.09685; presented at ICLR 2022. [Paper](https://arxiv.org/abs/2106.09685).

[6] Popović, M. 2017. *chrF++: words helping character n-grams*. Proceedings of WMT, 612-618. [Article](https://aclanthology.org/W17-4770/).

[7] Post, M. 2018. *A Call for Clarity in Reporting BLEU Scores*. Proceedings of WMT, 186-191. [Article](https://aclanthology.org/W18-6319/).

[8] Nekoto, W., Marivate, V., Matsila, T., et al. 2020. *Participatory Research for Low-resourced Machine Translation: A Case Study in African Languages*. Findings of EMNLP, 2144-2160. [Article](https://aclanthology.org/2020.findings-emnlp.195/).

[9] Zhu, H., Ye, L., Kang, W., et al. 2026. *OmniVoice: Towards Omnilingual Zero-Shot Text-to-Speech with Diffusion Language Models*. arXiv:2604.00688. [Model card and paper link](https://huggingface.co/k2-fsa/OmniVoice).

[10] Junczys-Dowmunt, M. 2018. *Dual Conditional Cross-Entropy Filtering of Noisy Parallel Corpora*. Proceedings of WMT Shared Task Papers, 888-895. [Article](https://aclanthology.org/W18-6478/).

[11] Koehn, P. 2004. *Statistical Significance Tests for Machine Translation Evaluation*. Proceedings of EMNLP, 388-395. [Article](https://aclanthology.org/W04-3250/).

[12] Meta AI. *NLLB-200 distilled 1.3B model card*. [Model card](https://huggingface.co/facebook/nllb-200-distilled-1.3B). Consulted 12 November 2026.

[13] Maluki, L. 2026. *Understand Kamba project artifacts*. Evaluation reports, training code, model card and contributor documentation, local snapshot described in Appendix A. [Project repository](https://github.com/lawmaluki/understand-kamba).

[14] Freitag, M., Foster, G., Grangier, D., Ratnakar, V., Tan, Q., and Macherey, W. 2021. *Experts, Errors, and Context: A Large-Scale Study of Human Evaluation for Machine Translation*. Transactions of the Association for Computational Linguistics 9, 1460-1474. [Article](https://aclanthology.org/2021.tacl-1.87/).

## Appendix A Reproducibility

### A.1 Training and evaluation commands

Run commands from the repository root in the project environment. Model generation requires the relevant checkpoints, data and hardware; the 3.3B path in the historical experiment queried an API and checked the returned model identity. A currently reconfigured endpoint cannot automatically reproduce that historical run.

```text
python eval/fetch_data.py --fleurs
python eval/mt_translate.py --system nllb-600m --device cuda
python eval/mt_translate.py --system nllb-1.3b --device cuda
python eval/mt_translate.py --system nllb-3.3b
python eval/mt_score.py
python eval/asr_eval.py --system farmerline --device cuda
python eval/asr_eval.py --system mms --device cuda
python eval/asr_eval.py --score
python eval/tts_eval.py --generate mms
python eval/tts_eval.py --generate omnivoice
python eval/tts_eval.py --score
```

The translation scorer consumes saved outputs. The ASR and TTS scoring paths also require their aligned reference data and the expected cached artifacts; consult each script before regenerating missing inputs. In particular, access to the original Farmerline weights may be required for missing TTS transcripts.

```text
python training/build_parallel.py
python training/filter_opus.py
python training/finetune_nllb.py \
  --model facebook/nllb-200-distilled-1.3B --out nllb-kam-ft
```

The preparation scripts rely on upstream resources. The repository documents an upstream corpus rewrite after the original data collection; preserve the checked-in training TSVs and their provenance when reproducing the original experiment. Re-downloading a changed upstream source is a new data version.

### A.2 Harness file inventory

| Path | Role |
| --- | --- |
| eval/common.py | Normalisers, edit distance, bootstrap, report writer |
| eval/mt_translate.py and mt_score.py | Baseline generation and translation scoring |
| eval/asr_eval.py | Recogniser generation and corpus metrics |
| eval/tts_eval.py | Fixed text sample, synthesis, ASR round trip |
| eval/outputs/mt | Baseline translation output lines |
| eval/outputs/asr | Recognition hypotheses |
| eval/outputs/tts | Synthesis sample and judge transcripts |
| eval/results | JSON reports supporting the result tables |
| training/build_parallel.py | Clean-pair preparation |
| training/filter_opus.py | Mined-pair filtering |
| training/finetune_nllb.py | Alignment selection, LoRA, matched evaluation |
| training/data | Preserved public training and test text |
| eval/llm_compare.py | Exploratory generation and cache scoring |

Table A1. Main evidence and implementation paths, relative to the repository root.

### A.3 Seeds fingerprints and environment

The common seed is 1234 and the main bootstrap count is 2,000. Speech WER intervals use seed 1235; ASR subgroup CER intervals use seed 1236. Hash each reference as UTF-8 content followed by a newline, preserving order. For the FLEURS test reference, a hashed line consists of filename, tab and text. The synthesis fingerprint is over its selected text lines.

```text
FLORES devtest Kikamba
4ca915187b3fb35c61ad2b45eddd5b8ac85f3d6723ff477c110ff06f55fba1dc
FLORES devtest English
612e9fbe87997617c0fa8fa8929654a4f49b728d96738112c2b86ef6a1d78d88
FLEURS kam_ke test
477beedb5f82d1078a4acfe9558d5d9b29066ebc8399ab76ccb3c780a191fefb
TTS 100-text sample
96f0db09f4009c7c2374f84cf1799be73e099cae001910fa61948cb01ee5ab4f
```

| Reported scoring environment | Version |
| --- | --- |
| Python | 3.12.10 |
| NumPy | 2.5.3 |
| PyTorch | 2.14.0+cpu |
| Transformers | 5.17.0 |
| sacreBLEU | 2.6.0 |
| Platform | Windows 11, build 26200 |

Table A2. Environment values stored in the three main reports. These describe the scoring process and must not be assumed to be the GPU-generation or Kaggle-training environment.

### A.4 Model and checkpoint references

| Role | Recorded identifier |
| --- | --- |
| Small baseline | facebook/nllb-200-distilled-600M |
| Adaptation base | facebook/nllb-200-distilled-1.3B |
| Large baseline | facebook/nllb-200-3.3B |
| Adapted translator | lawmaluki/nllb-200-1.3B-kamba-ft |
| Exploratory CPU conversion | lawmaluki/nllb-200-1.3B-kamba-ft-ct2-int8 |
| ASR judge and baseline | FarmerlineML/w2v-bert-2.0_kamba |
| Alternative ASR | facebook/mms-1b-all, adapter kam |
| Main synthesis model | k2-fsa/OmniVoice |
| Transfer synthesis baselines | facebook/mms-tts-swh and facebook/mms-tts-kik |

Table A3. Recorded checkpoint names. Names are not immutable revision hashes. The configured private Farmerline mirror is an access constraint, not an additional evaluated system.

### A.5 Number to artifact map

| Manuscript evidence | Source artifact | Fields or procedure |
| --- | --- | --- |
| Tables 5 and 6 | eval/results/mt_flores_devtest.json | directions, tiers, controls |
| Table 7 | eval/results/finetune_nllb_1.3B.json | base, finetuned, args, leakage_check |
| Table 8 and subgroups | eval/results/asr_fleurs_test.json | systems and paired |
| Table 9 | eval/results/tts_asr_roundtrip.json | voices and paired_vs_mms-swh |
| Table 10 | eval/results/llm_compare_claude-session.json | scores and n; compare cache coverage |
| 352 of 1,012 references | training/data/flores200_devtest.tsv | Count NFC lines containing ĩ or ũ |
| Data and LoRA settings | training/MODEL_CARD.md and training/finetune_nllb.py | Composition and configuration |
| Development negative results | training/README.md | Separate voice and back-translation notes |

Table A4. Evidence map. Table values generated from JSON are kept separate from development notes that lack equivalent uncertainty estimates.

### A.6 Evidence and validation status

The six main MT output hashes and two FLORES devtest reference hashes match their recorded reports. The session cache covers the first 100 Kikamba-to-English inputs and has no reverse-direction entries. The reference-presence count was recomputed from the fingerprinted Kikamba text using Unicode NFC and the actual ĩ/ũ code points.

Training was not rerun for this paper. Complete historical generation logs, base checkpoint revisions, native-speaker quality ratings and a paired near-duplicate-excluded adaptation effect are not supplied. The November audit adds a pinned public adapted-model inventory, cached int8 uncertainty and candidate-overlap sensitivity, and prospective human-study materials. A reader can inspect those additions while recognising the remaining replication limits.

### A.7 Reproducibility checklist

| Item | Status |
| --- | --- |
| Public benchmark names and split sizes | Recorded |
| Main test fingerprints and fixed bootstrap seed | Recorded |
| Baseline MT output fingerprints | Verified against saved report |
| Raw and normalised tiers | Reported side by side |
| Main benchmark confidence intervals | Recorded |
| Fine-tuning and LLM confidence intervals | Not recorded |
| Cached int8 uncertainty and overlap sensitivity | Computed separately in November audit |
| Matched base and adapted decoding | Recorded within the fine-tuning experiment |
| Identical decoding across all experiments | No; differences disclosed |
| Native-speaker quality study | Not completed |
| Upstream speech training overlap audit | Unresolved |
| Public access to every evaluated checkpoint | Not assured |
| Full session-based LLM provenance | Incomplete |
| Private contributor audio released | No |

Table A5. Reproducibility and validation status at the manuscript date.

## Appendix B Artifact Audit and Study Materials

### B.1 Evidence recovery and audit scope

Nine checks pass: the six main MT prediction fingerprints, two FLORES reference fingerprints, and equality of the local and public fine-tuning arguments and scores. `eval/research/artifact_audit.json` records per-file SHA-256 hashes, dataset counts and remaining gaps. The worktree contains uncommitted research additions, so repository HEAD alone does not identify every audited artifact. Small public model metadata were retrieved from revision `e42769f558379f615b3283a8a26475958275548b`; weights were not downloaded. Its inventory contains base scores and an evaluation report, but neither historical prediction files nor the final OPUS selection.

The audit distinguishes code licensing, source-data labels, model terms and participant permissions. No root code LICENSE was found, and no licence was assigned on behalf of the author. Training manifests and study samples contain source material whose terms must be considered before redistribution. Private recording metadata used for the aggregate description are kept outside the public research inventory; the summary records a metadata hash and repository revision without participant identifiers.

{{RESEARCH_FLOW}}

Figure 4. Research evidence and remaining collection steps. Audit and cached-output scoring are completed analyses. The newly pinned matched checkpoint comparison and human ratings remain prospective; their prepared workflows are not empirical results.

### B.2 Stronger evaluation and retention of artifacts

The training script now preserves baseline predictions, test pairs, selected training pairs, resolved base revision, environment and decoding settings. Baseline cache reuse requires a compatible fingerprint and complete output lengths; filter reuse additionally checks the saved selection hash. A legacy score-only cache cannot satisfy those checks. These changes improve future retention; they do not restore the missing historical predictions.

`eval/matched_finetune.py` generates outputs for one revision-pinned checkpoint at a time and saves completed batches. It checks matched test content, precision, batch size, beam settings, sentence splitting, decoder source and software versions before paired scoring. This is necessary because the maximum output length depends on padded batch input length. Outputs are scored in both directions, with raw and folded Kikamba reporting, paired adapted-minus-base intervals, story-cluster resampling and candidate-overlap exclusion. The inspected local Python runtime has CPU-only PyTorch; this expensive generation step was not performed. Run it in a suitable CUDA-enabled environment or explicitly select CPU execution.

The offline audit and pilot-material commands are:

```text
venv/Scripts/python.exe eval/research_audit.py
venv/Scripts/python.exe eval/human_study.py --build
venv/Scripts/python.exe -m unittest discover -s eval/research_tests -v
python paper/build_research_pdf.py
```

The detailed execution guide is `eval/research/README.md`. A controlled filtering ablation remains necessary: hold base revision, split, training steps and token budget fixed while comparing clean-only adaptation, randomly selected OPUS, and alignment-selected OPUS. Multiple training seeds should be reported separately. None of those unrun ablations is represented as a measured contribution in this paper.

### B.3 Human-study collection and analysis plan

Three standalone HTML forms in `eval/research/human_study/` start with blank ratings and contain no external network calls. Reviewers can save and restore drafts, skip unfamiliar items with a reason, and export JSON answers. The coordinator manifest stores the sampling seed, source IDs, system label and references; it must remain hidden from reviewers. Reviewer eligibility, compensation, contact, storage, withdrawal arrangements and rubric calibration must be established before collection. Individual ratings and contact records should remain private.

The analyser validates consent confirmation, reviewer identity codes, unique item coverage and score ranges. It reports the number of valid and skipped judgments, per-item averaged adequacy and secondary ratings, rating distributions, critical-error counts, exact rater agreement and mean absolute rater difference. Fixed-rater confidence intervals resample whole stories or individual formal items. They do not generalise from three reviewers to all Kikamba speakers. Original independent ratings must be retained if later adjudication is performed.

This initial single-system pilot can identify failure types and assess the suitability of the rubric. It cannot show that adaptation improves human preference. That extension needs newly matched base and adapted outputs, candidate identity randomization, counterbalanced presentation and a protocol frozen before collecting comparative ratings. Neither voice contribution counts nor automatically generated judgments can substitute for those observations.
