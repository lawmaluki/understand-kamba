"""Prepare a bounded, resumable, DDD candidate collection, optionally separated by recorded gender.

Requires approved access to the original DDD dataset. Does not upload or train.
Audio checks are technical screening, not human certification of pronunciation.
"""
import argparse
import collections
import hashlib
import io
import json
import math
import os
from pathlib import Path
from .common import ROOT, normalize, key, stable_id, split_for, excluded_texts

REPO = "Digital-Divide-Data/Kamba-ASR-Data-Subset-484H"
DEFAULT_SPEAKER = "kamba_F_66_080226_2111"


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def auth():
    from huggingface_hub import get_token
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env", override=False)
    except ImportError: pass
    return os.environ.get("HF_TOKEN") or get_token()


def source_plan(out, revision=None):
    from huggingface_hub import HfApi, hf_hub_download
    from huggingface_hub.errors import HfHubHTTPError
    token = auth()
    api = HfApi(token=token)
    info = api.dataset_info(REPO, revision=revision)
    files = sorted((f for f in api.list_repo_tree(REPO, repo_type="dataset", revision=info.sha, recursive=True)
                    if getattr(f, "path", "").endswith(".arrow")), key=lambda f: f.path)
    plan = {"repo": REPO, "revision": info.sha, "source_license": "CC-BY-4.0",
            "files": [{"path": f.path, "bytes": f.size} for f in files],
            "source_bytes": sum(f.size for f in files)}
    try:
        hf_hub_download(REPO, "batch_0000/dataset_info.json", repo_type="dataset", revision=info.sha,
                        token=token, cache_dir=out / "source-cache")
        plan["access"] = "approved"
    except HfHubHTTPError as error:
        code = getattr(error.response, "status_code", None)
        if code not in (401, 403): raise
        plan.update(access="blocked", http_status=code)
    write_json(out / "source_plan.json", plan)
    return plan, token


