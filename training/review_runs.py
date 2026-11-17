"""Read existing translation run evidence; never download or execute models.

python -m training.review_runs path/to/run [path/to/another/run]
"""
import argparse
import json
from pathlib import Path


def read_run(folder):
    folder = Path(folder)
    report = json.loads((folder / "eval_report.json").read_text(encoding="utf-8"))
    output_path = folder / "test_outputs.json"
    outputs = json.loads(output_path.read_text(encoding="utf-8")) if output_path.exists() else {}
    status_path = folder / "run_status.json"
    state = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
    if state and state.get("status") != "completed":
        raise ValueError(f"{folder}: run is {state.get('status')!r}; do not interpret its results as completed.")
    return {"folder": str(folder), "report": report, "outputs": outputs,
            "completion": state.get("status", "unknown: historical report only")}


def changed_predictions(left, right):
    """Only compare paired predictions when exact test content and order match."""
    if not left.get("tests") or left.get("tests") != right.get("tests"):
        raise ValueError("Test text/order differ or are missing; predictions cannot be paired.")
    result = {}
    for domain, rows in left["tests"].items():
        for direction in ("kam_to_en", "en_to_kam"):
            key = f"{domain}/{direction}"
            a = left.get("outputs", {}).get(key, [])
            b = right.get("outputs", {}).get(key, [])
            if len(a) != len(rows) or len(b) != len(rows):
                raise ValueError(f"Missing or incomplete predictions: {key}")
            result[key] = {"changed": sum(x != y for x, y in zip(a, b)), "total": len(rows)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    runs = [read_run(p) for p in args.runs]
    for run in runs:
        report = run["report"]
        print("\nRun:", run["folder"], "Completion:", run["completion"])
        print("Model:", report.get("args", {}).get("model", "unknown"))
        print("Revision:", report.get("provenance", {}).get("resolved_revision", "unknown"))
        for key, score in report.get("finetuned", {}).items():
            base = report.get("base", {}).get(key)
            print(key, "base=", base, "adapted=", score,
                  "delta=", None if base is None else round(score - base, 4))
        outputs = run["outputs"]
        if outputs.get("base_outputs"):
            baseline = {"tests": outputs["tests"], "outputs": outputs["base_outputs"]}
            print("Changed from baseline:", json.dumps(changed_predictions(baseline, outputs)))
        else:
            print("Baseline predictions unavailable; equal scores do not establish identical outputs.")
    if len(runs) > 1:
        first = runs[0]
        for other in runs[1:]:
            print("\nCompare:", first["folder"], "vs", other["folder"])
            for key in ["tests_sha256", "decoding", "decoder_sha256", "environment", "device"]:
                a = first["report"].get("provenance", {}).get(key)
                b = other["report"].get("provenance", {}).get(key)
                print(key, "unknown" if a is None or b is None else "same" if a == b else "DIFFERENT")
            try:
                print("Changed outputs:", json.dumps(changed_predictions(first["outputs"], other["outputs"])))
            except ValueError as error:
                print("Cannot pair:", error)
            print("This is an artifact comparison, not a significance test or a new training result.")


if __name__ == "__main__":
    main()
