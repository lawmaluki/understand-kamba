import csv
import gzip
import hashlib
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def normalize(text):
    text = unicodedata.normalize("NFC", text or "")
    return " ".join(text.translate(str.maketrans({"\u00ee": "\u0129", "\u00fb": "\u0169", "\u016b": "\u0169", "\u2019": "'", "\u2018": "'"})).split())


def key(text):
    # Conservative overlap screen: capitalization, punctuation and diacritics
    # do not turn an existing sentence into a new training example.
    text = unicodedata.normalize("NFD", normalize(text).casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", text, re.UNICODE))


def stable_id(source, text):
    return hashlib.sha256((source + "\0" + key(text)).encode()).hexdigest()[:20]


def split_for(text):
    bucket = int(hashlib.sha256(("kamba-expansion-v1\0" + key(text)).encode()).hexdigest()[:8], 16) % 100
    return "train" if bucket < 80 else "validation" if bucket < 90 else "test"


def read_tsv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_tsv(path, rows, fields):
    path = Path(path)
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def excluded_texts():
    blocked = set()
    paths = list((ROOT / "training/data").glob("*.tsv"))
    paths += list((ROOT / "training/data/community").glob("*.tsv"))
    paths += [ROOT / "eval/everyday/sentences.tsv"]
    for path in paths:
        if path.exists():
            for row in read_tsv(path):
                for column in ("kam", "eng", "swh"):
                    if row.get(column): blocked.add(key(row[column]))
    opus = ROOT / "training/data/opus_filtered.tsv.gz"
    if opus.exists():
        with gzip.open(opus, "rt", encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                blocked.update(key(row[column]) for column in ("kam", "eng") if row.get(column))
    return blocked
