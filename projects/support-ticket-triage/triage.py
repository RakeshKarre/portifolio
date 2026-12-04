"""Interpretable, dependency-free routing for synthetic help desk tickets."""

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).with_name("tickets.json")
MIN_CONFIDENCE = 0.65
MIN_MARGIN = 0.20
STOPWORDS = frozenset("a an and as at by for from i in is it my of on the to was when with".split())


def tokens(text):
    return [word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOPWORDS]


class Router:
    """Multinomial naive Bayes with Laplace smoothing and an abstention gate."""

    def __init__(self, groups):
        self.counts = {label: Counter(word for sample in samples for word in tokens(sample))
                       for label, samples in sorted(groups.items())}
        self.vocab = set().union(*(counts.keys() for counts in self.counts.values()))
        self.totals = {label: sum(counts.values()) for label, counts in self.counts.items()}
        self.priors = {label: math.log(len(groups[label]) / sum(map(len, groups.values())))
                       for label in self.counts}

    def predict(self, text):
        observed = [word for word in tokens(text) if word in self.vocab]

        def weight(label, word):
            return math.log((self.counts[label][word] + 1)
                            / (self.totals[label] + len(self.vocab)))

        scores = {label: self.priors[label] + sum(weight(label, word) for word in observed)
                  for label in self.counts}
        peak = max(scores.values())
        likelihoods = {label: math.exp(score - peak) for label, score in scores.items()}
        norm = sum(likelihoods.values())
        ranking = sorted(likelihoods, key=lambda label: (-likelihoods[label], label))
        best, second = ranking[:2]
        confidence = likelihoods[best] / norm
        margin = (likelihoods[best] - likelihoods[second]) / norm
        reason = None
        if not observed:
            reason = "no_known_terms"
        elif confidence < MIN_CONFIDENCE or margin < MIN_MARGIN:
            reason = "low_score_or_margin"
        signal = {word: weight(best, word) - weight(second, word) for word in set(observed)}
        evidence = [word for word in sorted(signal, key=lambda word: (-signal[word], word))
                    if signal[word] > 0][:4]
        return {
            "route": best if reason is None else "manual_review",
            "candidate": best if observed else None,
            "confidence": round(confidence, 4),
            "margin": round(margin, 4),
            "evidence": evidence,
            "reason": reason,
        }


def evaluate(router, holdout):
    total = routed = correct = 0
    by_label = {}
    for label, examples in sorted(holdout.items()):
        outcomes = Counter(router.predict(text)["route"] for text in examples)
        manual = outcomes["manual_review"]
        by_label[label] = dict(sorted(outcomes.items()))
        total += len(examples)
        routed += len(examples) - manual
        correct += outcomes[label]
    return {"examples": total, "routed": routed, "manual_review": total - routed,
            "correct": correct, "coverage": round(routed / total, 4),
            "routed_accuracy": round(correct / routed, 4) if routed else None,
            "outcomes_by_true_label": by_label}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    predict = commands.add_parser("predict", help="Route one synthetic message")
    predict.add_argument("message")
    commands.add_parser("evaluate", help="Score the fixed synthetic holdout")
    args = parser.parse_args()
    data = json.loads(DATA.read_text(encoding="utf-8"))
    router = Router(data["training"])
    result = (router.predict(args.message) if args.command == "predict"
              else evaluate(router, data["holdout"]))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
