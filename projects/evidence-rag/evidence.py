"""Local, extractive retrieval-augmented question answering."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re

DATA = Path(__file__).with_name("fixtures.json")
STOP = set("a an the to of i me my in is are was can do does for on from at be this that it "
           "how what when where which who could would should after if before with many much "
           "about need use get our your their there they we days hours long".split())
ALIASES = {"mfa": "multifactor", "2fa": "multifactor", "reimburse": "reimbursement",
           "repayment": "reimbursement", "cancelled": "canceled", "cancel": "canceled",
           "backup": "backups", "restoring": "restore", "retains": "retention",
           "passwords": "password", "keys": "key", "rotated": "rotation", "rotate": "rotation",
           "refunds": "refund", "devices": "device", "lost": "missing", "stolen": "missing",
           "maximum": "limit", "logs": "log", "traveling": "travel", "whistleblower": "whistleblowing"}
MODES = ("bm25", "char", "hybrid")
# Explicit intents are stricter than topic words (e.g. laptop / booking).
INTENTS = {"refund", "reimbursement", "retention", "rotation", "restore", "reset"}


def tokens(s):
    return [ALIASES.get(w, w) for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def grams(tt):
    return {f"^{t}$"[i:i + 3] for t in tt for i in range(len(t))}


def one_edit(a, b):
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(i != j for i, j in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(a == b[:i] + b[i+1:] for i in range(len(b)))


def cosine(a, b):
    denom = math.sqrt(sum(x*x for x in a.values()) * sum(x*x for x in b.values()))
    return math.fsum(v * b.get(k, 0) for k, v in a.items()) / denom if denom else 0.0


class Index:
    def __init__(self, documents):
        ids = [d["id"] for d in documents]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("non-empty corpus with unique source IDs required")
        self.docs = {d["id"]: d for d in documents}
        self.tf = {d["id"]: Counter(tokens(d["title"] + " " + d["text"])) for d in documents}
        self.length = {i: sum(c.values()) for i, c in self.tf.items()}
        self.avg = max(1, sum(self.length.values()) / len(ids))
        df = Counter(t for c in self.tf.values() for t in c)
        self.idf = {t: math.log1p((len(ids) - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        raw = {i: grams(c) for i, c in self.tf.items()}
        gdf = Counter(g for gs in raw.values() for g in gs)
        self.gidf = {g: 1 + math.log((1 + len(ids)) / (1 + f)) for g, f in gdf.items()}
        self.vectors = {i: {g: self.gidf[g] for g in gs} for i, gs in raw.items()}

    def retrieve(self, query, mode="hybrid", k=3):
        if mode not in MODES or not isinstance(k, int) or not 1 <= k <= 20:
            raise ValueError("use a valid mode and k in 1–20")
        tt = set(tokens(query))
        qv = {g: self.gidf.get(g, 1) for g in grams(tt)}
        bm, cv = {}, {}
        for i in self.docs:
            denom = 1.2 * (0.25 + 0.75 * self.length[i] / self.avg)
            bm[i] = sum(self.idf.get(t, 0) * (2.2 * f) / (f + denom)
                        for t in tt if (f := self.tf[i].get(t, 0)))
            cv[i] = cosine(qv, self.vectors[i])
        rankings = [{i: r for r, i in enumerate(sorted(
            (i for i, score in scores.items() if score > 0),
            key=lambda i: (-scores[i], i)), 1)} for scores in (bm, cv)]
        fused = {i: sum(1 / (20 + ranks[i]) for ranks in rankings if i in ranks) for i in self.docs}
        scores = {"bm25": bm, "char": cv, "hybrid": fused}[mode]
        ranked = sorted((i for i in scores if scores[i] > 0), key=lambda i: (-scores[i], -bm[i], i))
        return [{"id": i, "title": self.docs[i]["title"], "score": round(scores[i], 6),
                 "bm25_rank": rankings[0].get(i), "char_rank": rankings[1].get(i)}
                for i in ranked[:k]]

    def ask(self, query, mode="hybrid", k=3):
        trace = self.retrieve(query, mode, k)
        query_terms = set(tokens(query))
        unknown = math.log1p(len(self.docs))
        total = math.fsum(self.idf.get(t, unknown) for t in query_terms)
        threshold = 0.56
        for row in trace:
            doc = self.docs[row["id"]]
            evidence = set(tokens(doc["title"] + " " + doc["text"]))
            shared = evidence & query_terms
            fuzzy = {}
            for t in sorted(query_terms - shared - self.idf.keys()):
                candidates = sorted(e for e in evidence - shared if one_edit(t, e))
                if len(candidates) == 1 and candidates[0] not in fuzzy.values():
                    fuzzy[t] = candidates[0]
            mass = math.fsum(self.idf[t] for t in shared) + 0.8 * unknown * len(fuzzy)
            coverage = mass / total if total else 0.0
            row.update(overlap=sorted(shared), spelling_matches=fuzzy,
                       missing_intents=sorted((INTENTS & query_terms) - evidence),
                       coverage=round(coverage, 3))
        eligible = [r for r in trace if not r["missing_intents"]
                    and len(r["overlap"]) + len(r["spelling_matches"]) >= min(2, len(query_terms))
                    and r["coverage"] >= threshold]
        # Refuse near-ties when the top candidates have similar evidence coverage.
        if not eligible or (len(eligible) > 1 and
                            abs(eligible[0]["coverage"] - eligible[1]["coverage"]) < 0.08):
            return {"status": "insufficient_evidence", "answer": None, "citations": [], "trace": trace}
        best = eligible[0]
        doc = self.docs[best["id"]]
        return {"status": "answered", "answer": doc["text"],
                "citations": [{"id": doc["id"], "title": doc["title"], "quote": doc["text"]}],
                "trace": trace}


def evaluate(idx, queries, k):
    out = {}
    positives = [q for q in queries if q["sources"]]
    negatives = [q for q in queries if not q["sources"]]
    if not positives or not negatives:
        raise ValueError("evaluation needs both answerable and unanswerable cases")
    for mode in MODES:
        hits, rr, correct, abstained, wrong = 0, 0.0, 0, 0, 0
        errors = []
        for q in queries:
            result = idx.ask(q["question"], mode, k)
            expected = set(q["sources"])
            ranks = [n for n, row in enumerate(result["trace"], 1) if row["id"] in expected]
            citations = {x["id"] for x in result["citations"]}
            if expected:
                hits += len(ranks) / len(expected)
                rr += 1 / min(ranks) if ranks else 0
                correct += bool(citations) and citations <= expected
            else:
                abstained += result["status"] == "insufficient_evidence"
            if (citations and not citations <= expected) or (expected and not citations):
                wrong += bool(citations)
                errors.append({"question": q["question"], "expected": sorted(expected),
                               "got": sorted(citations), "status": result["status"]})
        out[mode] = {f"recall@{k}": round(hits / len(positives), 3),
                     f"mrr@{k}": round(rr / len(positives), 3),
                     "correct_cited_answers": f"{correct}/{len(positives)}",
                     "negative_abstentions": f"{abstained}/{len(negatives)}",
                     "unsupported_answers": wrong, "errors": errors}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    ask = cmds.add_parser("ask")
    ask.add_argument("query")
    ask.add_argument("--mode", choices=MODES, default="hybrid")
    ask.add_argument("--k", type=int, choices=range(1, 21), default=3)
    ev = cmds.add_parser("eval")
    ev.add_argument("--k", type=int, choices=range(1, 21), default=3)
    args = parser.parse_args()
    corpus = json.loads(DATA.read_text(encoding="utf-8"))
    idx = Index(corpus["documents"])
    if args.command == "ask":
        result = idx.ask(args.query, args.mode, args.k)
    else:
        result = evaluate(idx, corpus["queries"], args.k)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
