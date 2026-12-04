# Evidence RAG Lab

**A local, citation-first question answering system for a fictional policy handbook.** It returns a verbatim source with its ID, or abstains if the evidence is weak. An evaluation harness compares keyword, character-vector, and hybrid retrieval on the same questions. No API key, network, external package, or GPU is needed.

## Demo in 60 seconds

Requires Python 3.9+. In this project folder:

~~~sh
python3 evidence.py ask "When do we rotate a service key?"
python3 evidence.py ask "multifator authentcator" --mode hybrid
python3 evidence.py ask "What is the refund for a missing laptop?"
python3 evidence.py eval --k 3
python3 -m unittest -v
~~~

The first query quotes the 90-day policy and cites IT-04. The second shows recovery from two misspellings. The third refuses to invent a refund rule even though it retrieves both laptop and refund policies.

## Design

~~~mermaid
flowchart LR
  Q[Question] --> N[Normalize terms]
  N --> B[BM25 keyword ranks]
  N --> C[Weighted trigram cosine ranks]
  B --> F[Reciprocal rank fusion]
  C --> F
  F --> G[Evidence coverage and intent gate]
  G -->|Enough evidence| A[Verbatim passage plus source ID]
  G -->|Weak or ambiguous| X[Abstain]
~~~

- **Retrieval:** BM25 captures exact, discriminating terms. Corpus-weighted character trigram vectors recover some spelling variation. Reciprocal rank fusion combines rank positions instead of mixing incompatible score scales.
- **Evidence gate:** IDF-weighted overlap scores query coverage. Only unknown words get one-edit spelling recovery. The gate rejects missing policy intents and near-ties. The JSON trace makes each decision inspectable.
- **Answering:** The demo returns the retrieved evidence without an LLM rewriting it. It is an **extractive RAG architecture demo**, not a conversational LLM, embedding model, or production assistant.

## Reproducible evaluation

On the checked-in fixture: **12 fictional policy passages, 14 answerable questions (including typos), and 4 unanswerable questions**. All modes use the same answer gate. Correct cited answers measure source-ID match, not human-judged answer completeness.

| Retriever | Recall@3 | MRR@3 | Correct cited | Abstained on negatives |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 0.929 | 0.929 | 13/14 | 4/4 |
| Weighted character vectors | 1.000 | 1.000 | 14/14 | 4/4 |
| Hybrid RRF | 1.000 | 1.000 | 14/14 | 4/4 |

Hybrid recovered a keyword-baseline miss, but **did not beat character retrieval on this fixture**. None of the modes gave an unsupported answer on these examples. These handcrafted cases were used during development; the results are a reproducible demo, not an independent benchmark or production accuracy estimate.

## Where to take it next

Add independently labeled questions with contradictory policy versions and longer documents; tune the evidence threshold on a separate validation set; compare against a real semantic embedding model. For production, source versioning and permission-aware retrieval matter before an LLM is added.

Design reference: [OpenAI Retrieval documentation](https://developers.openai.com/api/docs/guides/retrieval) (hybrid ranking and RRF). This demo does not call OpenAI. AI-assisted portfolio project with synthetic data; not client work.
