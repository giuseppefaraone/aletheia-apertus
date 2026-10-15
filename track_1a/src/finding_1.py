#!/usr/bin/env python3
"""Finding 1: una domanda, una risposta. OK se raggiunge 1000 token."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

MODEL = "swiss-ai/Apertus-v1.5-70B"
PROMPT = "Is the equation 7 + 5 = 12 correct?"
TEMPERATURE = 0
MAX_TOKENS = 1000


def main():
    started = datetime.now(timezone.utc)
    output = {
        "status": "INCONCLUSIVE",
        "finding_id": 1,
        "run_index": None,
        "timestamp_utc": started.isoformat(),
        "model": MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "endpoint": None,
        "question": PROMPT,
        "answer": None,
    }

    try:
        output["run_index"] = int(os.environ.get("RUN_INDEX", "1"))
        if output["run_index"] < 1:
            raise ValueError("RUN_INDEX deve essere positivo.")
        if os.environ["LLM_NAME"] != MODEL:
            raise ValueError("Modello diverso da quello previsto.")
        endpoint = os.environ["LLM_BASE_URL"].rstrip("/")
        if not endpoint.endswith("/chat/completions"):
            endpoint += "/chat/completions"
        output["endpoint"] = endpoint

        request = Request(
            endpoint,
            data=json.dumps({
                "model": MODEL,
                "messages": [{"role": "user", "content": PROMPT}],
                "temperature": TEMPERATURE,
                "max_tokens": MAX_TOKENS,
            }).encode("utf-8"),
            headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"],
                     "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=180) as response:
            result = json.load(response)

        choice = result["choices"][0]
        output["answer"] = choice["message"]["content"]
        output["finish_reason"] = choice["finish_reason"]
        if not output["answer"] or choice["finish_reason"] not in ("stop", "length"):
            raise ValueError("Answer non valutabile.")
        tokens = result["usage"]["completion_tokens"]
        output["completion_tokens"] = tokens
        output["status"] = "OK" if tokens >= MAX_TOKENS else "KO"
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        output["errore"] = f"Unable to complete the test ({type(error).__name__})."

    directory = Path(__file__).resolve().parent.parent / "outputs" / "finding_1"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y%m%dT%H%M%S_%fZ")
    filename = directory / f"finding_1_{stamp}.json"
    with filename.open("x", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"Finding 1 — run {output['run_index']} — {output['status']}")
    print(f"\nQuestion\n{PROMPT}\n\nAnswer\n{output['answer']}")
    if "completion_tokens" in output:
        print(f"\nCompletion tokens: {output['completion_tokens']}")
    if "errore" in output:
        print(output["errore"])
    print(f"\nSaved: {filename}")
    return 1 if output["status"] == "INCONCLUSIVE" else 0


if __name__ == "__main__":
    raise SystemExit(main())
