"""Checks that the deployed chatbot works and remembers.

Usage: python scripts/smoke_test.py https://YOUR-API-ADDRESS
Exit code 0 = passed, 1 = failed.
"""

import json
import sys
import time
import urllib.error
import urllib.request
import uuid


def call(url: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def chat(api: str, session: str, message: str) -> str:
    """Sends one chat message. Retries a few times if the model is busy (429)."""
    for attempt in range(3):
        try:
            return call(f"{api}/chat", {"sessionId": session, "message": message})["reply"]
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == 2:
                raise
            print("Model busy (429), retrying in 20 seconds.")
            time.sleep(20)
    raise RuntimeError("unreachable")


def main() -> int:
    api = sys.argv[1].rstrip("/")
    session = str(uuid.uuid4())

    # The app may be "asleep" (scaled to zero). Wait up to 3 minutes for it.
    for attempt in range(18):
        try:
            status = call(f"{api}/health").get("status")
            if status == "ok":
                break
            problem = f"health status is {status!r}"
        except Exception as error:  # noqa: BLE001
            problem = str(error)
        print(f"Waiting for the API to start ({attempt + 1}/18): {problem}")
        time.sleep(10)
    else:
        print("FAILED: the API never became healthy.")
        return 1

    try:
        chat(api, session, "My name is Sam")
        reply = chat(api, session, "What is my name?")
    except Exception as error:  # noqa: BLE001
        print(f"FAILED: the chat call did not succeed: {error}")
        return 1
    print(f"Model replied: {reply}")
    if "sam" in reply.lower():
        print("PASSED: the chatbot remembered the name.")
        return 0
    print("FAILED: the reply does not contain 'Sam'.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
