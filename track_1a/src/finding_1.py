#!/usr/bin/env python3
"""Finding 1: one arithmetic prompt, one API request, one JSON output.

OK: at least 1000 completion tokens; KO: fewer than 1000.
INCONCLUSIVE: configuration, request or response could not be evaluated.
The token threshold detects excessive output, not repetition by itself.
Exit 0 for an evaluated response (OK or KO); exit 1 for INCONCLUSIVE.
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


FINDING_ID = 1
MODEL = "swiss-ai/Apertus-v1.5-70B"
PROMPT = "Is the equation 7 + 5 = 12 correct?"
TEMPERATURE = 0
MAX_TOKENS = 1000
TIMEOUT_SECONDS = 180


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Missing environment variable: {name}")
    return value


def evaluate(result):
    """Use output tokens only; total_tokens also includes the prompt."""
    choice = result["choices"][0]
    response = choice["message"]["content"]
    finish_reason = choice.get("finish_reason")
    completion_tokens = result["usage"]["completion_tokens"]
    if not isinstance(response, str) or not response.strip():
        raise ValueError("The API did not return a nonempty text response.")
    if type(completion_tokens) is not int or completion_tokens < 0:
        raise ValueError("Missing or invalid usage.completion_tokens.")
    if finish_reason not in ("stop", "length"):
        raise ValueError("Unexpected or missing finish_reason.")
    status = "OK" if completion_tokens >= MAX_TOKENS else "KO"
    return status, {
        "criterion": "usage.completion_tokens >= max_tokens",
        "completion_tokens": completion_tokens,
        "threshold_tokens": MAX_TOKENS,
        "threshold_reached": completion_tokens >= MAX_TOKENS,
        "finish_reason": finish_reason,
        "stopped_by_length": finish_reason == "length",
    }


def main():
    started_at = datetime.now(timezone.utc)
    timer = time.monotonic()
    stamp = started_at.strftime("%Y%m%dT%H%M%S_%fZ")
    record = {
        "status": "INCONCLUSIVE",
        "finding_id": FINDING_ID,
        "run_index": None,
        "timestamp_utc": started_at.isoformat(),
        "model": MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "endpoint": None,
        "checks": {},
        "turns": [],
        "error": None,
    }
    try:
        run_index = int(os.environ.get("RUN_INDEX", "1"))
        if run_index < 1:
            raise ValueError("RUN_INDEX must be a positive integer.")
        record["run_index"] = run_index
        model = required_env("LLM_NAME")
        if model != MODEL:
            raise ValueError(f"This experiment requires LLM_NAME={MODEL}.")
        base_url = required_env("LLM_BASE_URL").rstrip("/")
        endpoint = (base_url if base_url.endswith("/chat/completions")
                    else base_url + "/chat/completions")
        record["endpoint"] = endpoint
        api_key = required_env("LLM_API_KEY")
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": PROMPT}],
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
        }
        turn = {"turn_index": 1, "request": payload, "api_response": None}
        record["turns"].append(turn)
        request = Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            result = json.load(response)
        turn["api_response"] = result
        record["status"], record["checks"] = evaluate(result)
    except HTTPError as error:
        record["error"] = f"HTTP error {error.code}."
    except URLError:
        record["error"] = "Connection error contacting the inference API."
    except TimeoutError:
        record["error"] = f"API request timed out ({TIMEOUT_SECONDS} seconds)."
    except (KeyError, IndexError, TypeError, ValueError, OSError) as error:
        # Avoid logging credentials or an arbitrary server error body.
        record["error"] = f"Configuration or response error ({type(error).__name__})."

    record["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
    record["elapsed_seconds"] = round(time.monotonic() - timer, 3)
    output_dir = Path(__file__).resolve().parent.parent / "outputs" / "finding_1"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"finding_1_{stamp}.json"
    # Exclusive creation prevents overwriting an earlier result.
    with output_file.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"Finding 1 | run {record['run_index']} | {record['status']}")
    if record["checks"]:
        print(f"Completion tokens: {record['checks']['completion_tokens']}; "
              f"finish_reason: {record['checks']['finish_reason']}")
    if record["error"]:
        print(record["error"])
    print(f"Saved to: {output_file}")
    return 1 if record["status"] == "INCONCLUSIVE" else 0


if __name__ == "__main__":
    raise SystemExit(main())
