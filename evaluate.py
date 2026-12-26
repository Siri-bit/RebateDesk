"""Run an offline leave-one-out evaluation without any cloud charges."""
from collections import Counter
from app.intents import Classifier, EXAMPLES, LABELS


def evaluate(rows):
    counts = {label: Counter() for label in sorted(LABELS)}
    for i, (text, target) in enumerate(rows):
        # Refit even the vocabulary and inverse document frequencies on each fold.
        prediction = Classifier(rows[:i] + rows[i+1:]).predict(text)
        key = "correct" if prediction == target else ("help" if prediction == "help" else "wrong")
        counts[target][key] += 1
    return counts


if __name__ == "__main__":
    results = evaluate(EXAMPLES)
    total = sum(results.values(), Counter())
    print("Leave-one-out on the synthetic training phrases")
    print(f"{'Topic':14} {'Correct':>8} {'Wrong':>8} {'Help':>8}")
    for label, row in list(results.items()) + [("Total", total)]:
        print(f"{label:14} {row['correct']:8} {row['wrong']:8} {row['help']:8}")
    print("These are development diagnostics, not results on real customer traffic.")
