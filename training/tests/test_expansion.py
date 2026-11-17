import io
import contextlib
from types import SimpleNamespace
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from training.expansion.common import key, write_tsv
from training.expansion.translation import FIELDS, validate_review, import_review
from training.expansion.voice import screen_audio, prepare, recorded_gender, collection_path


def approved(**updates):
    row = dict(id="example", kam="Kamba example sentence", eng="English example sentence",
               split="train", translated_by="translator-a", reviewed_by="reviewer-b",
               permission="yes", source_license="CC-BY-4.0", decision="approve")
    row.update(updates)
    return row


class ReviewTests(unittest.TestCase):
    def test_overlap_normalizes_diacritics_and_punctuation(self):
        self.assertEqual(key("M\u0169nd\u0169!"), key("mundu"))
        rows, rejected = validate_review([approved()], {key("KAMBA example sentence!")})
        self.assertFalse(rows)
        self.assertIn("overlaps", rejected[0]["reason"])

    def test_review_requirements(self):
        for change in [dict(eng=""), dict(reviewed_by="translator-a"), dict(permission=""),
                       dict(source_license="Permission required"), dict(split="unknown")]:
            with self.subTest(change=change):
                rows, rejected = validate_review([approved(**change)], set())
                self.assertFalse(rows)
                self.assertEqual(len(rejected), 1)
        self.assertEqual(len(validate_review([approved()], set())[0]), 1)

    def test_cross_split_sentence_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_review([approved(), approved(id="second", eng="Another translation", split="test")], set())

    def test_pending_creates_no_training_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sheet = root / "review.tsv"
            write_tsv(sheet, [approved(decision="")], FIELDS)
            with patch("training.expansion.translation.ROOT", root), patch("training.expansion.translation.excluded_texts", return_value=set()):
                import_review(sheet)
            self.assertFalse((root / "training").exists())

    def test_import_preserves_licence_and_holds_out_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "training/data").mkdir(parents=True)
            sheet = root / "review.tsv"
            write_tsv(sheet, [approved(), approved(id="held", kam="Other Kamba text", eng="Other English text", split="test")], FIELDS)
            with patch("training.expansion.translation.ROOT", root), patch("training.expansion.translation.excluded_texts", return_value=set()):
                import_review(sheet)
            files = list((root / "training/data/community").glob("*.tsv"))
            self.assertEqual(len(files), 2)
            self.assertEqual(sum(p.name.startswith("test-") for p in files), 1)
            self.assertTrue(all("CC-BY-4.0" in p.read_text() for p in files))


