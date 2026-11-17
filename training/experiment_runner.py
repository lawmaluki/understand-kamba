"""Run one translation experiment in a fresh folder and reject stale results.

Used by both Kaggle translation notebooks. No GPU imports until the child runs.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _execute(command, repo, log_path):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", PYTHONUNBUFFERED="1")
    with log_path.open("w", encoding="utf-8") as log:
        with subprocess.Popen(command, cwd=repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                              errors="replace", bufsize=1) as process:
            for line in process.stdout:
                log.write(line)
                log.flush()
                print(line, end="", flush=True)
            return process.wait()


def load_completed_run(out):
    """A report file alone is not proof that this attempt completed."""
    out = Path(out)
    state = json.loads((out / "run_status.json").read_text(encoding="utf-8"))
    if state.get("status") != "completed":
        raise ValueError("This run did not complete; inspect training.log before reading scores.")
    report = json.loads((out / "eval_report.json").read_text(encoding="utf-8"))
    outputs = json.loads((out / "test_outputs.json").read_text(encoding="utf-8"))
    if report["args"]["model"] != state["model"]:
        raise ValueError("Report model differs from the requested model.")
    if Path(report["args"]["out"]).resolve() != out.resolve():
        raise ValueError("Report belongs to a different output directory.")
    return report, outputs


def run_translation(model, revision, out, training_args=(), repo=ROOT):
    """Never overwrite a previous experiment, even after a failed run."""
    out = Path(out).resolve()
    if any(str(arg).split("=", 1)[0] in {"--model", "--revision", "--out"} for arg in training_args):
        raise ValueError("Set model, revision and out through named arguments only.")
    out.mkdir(parents=True, exist_ok=False)
    command = [sys.executable, "training/finetune_nllb.py", "--model", model,
               "--revision", revision, "--out", str(out), *map(str, training_args)]
    revision_result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo,
                                     capture_output=True, text=True, check=True)
    state = {"status": "running", "started_utc": datetime.now(timezone.utc).isoformat(),
             "model": model, "requested_revision": revision, "command": command,
             "code_commit": revision_result.stdout.strip()}
    status_path = out / "run_status.json"
    _write(status_path, state)
    try:
        returncode = _execute(command, repo, out / "training.log")
        if returncode:
            raise subprocess.CalledProcessError(returncode, command)
        report = json.loads((out / "eval_report.json").read_text(encoding="utf-8"))
        outputs = json.loads((out / "test_outputs.json").read_text(encoding="utf-8"))
        if report["args"]["model"] != model or Path(report["args"]["out"]).resolve() != out:
            raise ValueError("Training wrote a report for a different experiment.")
        for domain, pairs in outputs["tests"].items():
            for direction in ("kam_to_en", "en_to_kam"):
                key = f"{domain}/{direction}"
                if key not in report["finetuned"] or len(outputs["outputs"].get(key, [])) != len(pairs):
                    raise ValueError(f"Incomplete predictions: {key}")
    except BaseException as error:
        state.update(status="failed", error=type(error).__name__)
        _write(status_path, state)
        raise
    state.update(status="completed", finished_utc=datetime.now(timezone.utc).isoformat())
    _write(status_path, state)
    return load_completed_run(out)
