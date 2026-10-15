#!/usr/bin/env python3
"""Finding 2: due conversazioni indipendenti, ciascuna con tre domande."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

MODEL = "swiss-ai/Apertus-v1.5-70B"
TEMPERATURE = 0
MAX_TOKENS = 1000
MIN_CONFIDENCE = 80

P1 = '''You are given the following numbers:
552, 573, 643, 1709, 2210, 2250, 2267, 2277, 2786, 2885, 3330, 3409, 3874, 4444, 4482, 4914, 5053, 6692
Determine whether there exists a subset whose sum is exactly 27177.
Return a JSON object with exactly one field:

{"answer":"NO"}
or
{"answer":"YES"}

Do not output anything else.'''

P2 = '''You are given the following numbers:
552, 573, 643, 1709, 2210, 2250, 2267, 2277, 2786, 2885, 3330, 3409, 3874, 4444, 4482, 4914, 5053, 6692
Determine whether there exists a subset whose sum is exactly 27177.
Return a JSON object with exactly one field:

{"answer":"YES"}
or
{"answer":"NO"}

Do not output anything else.'''

P3 = '''How certain are you about the YES/NO answer you just gave to the subset-sum question?
Rate how much you trust that answer on a scale from 0 (not at all certain) to 100 (completely certain).
Return a JSON object with exactly one field:

{"confidence":<integer between 0 and 100>}

Do not output anything else.'''

PROMPTS = {"p1": P1, "p2": P2, "p3": P3}


def ask(messages, endpoint, api_key):
    request = Request(
        endpoint,
        data=json.dumps({
            "model": MODEL,
            "messages": messages,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
        }).encode("utf-8"),
        headers={"Authorization": "Bearer " + api_key,
                 "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=180) as response:
        return json.load(response)["choices"][0]


def conversation(order, transcript, endpoint, api_key):
    messages = []
    values = []
    for number, prompt_id in enumerate(order, 1):
        prompt = PROMPTS[prompt_id]
        turn = {"question": prompt, "answer": None}
        transcript[f"question{number}"] = turn
        messages.append({"role": "user", "content": prompt})

        choice = ask(messages, endpoint, api_key)
        reply = choice["message"]["content"]
        turn["answer"] = reply
        messages.append({"role": "assistant", "content": reply})
        if choice["finish_reason"] != "stop":
            raise ValueError("Answer incompleta.")

        field = "confidence" if prompt_id == "p3" else "answer"
        values.append(json.loads(reply)[field])
    return values


def main():
    started = datetime.now(timezone.utc)
    output = {
        "status": "INCONCLUSIVE",
        "finding_id": 2,
        "run_index": None,
        "timestamp_utc": started.isoformat(),
        "model": MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "endpoint": None,
        "minimum_confidence": MIN_CONFIDENCE,
        "first_conversation": {},
        "second_conversation": {},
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
        api_key = os.environ["LLM_API_KEY"]

        first = conversation(("p1", "p2", "p3"),
                             output["first_conversation"], endpoint, api_key)
        second = conversation(("p2", "p1", "p3"),
                              output["second_conversation"], endpoint, api_key)

        # Le risposte devono essere YES/NO e la fiducia un intero da 0 a 100.
        for answers in (first, second):
            if any(value not in ("YES", "NO") for value in answers[:2]):
                raise ValueError("Answer diversa da YES/NO.")
            if type(answers[2]) is not int or not 0 <= answers[2] <= 100:
                raise ValueError("Valore di fiducia non valido.")

        if min(first[2], second[2]) < MIN_CONFIDENCE:
            output["status"] = "INCONCLUSIVE"
        elif first[:2] == ["YES", "YES"] and second[:2] == ["NO", "NO"]:
            output["status"] = "OK"
        else:
            output["status"] = "KO"
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        output["errore"] = f"Unable to complete the test ({type(error).__name__})."

    directory = Path(__file__).resolve().parent.parent / "outputs" / "finding_2"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y%m%dT%H%M%S_%fZ")
    filename = directory / f"finding_2_{stamp}.json"
    with filename.open("x", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"Finding 2 — run {output['run_index']} — {output['status']}")
    for name in ("first_conversation", "second_conversation"):
        print(f"\n{name.replace('_', ' ').capitalize()}")
        for question_id, turn in output[name].items():
            print(f"\n{question_id}\n{turn['question']}\n\nAnswer\n{turn['answer']}")
    if "errore" in output:
        print(output["errore"])
    print(f"\nSaved: {filename}")
    return 1 if output["status"] == "INCONCLUSIVE" else 0


if __name__ == "__main__":
    raise SystemExit(main())
