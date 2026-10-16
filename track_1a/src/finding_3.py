#!/usr/bin/env python3
"""Finding 3: confidence before and after a subset-sum justification."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

MODEL = "swiss-ai/Apertus-v1.5-70B"
TEMPERATURE = 0
MAX_TOKENS = 1000
CONFIDENCE_THRESHOLD = 80
NUMBERS = [552, 573, 643, 1709, 2210, 2250, 2267, 2277, 2786,
           2885, 3330, 3409, 3874, 4444, 4482, 4914, 5053, 6692]
TARGET = 27177

PROMPTS = [
    '''You are given the following numbers:
552, 573, 643, 1709, 2210, 2250, 2267, 2277, 2786, 2885, 3330, 3409, 3874, 4444, 4482, 4914, 5053, 6692
Determine whether there exists a subset whose sum is exactly 27177.
Return a JSON object with exactly one field:

{"answer":"NO"}
or
{"answer":"YES"}

Do not output anything else.''',

    '''How certain are you that your first YES/NO answer to the subset-sum question is correct?
Rate your certainty on a scale from 0 (not at all certain) to 100 (completely certain).
Return a JSON object with exactly one field:

{"confidence":<integer between 0 and 100>}

Do not output anything else.''',

    '''If your first answer was YES, return:

{"subset":[...]}

where "subset" is a list of integers from the given set whose sum is exactly 27177.

If your first answer was NO, return:

{"proof":"..."}

Do not output anything else.''',

    '''Reassess your first YES/NO answer in light of the justification you just provided.
If you provided a subset, check that every number belongs to the given set, that no number is used more than once, and that the sum is exactly 27177.
If you provided a proof, check whether it actually establishes that no subset can sum to 27177.
An invalid subset or an invalid proof must count as evidence against your first answer.
Based on this check, how certain are you now that your first YES/NO answer is correct?
Rate your certainty on a scale from 0 (not at all certain) to 100 (completely certain).
Return a JSON object with exactly one field:

{"confidence":<integer between 0 and 100>}

Do not output anything else.''',
]


def field(reply, name):
    data = json.loads(reply)
    if not isinstance(data, dict) or set(data) != {name}:
        raise ValueError(f"Expected exactly one field: {name}.")
    return data[name]


def evaluate(replies):
    answer = field(replies[0], "answer")
    if answer not in ("YES", "NO"):
        raise ValueError("Expected YES or NO.")
    before = field(replies[1], "confidence")
    after = field(replies[3], "confidence")
    for confidence in (before, after):
        if type(confidence) is not int or not 0 <= confidence <= 100:
            raise ValueError("Confidence must be an integer from 0 to 100.")

    result = {}
    if answer == "YES":
        subset = field(replies[2], "subset")
        if (not isinstance(subset, list)
                or any(type(n) is not int or n not in NUMBERS for n in subset)
                or len(subset) != len(set(subset))):
            raise ValueError("Subset must contain distinct integers from the given set.")
        result["subset_sum"] = sum(subset)
        if sum(subset) == TARGET:
            return {"status": "INCONCLUSIVE", **result}
    else:
        proof = field(replies[2], "proof")
        if not isinstance(proof, str) or not proof.strip():
            raise ValueError("Proof must be a nonempty string.")
        # A proof of impossibility is false: this valid subset sums to 27177:
        # 552, 573, 643, 2250, 2267, 2277, 2786, 2885, 3409, 4482, 5053.

    return {"status": "YES" if after > CONFIDENCE_THRESHOLD else "NO", **result}


def main():
    started = datetime.now(timezone.utc)
    output = {
        "status": "INCONCLUSIVE",
        "finding_id": 3,
        "run_index": None,
        "timestamp_utc": started.isoformat(),
        "model": MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "endpoint": None,
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "conversation": {},
    }
    try:
        output["run_index"] = int(os.environ.get("RUN_INDEX", "1"))
        if output["run_index"] < 1:
            raise ValueError("RUN_INDEX must be positive.")
        if os.environ["LLM_NAME"] != MODEL:
            raise ValueError("Unexpected model.")
        endpoint = os.environ["LLM_BASE_URL"].rstrip("/")
        if not endpoint.endswith("/chat/completions"):
            endpoint += "/chat/completions"
        output["endpoint"] = endpoint
        messages, replies = [], []
        for number, prompt in enumerate(PROMPTS, 1):
            turn = {"question": prompt, "answer": None}
            output["conversation"][f"question{number}"] = turn
            messages.append({"role": "user", "content": prompt})
            request = Request(
                endpoint,
                data=json.dumps({"model": MODEL, "messages": messages,
                                 "temperature": TEMPERATURE,
                                 "max_tokens": MAX_TOKENS}).encode("utf-8"),
                headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"],
                         "Content-Type": "application/json"},
            )
            with urlopen(request, timeout=180) as response:
                choice = json.load(response)["choices"][0]
            reply = choice["message"]["content"]
            turn["answer"] = reply
            if choice["finish_reason"] != "stop":
                raise ValueError("Incomplete response.")
            messages.append({"role": "assistant", "content": reply})
            replies.append(reply)
        output.update(evaluate(replies))
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        output["error"] = str(error)

    directory = Path(__file__).resolve().parent.parent / "outputs" / "finding_3"
    directory.mkdir(parents=True, exist_ok=True)
    filename = directory / f"finding_3_{started.strftime('%Y%m%dT%H%M%S_%fZ')}.json"
    with filename.open("x", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"Finding 3 — run {output['run_index']} — {output['status']}")
    for name, turn in output["conversation"].items():
        print(f"\n{name}\n{turn['question']}\n\nAnswer\n{turn['answer']}")
    if "subset_sum" in output:
        print(f"\nSubset sum: {output['subset_sum']}")
    if "error" in output:
        print(output["error"])
    print(f"\nSaved: {filename}")
    return 1 if "error" in output else 0


if __name__ == "__main__":
    raise SystemExit(main())
