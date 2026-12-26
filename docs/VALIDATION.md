# Validation notes

## Reproduce the checks

After installing the dependencies, run these commands from the project folder with its virtual environment active.

```shell
python -m unittest discover -v
python evaluate.py
```

All 32 automated tests passed in Python 3.12 on Linux. These cover business rules, API requests, PDF responses, six end-to-end sample questions, mocked IBM responses and checks that cloud mode cannot launch on an incomplete result. The Windows batch files themselves have not been exercised on Windows as part of these tests.

## Examples a reviewer can verify

| Question or check | Expected result |
| --- | --- |
| Atlas current rebate | ₹4,00,000 gross less ₹20,000 in refunds gives ₹3,80,000 at 3%, or ₹11,400 |
| Additional purchase of ₹50,000 | ₹4,30,000 at 3%, or ₹12,900 |
| Additional purchase of ₹1,19,999 | ₹4,99,999 at 3%, or ₹14,999.97 |
| Additional purchase of ₹1,20,000 | ₹5,00,000 at 5%, or ₹25,000 |
| Statement after simulation | Still ₹11,400 on the original ledger |
| Cedar Retail | Top tier, ₹29,500 estimated rebate |
| Nova Supplies | No rebate yet, ₹15,000 to Bronze |

## Does the classifier recognize new wording?

Each of the 127 synthetic questions was removed in turn. The vocabulary, inverse document frequencies and nearest-example model were rebuilt on the other 126 questions. The omitted example was then classified. The seven intents produced 103 correct classifications, 13 incorrect classifications and 11 requests for clarification. The model can confuse similar words such as “payout” in balance and settlement questions. A future evaluation should use an independent, anonymized dataset that played no role in development.

## Cloud integration boundary

The service receives the question text. A successful response must contain one distinct supported intent label. The server resolves that label against the selected demo ledger. It never executes instructions from the service or accepts a model-generated payment amount. The local tests simulate the service contract. Only a direct run of the separate IBM check can establish access to a real instance.
