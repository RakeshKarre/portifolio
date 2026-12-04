# Support Ticket Triage

A dependency-free Python demo that routes help desk messages to **billing**, **account access**, or **technical support**. If the signal is weak or the message contains no vocabulary the model knows, it sends the ticket to **manual review** rather than guessing.

## Try it in under a minute

Requires Python 3.9+; no installation, credentials, network, or real ticket data.

```sh
python3 triage.py predict "I was charged twice for my subscription"
python3 triage.py predict "dashboard invoice password"
python3 triage.py evaluate
python3 -m unittest -v
```

The first command routes to `billing` and shows `subscription`, `charged`, and `twice` as evidence. The second abstains because the top two scores are close. The JSON response includes the candidate, model confidence, margin, evidence terms, and the reason for abstaining if applicable.

## How the decision works

1. Tokenize English text, remove a short list of common words, and ignore terms not seen in training.
2. Score each route using multinomial naive Bayes with Laplace smoothing in log space. The evidence terms highlight why the best candidate scored ahead of its runner-up.
3. Require both a score of at least **0.65** and a top-two margin of at least **0.20** before automatically routing. These are illustrative thresholds, not calibrated probabilities or production cutoffs.

## Evaluation

The fixed, disjoint holdout has 12 handwritten examples. The demo routed 9, with all 9 matching their synthetic labels, and deferred 3. That's **75% coverage** and **9/9 correct among routed examples** on this toy set. The holdout deliberately includes unseen vocabulary and an ambiguous request. These results do not establish real-world accuracy. In practice, choose thresholds on separate validation data, then check wrong routes and review workload on representative held-out tickets.

| File | Purpose |
| --- | --- |
| `triage.py` | Classifier, abstention, evaluation and CLI |
| `tickets.json` | 24 synthetic training messages and 12 synthetic holdout messages |
| `test_triage.py` | Tests for correct routing, abstention, split integrity, and CLI |

This is an AI-assisted portfolio demo, not a production system or a claim of prior client work. Use only sample messages here; real tickets may contain sensitive information.
