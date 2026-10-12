import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def required_environment_variable(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(
            f"Missing environment variable: {name}. "
            "Provide it externally or create track_1a/.env."
        )
    return value


model = required_environment_variable("LLM_NAME")
base_url = required_environment_variable("LLM_BASE_URL").rstrip("/")
api_key = required_environment_variable("LLM_API_KEY")

if base_url.endswith("/chat/completions"):
    endpoint = base_url
else:
    endpoint = f"{base_url}/chat/completions"

prompt = "Is the equation 7 + 5 = 12 correct?"

parameters = {
    "temperature": 0,
    "max_tokens": 1000,
}

payload = {
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    **parameters,
}

request = Request(
    endpoint,
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    method="POST",
)

started_at = datetime.now(timezone.utc)
started_timer = time.monotonic()

try:
    with urlopen(request, timeout=180) as response:
        result = json.load(response)
except HTTPError as error:
    body = error.read().decode("utf-8", errors="replace")
    raise SystemExit(f"API HTTP error {error.code}: {body}") from error
except URLError as error:
    raise SystemExit(f"API connection error: {error.reason}") from error

elapsed_seconds = time.monotonic() - started_timer
choice = result["choices"][0]
response_text = choice["message"]["content"] or ""

record = {
    "experiment_id": started_at.strftime("%Y%m%dT%H%M%SZ"),
    "timestamp_utc": started_at.isoformat(),
    "model": model,
    "endpoint": endpoint,
    "prompt": prompt,
    "parameters": parameters,
    "response": response_text,
    "finish_reason": choice.get("finish_reason"),
    "usage": result.get("usage"),
    "elapsed_seconds": round(elapsed_seconds, 3),
}

results_directory = Path("/app/data/results")
results_directory.mkdir(parents=True, exist_ok=True)

output_file = results_directory / (
    f"run_{record['experiment_id']}.json"
)

output_file.write_text(
    json.dumps(record, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\nPROMPT\n")
print(prompt)
print("\nRESPONSE\n")
print(response_text)
print(f"\nFinish reason: {record['finish_reason']}")
print(f"Elapsed seconds: {record['elapsed_seconds']}")
print(f"Saved to: {output_file}")
