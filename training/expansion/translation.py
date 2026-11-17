"""Prepare diverse translation review batches; import only independently approved rows.

python -m training.expansion.translation prepare --source-dir ... --out ...
python -m training.expansion.translation import --sheet ... --dry-run
"""
import argparse
import collections
import csv
import hashlib
import json
import random
from pathlib import Path
from .common import ROOT, normalize, key, stable_id, split_for, read_tsv, write_tsv, excluded_texts

FIELDS = ["id", "split", "domain", "origin", "source_ref", "source_license", "kam", "eng",
          "translated_by", "reviewed_by", "decision", "permission", "notes"]


def eligible(text, blocked):
    words = key(text).split()
    return 3 <= len(words) <= 40 and key(text) not in blocked and "http" not in text.lower() and "@" not in text


def prepare(source_dir, out, limit=300):
    if limit <= 0: raise ValueError("The review batch limit must be positive.")
    source_dir, out = Path(source_dir), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    blocked = excluded_texts()
    buckets = collections.defaultdict(list)
    seen = set()
    source_rows = read_tsv(source_dir / "ddd_sentences.tsv")
    for row in source_rows:
        text = normalize(row["kam"])
        theme = normalize(row.get("theme", "")).casefold()
        theme = {"traditional setting": "traditional settings"}.get(theme, theme)
        if theme in {"", "train"} or not eligible(text, blocked) or key(text) in seen: continue
        seen.add(key(text))
        buckets[theme].append(text)
    rng = random.Random(1234)
    for rows in buckets.values(): rng.shuffle(rows)
    selected = []
    # Round-robin topics prevents large themes from dominating the review batch.
    domains = sorted(buckets)
    while len(selected) < limit and any(buckets.values()):
        for domain in domains:
            if buckets[domain] and len(selected) < limit:
                text = buckets[domain].pop()
                selected.append(dict(id=stable_id("ddd", text), split=split_for(text), domain=domain,
                    origin="DDD transcript; English translation needed", source_ref="lawmaluki/kamba-ddd-sentences",
                    source_license="CC-BY-4.0", kam=text, eng=""))
    counts = {"ddd_source_rows": len(source_rows), "ddd_selected": len(selected)}
    for path in sorted(source_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            row = json.loads(line)
            if row["direction"] == "kam_to_en": kam, eng = row["source"], row["correction"]
            elif row["direction"] == "en_to_kam": kam, eng = row["correction"], row["source"]
            else: continue
            if key(kam) in blocked or key(eng) in blocked: continue
            selected.append(dict(id=stable_id("correction", row["id"]), split=split_for(kam), domain="app correction",
                origin="User correction; not independently reviewed", source_ref=row["id"],
                source_license="Permission required", kam=normalize(kam), eng=normalize(eng)))
    counts["corrections_selected"] = len(selected) - counts["ddd_selected"]
    prompts = json.loads((Path(__file__).parent / "everyday_prompts.json").read_text(encoding="utf-8"))
    before = len(selected)
    for domain, texts in prompts.items():
        for text in texts:
            if key(text) in blocked: continue
            selected.append(dict(id=stable_id("elicitation", text), split=split_for(text), domain=domain,
                origin="Project English prompt; Kikamba translation needed", source_ref="everyday-prompts-v1",
                source_license="Contributor permission required", kam="", eng=text))
    counts["english_prompts_selected"] = len(selected) - before
    for row in selected:
        row.update(translated_by="", reviewed_by="", decision="", permission="", notes="")
    write_tsv(out / "review.tsv", selected, FIELDS)
    counts.update(total_pending=len(selected), approved=0,
                  domains=dict(collections.Counter(r["domain"] for r in selected)),
                  splits=dict(collections.Counter(r["split"] for r in selected)),
                  note="Candidate queue only. No new checked training pairs have been added.")
    (out / "summary.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")
    manifest = source_dir / "manifest.json"
    if manifest.exists(): (out / "source_manifest.json").write_bytes(manifest.read_bytes())
    print(json.dumps(counts, indent=2))


def validate_review(rows, blocked):
    accepted, rejected, seen = [], [], set()
    text_splits = {}
    for row in rows:
        if row.get("decision", "").strip().lower() != "approve": continue
        reason = None
        kam, eng = normalize(row.get("kam", "")), normalize(row.get("eng", ""))
        translator, reviewer = (row.get(k, "").strip().casefold() for k in ["translated_by", "reviewed_by"])
        if not kam or not eng: reason = "missing translation"
        elif not translator or not reviewer or translator == reviewer: reason = "two distinct contributor/reviewer IDs required"
        elif row.get("permission", "").strip().lower() != "yes": reason = "permission not confirmed"
        elif row.get("split") not in {"train", "validation", "test"}: reason = "invalid split"
        elif not row.get("source_license", "").strip() or "required" in row["source_license"].lower(): reason = "licence/permission label needs completing"
        elif key(kam) in blocked or key(eng) in blocked: reason = "overlaps existing training/evaluation text"
        elif (key(kam), key(eng)) in seen: reason = "duplicate pair"
        if reason:
            rejected.append({"id": row.get("id"), "reason": reason}); continue
        for text in [kam, eng]:
            previous = text_splits.setdefault(key(text), row["split"])
            if previous != row["split"]: raise ValueError("A sentence appears in different splits; resolve the review sheet before importing.")
        seen.add((key(kam), key(eng)))
        accepted.append({**row, "kam": kam, "eng": eng})
    return accepted, rejected


def import_review(sheet, dry_run=False):
    sheet = Path(sheet)
    accepted, rejected = validate_review(read_tsv(sheet), excluded_texts())
    counts = dict(collections.Counter(r["split"] for r in accepted))
    print(json.dumps({"accepted": len(accepted), "by_split": counts, "rejected": rejected, "dry_run": dry_run}, indent=2))
    if dry_run or not accepted: return
    if rejected: raise ValueError("Resolve rejected approved rows before importing; nothing was written.")
    batch = hashlib.sha256(sheet.read_bytes()).hexdigest()[:12]
    target = ROOT / "training/data/community"
    target.mkdir(exist_ok=True)
    exports = []
    for split in ["train", "validation", "test"]:
        rows = [r for r in accepted if r["split"] == split]
        if not rows: continue
        name = f"expansion-{batch}.tsv" if split == "train" else f"test-expansion-{batch}-{split}.tsv"
        path = target / name
        if path.exists(): raise FileExistsError(path)
        exports.append((path, [{"kam": r["kam"], "eng": r["eng"], "source": f"community:expansion-{batch}",
                       "license": r["source_license"], "doc": r["id"]} for r in rows]))
    for path, rows in exports:
        write_tsv(path, rows, ["kam", "eng", "source", "license", "doc"])
        print("Wrote",path)
    (sheet.parent / f"import-{batch}.json").write_text(json.dumps({"accepted": accepted,"counts": counts},ensure_ascii=False,indent=2),encoding="utf-8")
    print("Next: python training/build_parallel.py. Files prefixed test- remain excluded from training.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    p = sub.add_parser("prepare"); p.add_argument("--source-dir", required=True); p.add_argument("--out", required=True); p.add_argument("--limit", type=int, default=300)
    p = sub.add_parser("import"); p.add_argument("--sheet", required=True); p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "prepare": prepare(args.source_dir, args.out, args.limit)
    else: import_review(args.sheet, args.dry_run)


if __name__ == "__main__": main()
