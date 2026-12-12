"""Run the practice-only model screen against a local Ollama server."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from scripts.prepare_benchmark import DATA, read_rows
from scripts.preview_prompts import practice_variants


MODELS = {"4b": "qwen3:4b-instruct-2507-q4_K_M", "9b": "qwen3.5:9b-q4_K_M"}
CONDITIONS = {
    ("records_only", "visible"),
    ("records_only", "hidden"),
    ("verified_catalog", "hidden"),
}
OPTIONS = {"temperature": 0, "seed": 6415, "num_ctx": 4096, "num_predict": 128}
SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["Match", "Non-match"]},
        "source_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["verdict", "source_ids"],
    "additionalProperties": False,
}
MODEL_BUDGET_SECONDS = 600
CALL_TIMEOUT_SECONDS = 45


def now():
    return datetime.now(timezone.utc).isoformat()


def api(port, path, payload=None, timeout=10):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(f"http://127.0.0.1:{port}/api/{path}", data, {"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def score(reply, allowed_ids):
    try:
        answer = json.loads(reply["message"]["content"])
    except (TypeError, KeyError, json.JSONDecodeError):
        return None, None, "unreadable"
    if not isinstance(answer, dict):
        return None, None, "unreadable"
    verdict = answer.get("verdict")
    if verdict not in ("Match", "Non-match"):
        verdict = None
    sources = answer.get("source_ids")
    if "source_ids" not in answer:
        status = "missing"
    elif not isinstance(sources, list) or any(
        not isinstance(item, str) or item not in allowed_ids for item in sources
    ):
        status = "invalid"
    else:
        status = "valid" if sources else "valid_empty"
    return verdict, sources, status


def try_question(port, payload):
    attempts = []
    for _ in range(2):
        started = time.monotonic()
        at = now()
        try:
            reply = api(port, "chat", payload, timeout=CALL_TIMEOUT_SECONDS)
        except HTTPError as exc:
            with exc:
                error = exc.read().decode(errors="replace")
            attempts.append({"started_at": at, "seconds": time.monotonic() - started,
                             "error": f"HTTP {exc.code}: {error}"})
            break
        except (URLError, TimeoutError, ConnectionError) as exc:
            attempts.append({"started_at": at, "seconds": time.monotonic() - started,
                             "error": str(exc)})
        except (ValueError, OSError) as exc:
            attempts.append({"started_at": at, "seconds": time.monotonic() - started,
                             "error": str(exc)})
            break
        else:
            attempts.append({"started_at": at, "seconds": time.monotonic() - started,
                             "reply": reply})
            return reply, attempts
    return None, attempts


def run(port, size, output):
    model = MODELS[size]
    questions = [
        q for q in practice_variants()
        if (q["catalog_condition"], q["listing_field_state"]) in CONDITIONS
    ]
    if len(questions) != 24 or len({q["pair_id"] for q in questions}) != 8:
        raise ValueError("The agreed schedule must contain 24 questions for eight practice pairs.")
    labels = {
        row["pair_id"]: {"1": "Match", "0": "Non-match"}[row["label"]]
        for row in read_rows(DATA / "practice" / "pairs.csv", {"pair_id", "label"})
    }
    tags = api(port, "tags")["models"]
    model_info = next((item for item in tags if item["name"] == model), None)
    if not model_info:
        raise ValueError(f"Pull {model} into the local Ollama installation first.")
    settings = {"model": model, "stream": False, "format": SCHEMA, "options": OPTIONS,
                "keep_alive": "10m"}
    if size == "9b":
        settings["think"] = False
    manifest = {
        "model": model_info,
        "ollama_version": api(port, "version")["version"],
        "platform": platform.platform(),
        "hardware_model": subprocess.check_output(["sysctl", "-n", "hw.model"], text=True).strip(),
        "memory_bytes": int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True)),
        "settings": settings,
        "model_time_budget_seconds": MODEL_BUDGET_SECONDS,
        "request_timeout_seconds": CALL_TIMEOUT_SECONDS,
        "planned_questions": len(questions),
        "input_sha256": {
            name: hashlib.sha256((DATA / name).read_bytes()).hexdigest()
            for name in ("raw/tableA.csv", "raw/tableB.csv", "practice/pairs.csv", "practice/evidence.jsonl")
        },
    }
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        if manifest != json.loads(manifest_path.read_text(encoding="utf-8")):
            raise ValueError("Existing run settings differ. Choose a fresh output directory.")
    else:
        save(manifest_path, manifest)
    for number, question in enumerate(questions, start=1):
        path = output / f"{number:02}.json"
        if path.exists():
            continue
        payload = {**settings, "messages": question["messages"]}
        reply, attempts = try_question(port, payload)
        verdict, sources, citation_status = score(reply, question["visible_source_ids"])
        result = {
            "question": question,
            "known_answer": labels[question["pair_id"]],
            "verdict": verdict,
            "source_ids": sources,
            "citation_status": citation_status if reply is not None else "request_failed",
            "attempts": attempts,
        }
        save(path, result)
        print(f"{model} {number}/{len(questions)} {verdict or 'no verdict'}", flush=True)
    snapshot_path = output / "loaded-models.json"
    if not snapshot_path.exists():
        save(snapshot_path, api(port, "ps"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", choices=MODELS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    try:
        run(args.port, args.size, args.output)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Model comparison failed: {exc}\n")


if __name__ == "__main__":
    main()
