"""Check seven IBM actions directly. The local model cannot turn a failed check green."""
import getpass
import os
import runpy
import sys
import warnings

import httpx
from app.intents import watson

CASES = {
    "balance": "What is my current rebate?",
    "next_tier": "How far am I from the next tier?",
    "formula": "How is my rebate calculated?",
    "ledger": "Which invoices count?",
    "settlement": "What is my settlement status?",
    "statement": "Can I download my achievement statement?",
    "simulate": "What if I spend more?"
}


def check_actions():
    count = 0
    for expected, question in CASES.items():
        try:
            actual = watson(question.lower())
        except httpx.HTTPStatusError as exc:
            print(f"IBM returned HTTP {exc.response.status_code}. Check your access, URL and IDs.")
            return False
        except (httpx.HTTPError, ValueError, UnicodeError):
            print("Could not use IBM. Check the service URL, key, IDs and network.")
            return False
        print(f"{expected:12} returned {actual}")
        count += actual == expected
    print(f"{count}/{len(CASES)} IBM action checks passed without local fallback.")
    return count == len(CASES)


def guided_start():
    print("Use the demo assistant you configured using docs/IBM_SETUP.md.")
    print("This sends seven sample messages to your IBM instance. Check your plan first.")
    print("Press Ctrl+C to cancel. The API key is hidden and is not saved to a file.")
    for key, prompt in (("URL", "IBM service URL including /instances/..."),
                        ("ASSISTANT_ID", "Assistant ID"),
                        ("ENVIRONMENT_ID", "Draft environment ID")):
        value = input(prompt + ": ").strip()
        if not value:
            print("No value entered. Cancelled.")
            return False
        os.environ["WATSON_"+key] = value
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        os.environ["WATSON_APIKEY"] = getpass.getpass("IBM API key (hidden): ").strip()
    try:
        if not check_actions():
            print("Cloud mode has not started. Correct the failed actions and retry.")
            return False
        os.environ["REBATE_MODE"] = "ibm"
        runpy.run_module("launch", run_name="__main__")
        return True
    finally:
        os.environ.pop("WATSON_APIKEY", None)
        os.environ.pop("REBATE_MODE", None)


if __name__ == "__main__":
    try:
        ok = guided_start() if "--start" in sys.argv else check_actions()
    except (KeyboardInterrupt, EOFError, getpass.GetPassWarning):
        sys.exit("Stopped. Run this check from a private terminal.")
    sys.exit(0 if ok else 1)