class VoiceTests(unittest.TestCase):
    def wav(self, samples):
        import soundfile as sf
        output = io.BytesIO()
        sf.write(output, samples, 16000, format="WAV", subtype="PCM_16")
        return output.getvalue()

    def test_audio_screen_rejects_silence_clipping_and_short_clips(self):
        import numpy as np
        for samples, reason in [(np.zeros(32000), "near_silence"),
                                (np.ones(32000), "clipping"),
                                (np.zeros(100), "duration_outside_1_20_seconds")]:
            self.assertEqual(screen_audio(self.wav(samples))[1], reason)

    def test_valid_audio_produces_pcm_wave(self):
        import numpy as np
        import soundfile as sf
        result, reason = screen_audio(self.wav(0.1 * np.sin(np.arange(32000) * 2 * np.pi * 220 / 16000)))
        self.assertIsNone(reason)
        self.assertEqual(result[1], 2)
        info = sf.info(io.BytesIO(result[0]))
        self.assertEqual((info.samplerate, info.channels, info.subtype), (16000, 1, "PCM_16"))

    def test_gender_uses_metadata_only(self):
        self.assertEqual(recorded_gender(" Female "), "female")
        self.assertEqual(recorded_gender("M"), "male")
        self.assertIsNone(recorded_gender("unknown"))
        self.assertIsNone(recorded_gender("kamba_F_66"))
        path = collection_path("../../unsafe", "shared sentence", "clip", "female")
        self.assertNotIn("..", path.parts)

    def test_gender_collections_keep_speakers_and_resume(self):
        import numpy as np
        text = "A shared spoken sentence"
        def example(speaker, gender, frequency):
            samples = 0.1 * np.sin(np.arange(32000) * 2 * np.pi * frequency / 16000)
            return dict(speaker_name=speaker, gender=gender, transcripts=text,
                        filename=speaker + ".wav", audio={"bytes": self.wav(samples)})
        items = [example("male-one", "Male", 220), example("female-one", "F", 330),
                 example("male-two", "m", 440), example("unknown-one", None, 550)]
        items.append(items[0])
        batch = SimpleNamespace(to_pylist=lambda: items)
        arrow = SimpleNamespace(memory_map=lambda *args: contextlib.nullcontext(None),
                                ipc=SimpleNamespace(open_stream=lambda stream: [batch]))
        plan = dict(access="approved", revision="fixture", files=[{"path":"shard.arrow", "bytes":100}])
        with tempfile.TemporaryDirectory() as folder:
            with patch("training.expansion.voice.source_plan", return_value=(plan, None)), patch.dict("sys.modules", {"pyarrow": arrow}), patch("huggingface_hub.hf_hub_download", return_value="fixture.arrow") as download, patch("training.expansion.voice.excluded_texts", return_value=set()):
                self.assertTrue(prepare(folder, split_by_gender=True))
                first = (Path(folder) / "metadata.jsonl").read_bytes()
                self.assertTrue(prepare(folder, split_by_gender=True))
                self.assertEqual((Path(folder) / "metadata.jsonl").read_bytes(), first)
                self.assertEqual(download.call_count, 1)
                with self.assertRaises(ValueError): prepare(folder)
            all_rows = [json.loads(line) for line in first.decode().splitlines()]
            self.assertEqual(len(all_rows), 3)
            self.assertEqual(len({r["split"] for r in all_rows}), 1)
            for gender, count in [("male", 2), ("female", 1)]:
                base = Path(folder) / gender
                rows = [json.loads(line) for line in (base / "metadata.jsonl").read_text().splitlines()]
                self.assertEqual(len(rows), count)
                self.assertTrue(all((base / r["file_name"]).is_file() for r in rows))
                self.assertTrue(all(r["gender"] == gender for r in rows))
                self.assertEqual(len({r["speaker_id"] for r in rows}), count)

    def test_gated_source_does_not_start_audio_processing(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("training.expansion.voice.source_plan", return_value=({"access": "blocked", "http_status":403}, None)):
                self.assertFalse(prepare(folder))
            self.assertFalse((Path(folder) / "metadata.jsonl").exists())


class HFPairsTests(unittest.TestCase):
    def test_score_aliases_and_invalid_values(self):
        from training.expansion.hf_pairs import score_of
        self.assertEqual(score_of({"score": "1.055"}), 1.055)
        self.assertEqual(score_of({"similarity": 1.2}), 1.2)
        self.assertIsNone(score_of({"score": "nan"}))
        self.assertIsNone(score_of({"score": "bad"}))

    def test_audit_excludes_overlap_and_leaves_candidates_unapproved(self):
        import csv
        import gzip
        from training.expansion.hf_pairs import audit
        from training.expansion.common import read_tsv
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / "training/data"
            data.mkdir(parents=True)
            (root / "training/filter_opus.py").write_text("fixture filter")
            with gzip.open(data / "opus_filtered.tsv.gz", "wt", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["kam", "eng"], delimiter="\t")
                writer.writeheader()
                writer.writerow({"kam":"Known Kamba sentence", "eng":"Known English sentence"})
            pending = root / "data/expansion/pending"
            pending.mkdir(parents=True)
            write_tsv(pending / "review.tsv", [{"kam":"Pending Kamba sentence", "eng":""}], ["kam","eng"])
            source = root / "source.csv"
            examples = [
                (1.1,"Known English sentence","Known Kamba sentence"),
                (1.1,"Pending English sentence","Pending Kamba sentence"),
                (1.055,"I work every day","Novel Kamba sentence one"),
                (1.1,"The school opens today","Novel Kamba sentence two"),
                (1.1,"Another English meaning","Novel Kamba sentence one"),
                ("nan","Invalid score sentence","Invalid Kamba score"),
                (1.1,"There are 2 people","There are 3 people"),
            ]
            with source.open("w",encoding="utf-8",newline="") as f:
                writer=csv.writer(f); writer.writerow(["score","English","Kamba"]); writer.writerows(examples)
            with patch("training.expansion.hf_pairs.ROOT",root), patch("training.expansion.hf_pairs.excluded_texts",return_value={key("Known Kamba sentence")}), patch("training.expansion.hf_pairs.keep",return_value=None):
                report = audit(source,root / "out",limit=2)
            self.assertEqual(report["baseline_unique_pairs_found"],1)
            self.assertEqual(report["counts"]["candidate_pool"],2)
            self.assertEqual(report["counts"]["candidate_below_previous_cutoff"],1)
            rows=read_tsv(root / "out/review.tsv")
            self.assertEqual(len(rows),2)
            self.assertTrue(all(not r["decision"] and not r["permission"] for r in rows))
            self.assertTrue(all("required" in r["source_license"] for r in rows))
            self.assertEqual(len({r["domain"] for r in rows}),2)


if __name__ == "__main__": unittest.main()
