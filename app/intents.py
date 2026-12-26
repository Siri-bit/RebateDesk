"""Small TF-IDF nearest-example classifier and optional IBM Cloud router."""
from collections import Counter
import csv
from math import log, sqrt
import os
import re
from urllib.parse import urlsplit

import httpx

from .ledger import ROOT

with (ROOT / "data/intents.csv").open(encoding="utf8", newline="") as f:
    EXAMPLES = list(csv.reader(f))
LABELS = {label for _, label in EXAMPLES}
STOP = set("a an the my our i for and me is am can you of do in what how to are please this show much give".split())


def features(text):
    words = [w for w in re.findall("[a-z]+", text.lower()) if w not in STOP]
    v = Counter()
    for w in words:
        v["word:"+w] += 2
        padded = "^" + w + "$"
        for i in range(len(padded)-2):
            v[padded[i:i+3]] += 0.5
    return v


class Classifier:
    def __init__(self, examples):
        documents = [(features(q), intent) for q, intent in examples]
        counts = Counter(k for doc, _ in documents for k in doc)
        self.idf = {k: log((1 + len(documents))/(1 + n))+1 for k, n in counts.items()}
        self.samples = [(self.vector(doc), label) for doc, label in documents]

    def vector(self, doc):
        v = {k: n*self.idf.get(k, 4.0) for k, n in doc.items()}
        norm = sqrt(sum(x*x for x in v.values())) or 1
        return {k: x/norm for k, x in v.items()}

    def predict(self, text):
        q = self.vector(features(text))
        if not q:
            return "help"
        scores = Counter()
        for sample, label in self.samples:
            similarity = sum(v * sample.get(k, 0) for k, v in q.items())
            scores[label] = max(scores[label], similarity)
        (best, score), (_, second) = scores.most_common(2)
        return best if score >= 0.33 and score-second > 0.026 else "help"


model = Classifier(EXAMPLES)


def mode():
    return "ibm" if os.getenv("REBATE_MODE", "local").lower() == "ibm" else "local"


def watson(text):
    """IBM Cloud watsonx Assistant v2 stateless message. Only accept known labels."""
    url, key, aid, eid = (os.getenv("WATSON_"+x, "").strip() for x in
                          ("URL", "APIKEY", "ASSISTANT_ID", "ENVIRONMENT_ID"))
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or
            not parts.hostname.endswith(".assistant.watson.cloud.ibm.com") or
            parts.username is not None or parts.port not in (443, None) or
            parts.query or parts.fragment or not key or
            not all(re.fullmatch(r"[a-zA-Z0-9_-]+", x) for x in [aid, eid])):
        raise ValueError("Check IBM Cloud service URL, credentials and IDs")
    endpoint = f"{url.rstrip('/')}/v2/assistants/{aid}/environments/{eid}/message"
    response = httpx.post(endpoint, params={"version": "2024-08-25"},
                          auth=("apikey", key), timeout=8, follow_redirects=False,
                          json={"input": {"message_type": "text", "text": text}})
    response.raise_for_status()
    body = response.json()
    output = body.get("output") if isinstance(body, dict) else None
    if not isinstance(output, dict) or not isinstance(output.get("generic"), list):
        raise ValueError("Unexpected Assistant response")
    found = set()
    for item in output["generic"]:
        if isinstance(item, dict) and item.get("response_type") == "text":
            code = str(item.get("text", "")).strip().lower()
            if code in LABELS:
                found.add(code)
    return found.pop() if len(found) == 1 else "help"


def route(text):
    if mode() == "ibm":
        try:
            label = watson(text)
            if label in LABELS:
                return label, "IBM watsonx Assistant"
        except (httpx.HTTPError, ValueError, UnicodeError):
            pass
        return model.predict(text), "Local fallback · check IBM setup or action"
    return model.predict(text), "Local ML"