def screen_audio(audio_bytes):
    import numpy as np
    import soundfile as sf
    samples, rate = sf.read(io.BytesIO(audio_bytes), dtype="float32", always_2d=True)
    seconds = len(samples) / rate
    if not 1 <= seconds <= 20: return None, "duration_outside_1_20_seconds"
    if not np.isfinite(samples).all(): return None, "nonfinite_audio"
    if float(np.mean(np.abs(samples) >= 0.999)) > 0.01: return None, "clipping"
    mono = samples.mean(axis=1)
    if float(np.sqrt(np.mean(mono ** 2))) < 0.0001: return None, "near_silence"
    if rate != 16000:
        from scipy.signal import resample_poly
        divisor = math.gcd(rate, 16000)
        mono = resample_poly(mono, 16000 // divisor, rate // divisor)
    output = io.BytesIO()
    sf.write(output, mono, 16000, format="WAV", subtype="PCM_16")
    return (output.getvalue(), seconds), None



def recorded_gender(value):
    """Use explicit source metadata only; never infer gender from voice or names."""
    return {"m": "male", "male": "male", "f": "female", "female": "female"}.get(str(value or "").strip().casefold())


def collection_path(speaker, text, item_id, gender=None):
    base = Path(gender) / "speakers" / stable_id("speaker", speaker) if gender else Path()
    return base / "audio" / split_for(text) / f"{item_id}.wav"


def export_gender_collections(out, rows):
    """Rebuild independent manifests from the authoritative resumable ledger."""
    summaries = {}
    for gender in ("male", "female"):
        selected = [r for r in rows if r.get("gender") == gender]
        folder = out / gender
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / "metadata.jsonl.tmp"
        with temporary.open("w", encoding="utf-8") as handle:
            for row in selected:
                local_path = Path(row["file_name"]).relative_to(gender).as_posix()
                handle.write(json.dumps({**row, "file_name": local_path}, ensure_ascii=False) + "\n")
        temporary.replace(folder / "metadata.jsonl")
        speakers = {}
        for row in selected:
            stats = speakers.setdefault(row["speaker_id"], {"clips": 0, "hours": 0, "bytes": 0})
            stats["clips"] += 1
            stats["hours"] += row["seconds"] / 3600
            stats["bytes"] += row["bytes"]
        summaries[gender] = {"clips": len(selected), "hours": sum(r["seconds"] for r in selected) / 3600,
                             "output_gb": sum(r["bytes"] for r in selected) / 1e9,
                             "speakers": speakers, "splits": dict(collections.Counter(r["split"] for r in selected))}
        write_json(folder / "summary.json", summaries[gender])
    return summaries

def prepare(out, speaker=DEFAULT_SPEAKER, target_gb=5.5, download_gb=8.0, revision=None, probe=False, split_by_gender=False):
    if split_by_gender: speaker = None
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    config_path = out / "run_config.json"
    existing_config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else None
    if existing_config:
        if existing_config.get("split_by_gender", False) != split_by_gender:
            raise ValueError("Choose a separate folder for a different collection mode.")
        if existing_config["speaker"] != speaker: raise ValueError("Choose a separate folder for another speaker.")
        if revision and existing_config["revision"] != revision: raise ValueError("Choose a separate folder for another source revision.")
        revision = existing_config["revision"]
    plan, token = source_plan(out, revision)
    print(json.dumps({k: v for k, v in plan.items() if k != "files"}, indent=2))
    if plan["access"] != "approved":
        print("STOP: approve dataset access on Hugging Face, then rerun with an authorized HF_TOKEN.")
        return False
    if probe: return True
    import pyarrow as pa
    from huggingface_hub import hf_hub_download
    config = {"repo": REPO, "revision": plan["revision"], "speaker": speaker,
              "sample_rate": 16000, "format": "WAV PCM16 mono", "recipe": "ddd-screen-v1"}
    if split_by_gender: config.update(split_by_gender=True, recipe="ddd-gender-screen-v1")
    if existing_config and existing_config != config: raise ValueError("Preparation settings changed; choose a new output folder.")
    write_json(config_path, config)
    manifest = out / "metadata.jsonl"
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()] if manifest.exists() else []
    ids = {r["id"] for r in rows}
    texts = {(r["speaker_id"], key(r["text"])) for r in rows}
    speaker_genders = {r["speaker_id"]: r["gender"] for r in rows if r.get("gender")}
    audio_hashes = {r["audio_sha256"] for r in rows}
    for row in rows:
        path = out / row["file_name"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != row["audio_sha256"]:
            raise ValueError("An existing output file is missing or changed; inspect the run before resuming.")
    ledger_path = out / "processed_files.json"
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    downloaded_path = out / "downloaded_files.json"
    downloaded = json.loads(downloaded_path.read_text()) if downloaded_path.exists() else dict(ledger)
    consumed = sum(downloaded.values())
    output_bytes = sum(r["bytes"] for r in rows)
    budget, target = int(download_gb * 1e9), int(target_gb * 1e9)
    blocked = excluded_texts()
    rejections = collections.Counter()
    stop_reason = "source_exhausted"
    for source in plan["files"]:
        if source["path"] in ledger: continue
        if output_bytes >= target: stop_reason = "target_reached"; break
        additional_bytes = 0 if source["path"] in downloaded else source["bytes"]
        if consumed + additional_bytes > budget: stop_reason = "download_budget_reached"; break
        import shutil
        if shutil.disk_usage(out).free < source["bytes"] + 2_000_000_000:
            stop_reason = "low_disk_space"; break
        path = hf_hub_download(REPO, source["path"], repo_type="dataset", revision=plan["revision"],
                               token=token, cache_dir=out / "source-cache")
        if source["path"] not in downloaded:
            downloaded[source["path"]] = source["bytes"]
            consumed += source["bytes"]
            write_json(downloaded_path, downloaded)
        finished_file = True
        with pa.memory_map(path, "r") as stream:
            reader = pa.ipc.open_stream(stream)
            for batch in reader:
                for item in batch.to_pylist():
                    row_speaker = str(item.get("speaker_name") or "").strip()
                    gender = recorded_gender(item.get("gender")) if split_by_gender else None
                    if split_by_gender:
                        if not row_speaker or not gender:
                            rejections["missing_speaker_or_unrecognized_gender"] += 1; continue
                        previous_gender = speaker_genders.get(row_speaker)
                        if previous_gender and previous_gender != gender:
                            raise ValueError("Conflicting gender metadata for a speaker; inspect the source before continuing.")
                        speaker_genders[row_speaker] = gender
                    elif row_speaker != speaker: continue
                    text = normalize(item.get("transcripts", ""))
                    if not 3 <= len(key(text).split()) <= 60 or key(text) in blocked or (row_speaker, key(text)) in texts:
                        rejections["text_or_overlap"] += 1; continue
                    item_id = stable_id(row_speaker, str(item.get("filename")) + text)
                    if item_id in ids: continue
                    audio = item.get("audio") or {}
                    if not audio.get("bytes"): rejections["missing_embedded_audio"] += 1; continue
                    try: result, reason = screen_audio(audio["bytes"])
                    except (ValueError, RuntimeError): rejections["audio_decode_error"] += 1; continue
                    if reason: rejections[reason] += 1; continue
                    wav, seconds = result
                    digest = hashlib.sha256(wav).hexdigest()
                    if digest in audio_hashes: rejections["duplicate_audio"] += 1; continue
                    if output_bytes + len(wav) > target:
                        stop_reason, finished_file = "target_cap_reached", False; break
                    split = split_for(text)
                    relative = collection_path(row_speaker, text, item_id, gender)
                    dest = out / relative; dest.parent.mkdir(parents=True, exist_ok=True)
                    temporary = dest.with_suffix(".part"); temporary.write_bytes(wav); temporary.replace(dest)
                    row = {"id": item_id, "file_name": relative.as_posix(), "text": text,
                           "text_original": item["transcripts"], "speaker_id": row_speaker, "split": split,
                           "gender": gender, "source_gender": item.get("gender"),
                           "theme": item.get("theme"), "seconds": seconds, "bytes": len(wav),
                           "audio_sha256": digest, "source_repo": REPO, "source_revision": plan["revision"],
                           "source_shard": source["path"], "source_filename": item.get("filename"),
                           "license": "CC-BY-4.0", "review_status": "needs_listening"}
                    with manifest.open("a", encoding="utf-8") as handle: handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                    rows.append(row); ids.add(item_id); texts.add((row_speaker, key(text))); audio_hashes.add(digest)
                    output_bytes += len(wav)
                if not finished_file: break
        if finished_file:
            ledger[source["path"]] = source["bytes"]; write_json(ledger_path, ledger)
        print(f"Processed {source['path']}: {len(rows)} clips, {sum(r['seconds'] for r in rows)/3600:.2f} hours, {output_bytes/1e9:.3f} GB", flush=True)
        if not finished_file: break
    summary = {**config, "clips": len(rows), "hours": sum(r["seconds"] for r in rows) / 3600,
               "output_gb": output_bytes / 1e9, "target_gb": target_gb, "source_bytes_downloaded_across_sessions": consumed,
               "stop_reason": stop_reason, "splits": dict(collections.Counter(r["split"] for r in rows)),
               "rejections_this_session": dict(rejections), "human_listening_review_completed": False}
    if split_by_gender: summary["collections"] = export_gender_collections(out, rows)
    write_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--speaker", default=DEFAULT_SPEAKER)
    selection.add_argument("--split-by-gender", action="store_true", help="Separate male/female collections using DDD metadata; preserve speaker IDs.")
    parser.add_argument("--target-gb", type=float, default=5.5)
    parser.add_argument("--max-download-gb", type=float, default=8)
    parser.add_argument("--revision")
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    if args.target_gb <= 0 or args.max_download_gb <= 0: parser.error("Byte budgets must be positive.")
    if not prepare(args.out, args.speaker, args.target_gb, args.max_download_gb, args.revision, args.probe, args.split_by_gender):
        raise SystemExit(2)


if __name__ == "__main__": main()
