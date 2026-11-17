"""Translation data loading and fixed held-out splits. No model or GPU required.

Pairs are (Kikamba, English); back-translation adds English -> Kikamba only.
The split seed stays fixed so changing the model does not change the test set.
"""
import csv
import gzip
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SEED = 1234
KAM, ENG = "kam_Latn", "eng_Latn"


def load_data(n_test_stories: int):
    with open(os.path.join(HERE, "data", "kam_eng.tsv"), encoding="utf-8") as f:
        clean = list(csv.DictReader(f, delimiter="\t"))
    stories = sorted({r["doc"] for r in clean if r["source"] == "glotstorybook"})
    test_docs = set(random.Random(SEED).sample(stories, n_test_stories))
    story_test = [(r["kam"], r["eng"]) for r in clean if r["doc"] in test_docs]
    clean_train = [(r["kam"], r["eng"]) for r in clean if r["doc"] not in test_docs]

    with gzip.open(os.path.join(HERE, "data", "opus_filtered.tsv.gz"), "rt", encoding="utf-8") as f:
        opus = [(r["kam"], r["eng"]) for r in csv.DictReader(f, delimiter="\t")]

    # FLORES-200 devtest from Meta's official release (training/data/flores200_devtest.tsv).
    with open(os.path.join(HERE, "data", "flores200_devtest.tsv"), encoding="utf-8") as f:
        flores_test = [(r["kam"], r["eng"]) for r in csv.DictReader(f, delimiter="	")]
    return clean_train, opus, story_test, flores_test


def load_back_translation(args, tests, log=print):
    """Back-translated pairs as English -> Kikamba examples: machine English as the source, real
    Kikamba as the target, so the model learns to write natural Kikamba. Test sentences (the
    everyday test set and the held-out tests) are never included."""
    if not args.bt_file:
        return []
    excluded = {t.strip() for pair in tests for t in pair}
    everyday = os.path.join(REPO, "eval", "everyday", "sentences.tsv")
    if os.path.exists(everyday):
        with open(everyday, encoding="utf-8") as f:
            excluded |= {r["kam"].strip() for r in csv.DictReader(f, delimiter="\t")}
    with open(args.bt_file, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["kam"].strip() not in excluded and r["eng"].strip()]
    random.Random(SEED).shuffle(rows)
    rows = rows[:8 if args.smoke else args.bt_max]
    log(f"back-translated pairs: {len(rows):,} (after excluding {len(excluded):,} test sentences)")
    return [(r["eng"], r["kam"], ENG, KAM) for r in rows]



def load_mined_supplement(path, existing_pairs, log=print):
    """Load explicitly selected, unreviewed mined training rows; protect held-out text.

    These pairs must still pass model alignment filtering. They are never clean pairs.
    """
    if not path: return [], {"enabled": False, "loaded": 0}
    import hashlib
    import json
    import math
    from pathlib import Path
    from training.expansion.common import key, excluded_texts
    artifact = Path(path)
    metadata_path = Path(str(artifact) + ".json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    if metadata.get("sha256") != digest:
        raise ValueError("Mined supplement checksum differs from its provenance record.")
    blocked = excluded_texts()
    blocked.update(key(text) for pair in existing_pairs for text in pair)
    # Pending held-out review rows must remain held out before community import too.
    for sheet in Path(REPO, "data/expansion").glob("**/review.tsv"):
        with sheet.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                if row.get("split") in {"test", "validation"}:
                    blocked.update(key(row[c]) for c in ("kam", "eng") if row.get(c))
    with gzip.open(artifact, "rt", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    # Block held-out text even if it also appears under a train label in this file.
    blocked.update(key(r[c]) for r in rows if r.get("split") != "train" for c in ("kam", "eng") if r.get(c))
    pairs, seen, rejected = [], set(), {}
    for row in rows:
        kam, eng = row.get("kam", "").strip(), row.get("eng", "").strip()
        try: score = float(row.get("mining_score", ""))
        except ValueError: score = float("nan")
        reason = None
        if row.get("split") != "train": reason = "held_out"
        elif not kam or not eng: reason = "empty"
        elif not math.isfinite(score) or score < 1.06: reason = "score"
        elif row.get("review_status") != "machine_mined_unreviewed": reason = "unexpected_status"
        elif key(kam) in blocked or key(eng) in blocked: reason = "overlap"
        elif key(kam) in seen or key(eng) in seen: reason = "duplicate"
        if reason:
            rejected[reason] = rejected.get(reason, 0) + 1
            continue
        pairs.append((kam, eng)); seen.update([key(kam), key(eng)])
    details = {"enabled": True, "file": str(artifact), "sha256": digest,
               "source": metadata, "loaded": len(pairs), "rejected": rejected,
               "status": "machine_mined_unreviewed"}
    log(f"Additional mined pairs: {len(pairs):,}; excluded {rejected}. Alignment filtering follows.")
    return pairs, details
