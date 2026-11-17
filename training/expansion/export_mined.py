"""Export an explicitly labelled experimental mined supplement, never clean data."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from training.filter_opus import clean, keep
from .common import ROOT, read_tsv, key, excluded_texts


def export(pool, source, out):
    pool, source, out = Path(pool), Path(source), Path(out)
    report = json.loads((pool.parent / "audit.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024*1024), b""): digest.update(chunk)
    if digest.hexdigest() != report["source_sha256"]: raise ValueError("Source CSV does not match audit")
    if out.exists() or Path(str(out)+".json").exists(): raise FileExistsError(out)
    blocked = excluded_texts()
    for sheet in (ROOT / "data/expansion").glob("**/review.tsv"):
        for row in read_tsv(sheet):
            if row.get("split") in {"test", "validation"}:
                blocked.update(key(row[c]) for c in ("kam", "eng") if row.get(c))
    rows = read_tsv(pool)
    blocked.update(key(r[c]) for r in rows if r["split"] != "train" for c in ("kam", "eng"))
    candidates = {int(r["source_ref"].rsplit("record=",1)[1]): r for r in rows
                  if r["split"] == "train" and float(r["mining_score"]) >= 1.06
                  and not any(key(r[c]) in blocked for c in ("kam", "eng"))}
    accepted = []
    rejected_raw = 0
    with source.open(encoding="utf-8-sig", newline="") as handle:
        for index, raw in enumerate(csv.DictReader(handle), 1):
            if index not in candidates: continue
            # Check ORIGINAL spelling before mapping diacritics; otherwise foreign
            # words containing circumflex vowels can accidentally pass a Kikamba heuristic.
            if keep(clean(raw["English"]), clean(raw["Kamba"])) is not None:
                rejected_raw += 1; continue
            accepted.append({**candidates[index], "review_status": "machine_mined_unreviewed"})
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["kam","eng","split","mining_score","review_status","source_ref","source_license"]
    with out.open("xb") as binary:
        with gzip.GzipFile(fileobj=binary,mode="wb",mtime=0,filename="") as compressed:
            with io.TextIOWrapper(compressed,encoding="utf-8",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=fields,delimiter="\t",extrasaction="ignore")
                writer.writeheader(); writer.writerows(accepted)
    metadata = {"repo": report["repo"], "revision": report["revision"],
                "source_sha256": report["source_sha256"], "pool_sha256": hashlib.sha256(pool.read_bytes()).hexdigest(),
                "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "pairs":len(accepted),
                "raw_language_screen_rejected": rejected_raw, "mining_score_cutoff":1.06,
                "split":"train", "review_status":"machine_mined_unreviewed",
                "source_license":"Unconfirmed in HF card; source terms need verification before redistribution",
                "note":"Experimental supplement; model alignment filter still required. No human quality certification."}
    Path(str(out)+".json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    print(json.dumps(metadata,indent=2))
    return metadata


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool",required=True); parser.add_argument("--source",required=True); parser.add_argument("--out",required=True)
    args=parser.parse_args(); export(args.pool,args.source,args.out)
