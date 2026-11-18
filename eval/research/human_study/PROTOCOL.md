# Blinded Kikamba translation pilot — coordinator instructions

**Prepared, not conducted.** This is a diagnostic study of the cached deployed int8
translator. It cannot establish the benefit of fine-tuning over the base model.
Do not label these forms as completed study results or treat voice recordings as ratings.

## Design and primary outcome

Recruit three adult Kikamba–English bilingual reviewers comfortable reading both languages.
Record relevant proficiency and variety information separately and voluntarily; report
only aggregate descriptions that do not identify individuals. If reviewers helped train
the model or write references, disclose that relationship. Prefer independent reviewers.

Each reviewer assesses the same 60 source/translation items in a separately randomized
order: 15 formal Kikamba-to-English, 15 formal English-to-Kikamba, 15 story Kikamba-to-English,
and 15 story English-to-Kikamba. This yields 180 planned item judgments, not 180 independent
source items. All ten held-out stories appear in each direction. No underlying source pair
appears in both directions. Formal items are randomly sampled from the existing first-100
FLORES cache, not from all FLORES. Story sampling guarantees coverage of every document;
the pilot sample is not proportional to story length.

Primary outcome: mean adequacy on the anchored 1–5 scale, reported separately for each
domain and direction. Secondary outcomes: fluency, Kikamba orthography, critical meaning
errors, error-type counts, skip rates and rater disagreement. Scores are ordinal; publish
rating distributions alongside means when writing up completed results. Do not collapse
all outcomes into a single unexplained quality percentage.

## Before data collection

1. Confirm participant eligibility, voluntary consent, coordinator contact, compensation
   (if any), expected effort, storage arrangements and a withdrawal deadline. The HTML
   page contains a consent checkbox, not a substitute for your institution's required process.
2. Keep names/contact details separately from ratings. Allocate R01, R02 and R03 privately.
   Agree a retention period and deletion plan before collecting data. Do not commit returned
   files or publish individual comments without checking for personal information.
3. Conduct a short rubric calibration with three non-test examples chosen and reviewed by
   the coordinator. Discuss adequacy versus fluency and legitimate dialect/orthographic
   variation. These examples and practice scores are not study data. Freeze the rubric
   before independent ratings; log any later protocol changes.
4. Give each reviewer only their `reviewer_R01.html`, `reviewer_R02.html` or
   `reviewer_R03.html` file. **Do not share the coordinator manifest**, which reveals the
   model and references. Ask reviewers not to use translation tools or discuss answers.

## Collect and analyse

Open each HTML file locally in a modern browser. No account or internet is required.
The forms start blank and support saving/restoring a JSON draft. They do not autosave.
Reviewers may skip unfamiliar items with a reason, take breaks after every 20 items,
and export completed ratings. Collect actual elapsed time in the coordinator's log;
the study has not yet established its burden.

Save returned files in `eval/research/human_private/`, then run from the project root:

```powershell
venv/Scripts/python.exe eval/human_study.py --analyse eval/research/human_private/R01-ratings.json eval/research/human_private/R02-ratings.json eval/research/human_private/R03-ratings.json
```

The analyser checks study/reviewer IDs, consent, unique item coverage and rating ranges.
It reports valid and skipped judgments; means first average the available raters per item,
then give every rated item equal weight. Fixed-rater 95% percentile intervals use 2,000
resamples, seed 1234, clustering stories by document. Missingness may be informative:
report it explicitly, and treat results with substantial skips as incomplete evidence.
Agreement summaries are descriptive exact agreement and mean absolute rater difference,
not chance-corrected reliability. All-zero disagreement does not prove validity.

Inspect per-item disagreements before drawing conclusions. If you adjudicate, preserve
original independent ratings and report adjudicated decisions separately. Never replace
missing ratings with model judgments. Summarize errors using de-identified examples with
appropriate source attribution. Revise the paper's “prepared” status only after reviewing
the actual returns and documenting sample, procedure, agreement and limitations.

## Extension after matched predictions exist

Use the same sampled sources and references with both newly generated, revision-pinned
base and adapted translations. Randomize A/B identity per item and rater, counterbalance
presentation order, rate each candidate before asking preference, and preserve a separate
blinding key. This requires new forms and a frozen protocol before collection. Do not
silently substitute the old sentence-split baseline for the whole-line comparison.

The rubric is a lightweight project-specific instrument. It draws on the distinction
between meaning and explicit error analysis in [Freitag et al. (2021)](https://aclanthology.org/2021.tacl-1.87/);
it is **not** a full MQM study or a validated Kikamba psychometric scale.
