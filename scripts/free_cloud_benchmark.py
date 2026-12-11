"""Measure fresh API requests for an installed local model without printing secrets."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+")
    parser.add_argument("--runs", type=int, default=3, choices=range(1, 11))
    args = parser.parse_args()
    key_path = Path(__file__).resolve().parents[1] / ".free-cloud/api-key"
    headers = {"X-API-Key": key_path.read_text().strip(), "Content-Type": "application/json"}
    base = "http://127.0.0.1:8000"
    with urlopen(Request(base + "/api/models", headers=headers), timeout=10) as response:
        installed = json.load(response)["engines"].get("ollama", [])
    unknown = [model for model in args.models if model not in installed]
    if unknown:
        parser.error("Model must be installed locally: " + ", ".join(unknown))
    for model in args.models:
        for run in range(1, args.runs + 1):
            payload = json.dumps({
                "engine": "ollama", "model": model, "message": "Give three uses for a pencil.",
                "temperature": 0, "max_tokens": 48,
            }).encode()
            start = perf_counter()
            first = None
            completed = False
            with urlopen(Request(base + "/api/chat/stream", payload, headers), timeout=180) as response:
                for line in response:
                    event = json.loads(line)
                    if event["type"] == "error":
                        raise RuntimeError("Local inference failed")
                    if event["type"] == "token" and first is None:
                        first = perf_counter()
                    if event["type"] == "done":
                        completed = True
            if not completed or first is None:
                raise RuntimeError("Model returned no complete answer")
            print(json.dumps({"model": model, "run": run,
                              "first_token_ms": round((first - start) * 1000),
                              "total_ms": round((perf_counter() - start) * 1000)}), flush=True)


if __name__ == "__main__":
    main()
