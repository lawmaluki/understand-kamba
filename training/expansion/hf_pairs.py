"""Audit the public HF OPUS-derived CSV and prepare unapproved review candidates."""
import argparse
import collections
import csv
import gzip
import hashlib
import json
import math
import random
import re
from pathlib import Path
from training.filter_opus import keep, MIN_SCORE
from .common import ROOT, key, normalize, read_tsv, split_for, stable_id
from .common import excluded_texts, write_tsv
from .translation import FIELDS

REPO = "michsethowusu/english-kamba_sentence-pairs"
REVISION = "b06abd3c5401b5fe6e4e43efd820be84eb31d303"
FILENAME = "English-Kamba_Sentence-Pairs.csv"
TOPICS = {
    "health": "doctor hospital nurse medicine sick health patient clinic",
    "school": "school teacher student lesson classroom homework learn education",
    "work and money": "work job money buy sell price pay business shop market",
    "home and family": "home family mother father child children parent husband wife house",
    "food and farming": "food eat drink water cook farm farmer seed harvest crop rain",
    "travel": "travel bus road car train airport journey town village transport",
    "technology": "phone computer internet message website password email television radio",
}


def topic(text):
    words = set(key(text).split())
    for label, keywords in TOPICS.items():
        if words.intersection(keywords.split()): return label
    return "general (topic needs review)"


def score_of(row):
    # The original CSV uses score; the Parquet viewer calls it similarity.
    try: value = float(row.get("score", row.get("similarity", "")))
    except (ValueError, TypeError): return None
    return value if math.isfinite(value) else None


def audit(source, out, limit=300, min_score=1.05):
    if limit <= 0 or not math.isfinite(min_score): raise ValueError("Invalid review settings")
    source, out = Path(source), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    blocked = excluded_texts()
    # Exclude pending review sheets too, to avoid duplicate work across batches.
    pending_files = sorted((ROOT / "data/expansion").glob("**/review.tsv"))
    for path in pending_files:
        for row in read_tsv(path):
            blocked.update(key(row[c]) for c in ("kam", "eng") if row.get(c))
    baseline = set()
    with gzip.open(ROOT / "training/data/opus_filtered.tsv.gz", "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            baseline.add((key(row["kam"]), key(row["eng"])))
    matched = set()
    counts = collections.Counter()
    buckets, bucket_counts = collections.defaultdict(list), collections.Counter()
    seen_kam, seen_eng = set(), set()
    rng = random.Random(1234)
    fields = FIELDS + ["mining_score"]
    with source.open(encoding="utf-8-sig", newline="") as handle, (out / "candidate_pool.tsv").open("x", encoding="utf-8", newline="") as pool:
        reader = csv.DictReader(handle)
        if not {"English", "Kamba"}.issubset(reader.fieldnames or []): raise ValueError("Missing language columns")
        writer = csv.DictWriter(pool, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        for index, raw in enumerate(reader, 1):
            counts["source_rows"] += 1
            eng, kam = normalize(raw.get("English")), normalize(raw.get("Kamba"))
            k, e = key(kam), key(eng)
            pair = k, e
            if pair in baseline:
                matched.add(pair)
                counts["rows_matching_existing_opus_pair"] += 1
            if k in blocked or e in blocked:
                counts["excluded_existing_or_pending_text"] += 1; continue
            score = score_of(raw)
            if score is None or score < min_score:
                counts["excluded_score"] += 1; continue
            reason = keep(eng, kam)
            if reason:
                counts["excluded_" + reason] += 1; continue
            if re.findall(r"\d+", eng) != re.findall(r"\d+", kam):
                counts["excluded_number_mismatch"] += 1; continue
            if k in seen_kam or e in seen_eng:
                counts["excluded_duplicate_side"] += 1; continue
            seen_kam.add(k); seen_eng.add(e)
            domain = topic(eng)
            row = {f: "" for f in fields}
            row.update(id=stable_id(REPO, kam + "\0" + eng), split=split_for(kam), domain=domain,
                       origin="OPUS-NLLB mined pair; not human checked", source_ref=f"{REPO}@{REVISION}/{FILENAME}:record={index}",
                       source_license="Source licence verification required", kam=kam, eng=eng, mining_score=score,
                       notes="Topic is a keyword suggestion. Confirm language, meaning and source terms. " +
                             ("Below the previous 1.06 mining cutoff; review candidate only." if score < MIN_SCORE else ""))
            writer.writerow(row)
            counts["candidate_pool"] += 1
            counts["candidate_below_previous_cutoff" if score < MIN_SCORE else "candidate_at_previous_cutoff"] += 1
            bucket_counts[domain] += 1
            bucket = buckets[domain]
            if len(bucket) < limit: bucket.append(row)
            else:
                replacement = rng.randrange(bucket_counts[domain])
                if replacement < limit: bucket[replacement] = row
            if index % 100000 == 0: print(f"Scanned {index:,} rows", flush=True)
    for bucket in buckets.values(): rng.shuffle(bucket)
    selected = []
    while len(selected) < limit and any(buckets.values()):
        for domain in sorted(buckets):
            if buckets[domain] and len(selected) < limit: selected.append(buckets[domain].pop())
    write_tsv(out / "review.tsv", selected, fields)
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""): digest.update(chunk)
    report = {"repo": REPO, "revision": REVISION, "source_file": FILENAME,
              "source_bytes": source.stat().st_size, "source_sha256": digest.hexdigest(),
              "counts": dict(counts), "baseline_unique_pairs": len(baseline),
              "baseline_unique_pairs_found": len(matched), "review_rows": len(selected),
              "candidate_topics": dict(bucket_counts),
              "review_topics": dict(collections.Counter(r["domain"] for r in selected)),
              "review_splits": dict(collections.Counter(r["split"] for r in selected)),
              "mining_score_cutoff": min_score, "previous_cutoff": MIN_SCORE,
              "filter_sha256": hashlib.sha256((ROOT / "training/filter_opus.py").read_bytes()).hexdigest(),
              "pending_sheets_excluded": [str(p.relative_to(ROOT)) for p in pending_files],
              "approved_pairs": 0, "note": "Heuristic screening only; no training files changed. Scores are not probabilities. Licence unconfirmed in source card."}
    (out / "audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=300)
    parser.add_argument("--min-score", type=float, default=1.05)
    args = parser.parse_args()
    audit(args.source, args.out, args.limit, args.min_score)


if __name__ == "__main__": main()
