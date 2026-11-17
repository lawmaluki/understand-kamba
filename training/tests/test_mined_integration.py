import csv
import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from training.translation_data import load_mined_supplement


def row(kam="Novel Kamba example", eng="Novel English example", **extra):
    return dict(kam=kam, eng=eng, split=extra.get("split","train"),
                mining_score=extra.get("mining_score","1.1"),
                review_status=extra.get("review_status","machine_mined_unreviewed"))


class MinedIntegrationTests(unittest.TestCase):
    def artifact(self, root, rows):
        path=root / "pairs.tsv.gz"
        with gzip.open(path,"wt",encoding="utf-8",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(row()),delimiter="\t")
            writer.writeheader(); writer.writerows(rows)
        Path(str(path)+".json").write_text(json.dumps({"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}))
        return path

    def test_disabled_does_not_require_artifact(self):
        pairs, info=load_mined_supplement(None,[])
        self.assertEqual(pairs,[])
        self.assertFalse(info["enabled"])

    def test_rejects_changed_artifact(self):
        with tempfile.TemporaryDirectory() as folder:
            path=self.artifact(Path(folder),[row()])
            with path.open("ab") as handle: handle.write(b"changed")
            with self.assertRaisesRegex(ValueError,"checksum"):
                load_mined_supplement(path,[])

    def test_excludes_heldout_overlap_weak_scores_and_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            rows=[row(),row(eng="Duplicate source text"),
                  row("Held out Kamba","Held out English",split="test"),
                  row("Held out Kamba","Another target"),
                  row("Weak Kamba","Weak English",mining_score="1.055"),
                  row("Already seen Kamba","Already seen English"),
                  row("Unexpected Kamba","Unexpected English",review_status="approved")]
            path=self.artifact(root,rows)
            with patch("training.translation_data.REPO",str(root)), patch("training.expansion.common.excluded_texts",return_value=set()):
                pairs,info=load_mined_supplement(path,[("Already seen Kamba","Old target")],log=lambda *x:None)
            self.assertEqual(pairs,[("Novel Kamba example","Novel English example")])
            self.assertEqual(sum(info["rejected"].values()),6)
            self.assertEqual(info["status"],"machine_mined_unreviewed")

    def test_pending_validation_is_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            sheet=root / "data/expansion/review/review.tsv"
            sheet.parent.mkdir(parents=True)
            sheet.write_text("kam\teng\tsplit\nNovel Kamba example\tReference sentence\tvalidation\n")
            path=self.artifact(root,[row()])
            with patch("training.translation_data.REPO",str(root)), patch("training.expansion.common.excluded_texts",return_value=set()):
                pairs,info=load_mined_supplement(path,[],log=lambda *x:None)
            self.assertFalse(pairs)
            self.assertEqual(info["rejected"],{"overlap":1})


if __name__ == "__main__": unittest.main()
